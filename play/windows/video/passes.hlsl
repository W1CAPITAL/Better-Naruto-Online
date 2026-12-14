// Shader Model 5.0. First two passes use the original AMD FP32 headers.
Texture2D<float4> current : register(t0);
Texture2D<float4> prior : register(t1);
Texture2D<float4> flow : register(t2);
SamplerState edge : register(s0);
cbuffer Params : register(b0) {
    float2 src;
    float2 dest;
    float grade;
    float phase;
    float2 reserved;
};

struct Screen {
    float4 pos : SV_Position;
    float2 uv : TEXCOORD;
};

Screen fullscreenVS(uint vertex : SV_VertexID) {
    Screen s;
    s.uv = float2((vertex << 1) & 2, vertex & 2);
    s.pos = float4(s.uv * float2(2,-2) + float2(-1,1),0,1);
    return s;
}

#ifdef AMD_PASS
#define A_GPU 1
#define A_HLSL 1
#define FSR_EASU_F 1
#define FSR_RCAS_F 1
#include "ffx_a.h"
#include "ffx_fsr1.h"
AF4 FsrEasuRF(AF2 p) { return current.GatherRed(edge,p); }
AF4 FsrEasuGF(AF2 p) { return current.GatherGreen(edge,p); }
AF4 FsrEasuBF(AF2 p) { return current.GatherBlue(edge,p); }
AF4 FsrRcasLoadF(ASU2 p) { return current.Load(int3(clamp(p,0,int2(src)-1),0)); }
void FsrRcasInputF(inout AF1 r,inout AF1 g,inout AF1 b) {}

float4 enlarge(Screen s) : SV_Target {
    uint4 a,b,c,d;
    FsrEasuCon(a,b,c,d,src.x,src.y,src.x,src.y,dest.x,dest.y);
    float3 rgb;
    FsrEasuF(rgb,uint2(s.pos.xy),a,b,c,d);
    return float4(saturate(rgb),1);
}

float4 sharpen(Screen s) : SV_Target {
    uint4 k;
    FsrRcasCon(k,0.55);
    float3 rgb;
    FsrRcasF(rgb.r,rgb.g,rgb.b,uint2(s.pos.xy),k);
    return float4(saturate(rgb),1);
}
#endif

float luma(float3 rgb) { return dot(rgb,float3(0.2126,0.7152,0.0722)); }

float4 picture(Screen s) : SV_Target {
    float3 rgb = current.SampleLevel(edge,s.uv,0).rgb;
    if (grade > 2.5) {
        // Native resolution, no optical flow or upscaling. One 5-tap
        // contrast pass for lower-power PCs. Clamp thin edges to the source.
        float2 dx = float2(1.0/src.x,0), dy = float2(0,1.0/src.y);
        float3 a = current.SampleLevel(edge,s.uv-dx,0).rgb;
        float3 b = current.SampleLevel(edge,s.uv+dx,0).rgb;
        float3 c = current.SampleLevel(edge,s.uv-dy,0).rgb;
        float3 d = current.SampleLevel(edge,s.uv+dy,0).rgb;
        float3 lo=min(rgb,min(min(a,b),min(c,d)));
        float3 hi=max(rgb,max(max(a,b),max(c,d)));
        float3 detail=rgb-0.25*(a+b+c+d);
        rgb=clamp(rgb+detail*0.36,lo,hi);
    } else if (grade > 1.5) {
        // Output-space details for the online window. Suppress halos on text
        // and thin ink contours by bounding the result to neighboring colors.
        float2 dx = float2(1.0 / dest.x,0);
        float2 dy = float2(0,1.0 / dest.y);
        float3 a = current.SampleLevel(edge,s.uv-dx,0).rgb;
        float3 b = current.SampleLevel(edge,s.uv+dx,0).rgb;
        float3 c = current.SampleLevel(edge,s.uv-dy,0).rgb;
        float3 d = current.SampleLevel(edge,s.uv+dy,0).rgb;
        // Resolve the enlarged surface over the footprint of an output
        // pixel. A single bilinear lookup misses parts of 4K on small panels.
        if (src.x>dest.x*1.5) {
            float2 s1=(dx+dy)*0.26;
            float2 s2=(dx-dy)*0.26;
            float3 mean=0.25*(current.SampleLevel(edge,s.uv+s1,0).rgb+
                              current.SampleLevel(edge,s.uv-s1,0).rgb+
                              current.SampleLevel(edge,s.uv+s2,0).rgb+
                              current.SampleLevel(edge,s.uv-s2,0).rgb);
            rgb=lerp(rgb,mean,0.64);
        }
        float3 low = min(rgb,min(min(a,b),min(c,d)));
        float3 high = max(rgb,max(max(a,b),max(c,d)));
        float rangeY = luma(high-low);
        float strength = smoothstep(0.012,0.075,rangeY)*(1-smoothstep(0.20,0.5,rangeY));
        float detail = luma(rgb-(a+b+c+d)*0.25);
        rgb = clamp(rgb + strength * detail * 0.65,low,high);
        float y = luma(rgb);
        float saturation = max(rgb.r,max(rgb.g,rgb.b))-min(rgb.r,min(rgb.g,rgb.b));
        rgb = lerp(y.xxx,rgb,1.0 + 0.22*(1.0-saturation));
        rgb += (smoothstep(0,1,y)-y)*0.12;
    } else if (grade > 0.5) {
        // Preserve the luminance of neutral UI elements.
        float y = luma(rgb);
        rgb = lerp(y.xxx,rgb,1.19);
        rgb = lerp(rgb,smoothstep(0,1,rgb),0.17);
    }
    return float4(saturate(rgb),1);
}

// Estimate bidirectional half-displacements for a sparse grid. No game data.
float cost(float2 uv, float2 pixels) {
    float err = 0;
    const float2 taps[5] = {float2(0,0),float2(-2,-2),float2(2,-2),float2(-2,2),float2(2,2)};
    [unroll] for (int t = 0; t < 5; ++t) {
        float2 p = uv+taps[t]/src;
        float3 a = prior.SampleLevel(edge,p-pixels/src,0).rgb;
        float3 b = current.SampleLevel(edge,p+pixels/src,0).rgb;
        err += luma(abs(a-b));
    }
    return err * 0.2 + length(pixels)*0.002;
}

float4 vectors(Screen s) : SV_Target {
    float2 best = 0;
    float error = cost(s.uv,best);
    float initial = error;
    if (initial > 0.012) {
        [loop] for (int stepSize = 4; stepSize != 0; stepSize >>= 1) {
            float2 seed = best;
            [loop] for (int j=-1;j<=1;++j) {
                [loop] for (int i=-1;i<=1;++i) {
                    if (!i && !j) continue;
                    float2 test = seed + float2(i,j)*stepSize;
                    float diff = cost(s.uv,test);
                    if (diff < error) { best = test; error = diff; }
                }
            }
        }
    }
    return float4(best,initial,error);
}

float4 midpoint(Screen s) : SV_Target {
    float4 v = flow.SampleLevel(edge,s.uv,0);
    float3 latest = current.SampleLevel(edge,s.uv,0).rgb;
    float3 earlier = prior.SampleLevel(edge,s.uv,0).rgb;
    if (max(max(abs(latest.r-earlier.r),abs(latest.g-earlier.g)),abs(latest.b-earlier.b)) < 0.012)
        return float4(latest,1);
    // The flow is measured at the midpoint. Project to the requested
    // fractional time for halves, thirds and quarters of this image pair.
    float2 offset = 2.0 * v.xy / src;
    float3 a = prior.SampleLevel(edge,s.uv-offset*phase,0).rgb;
    float3 b = current.SampleLevel(edge,s.uv+offset*(1.0-phase),0).rgb;
    // Reject dubious matches, e.g. after a scene cut or at disocclusions.
    float reject = smoothstep(0.07,0.24,max(v.w,luma(abs(a-b))));
    return float4(lerp(lerp(a,b,phase),latest,reject),1);
}
