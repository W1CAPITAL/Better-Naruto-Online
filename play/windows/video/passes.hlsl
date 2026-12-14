// Shader Model 5.0. First two passes use the original AMD FP32 headers.
Texture2D<float4> current : register(t0);
Texture2D<float4> prior : register(t1);
Texture2D<float4> flow : register(t2);
Texture2D<float4> backdrop : register(t3);
Texture2D<float4> moon : register(t4);
Texture2D<float4> original : register(t5);
SamplerState edge : register(s0);
cbuffer Params : register(b0) {
    float2 src;
    float2 dest;
    float grade;
    float phase;
    float2 reserved;
    float4 arena;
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

// Count changed samples with a GPU occlusion query. No color values
// or capture pixels leave the GPU.
float4 changed(Screen s) : SV_Target {
    float3 delta = abs(current.SampleLevel(edge,s.uv,0).rgb-prior.SampleLevel(edge,s.uv,0).rgb);
    clip(max(delta.r,max(delta.g,delta.b)) - 0.002);
    return 0;
}

// Ink and material pass for the integrated game window. Limit the weave to
// flat dark areas and roll off at the top/bottom interface. No sprite IDs.
float3 battle(float2 uv,float3 rgb) {
    float2 dx = float2(1,0)/dest, dy = float2(0,1)/dest;
    float3 a=current.SampleLevel(edge,uv-dx,0).rgb;
    float3 b=current.SampleLevel(edge,uv+dx,0).rgb;
    float3 c=current.SampleLevel(edge,uv-dy,0).rgb;
    float3 d=current.SampleLevel(edge,uv+dy,0).rgb;
    float3 mean=(a+b+c+d)*0.25;
    float light=luma(rgb);
    float contrast=luma(max(max(a,b),max(c,d))-min(min(a,b),min(c,d)));
    float edgeGain=smoothstep(.035,.26,contrast);
    float3 col=rgb+(rgb-mean)*.52;
    float sat=max(rgb.r,max(rgb.g,rgb.b))-min(rgb.r,min(rgb.g,rgb.b));
    col=lerp(light.xxx,col,1.24-.15*sat);
    // Cool ink in shadow and amber on the lit side of drawn contours.
    float highlight=saturate(2.9*luma(c+d-a-b));
    col*=1.-edgeGain*.25*(1.-highlight);
    col+=float3(.20,.146,.095)*highlight*edgeGain;
    float cloth=smoothstep(.04,.14,light)*(1.-smoothstep(.22,.41,light))*
                (1.-smoothstep(.10,.29,sat))*(1.-edgeGain);
    float2 pix=floor(uv*dest);
    float weave=frac((pix.x+pix.y)*.25)<.49 ? -.018 : .018;
    weave+=frac((pix.x-pix.y)*.3333333)<.32 ? -.010 : .006;
    col+=cloth*(weave.xxx+float3(.007,.019,.045));
    // Approximate the spread of bright special effects in a short cross.
    float2 r=4.*dx, t=4.*dy;
    float3 halo=0;
    [unroll] for(int j=0;j<4;j++) {
        float2 q=(j==0?r:(j==1?-r:(j==2?t:-t)));
        float3 tap=current.SampleLevel(edge,uv+q,0).rgb;
        halo+=tap*smoothstep(.68,.98,max(tap.r,max(tap.g,tap.b)));
    }
    col+=halo*.078*(1.-saturate(col));
    float weight=smoothstep(.09,.19,uv.y)*(1.-smoothstep(.78,.91,uv.y));
    return lerp(rgb,saturate(col),weight);
}

// Compact sample grid used only while an arena pack is active.
float4 landmarks(Screen s) : SV_Target {
    uint2 at = (2u*uint2(s.pos.xy)+1u)*uint2(src)/(2u*uint2(dest));
    return current.Load(int3(at,0));
}

// One pass at window resolution. Split-toning and a filmic S-curve are
// independent of the optional background and motion interpolation.
float3 film(float3 col,float strength) {
    float y=luma(col);
    float3 curve=lerp(col,smoothstep(0.,1.,col),.17+.22*strength);
    float grey=luma(curve);
    curve=lerp(grey.xxx,curve,1.10+strength*.14);
    float3 cool=float3(.016,.032,.069)*(1.-y);
    float3 amber=float3(.075,.034,.004)*y;
    return saturate(curve+(cool+amber)*(.36+strength*.64));
}

float3 projectArena(Screen s,float3 graded) {
    if (arena.z<1) return graded;
    int2 at=int2(s.pos.xy)-int2(arena.xy);
    if (any(at<0) || any(at>=int2(arena.zw))) return graded;
    float3 base=backdrop.Load(int3(at,0)).rgb;
    float3 live=original.Load(int3(int2(s.pos.xy),0)).rgb;
    float3 diff=abs(base-live);
    float error=max(diff.x,max(diff.y,diff.z));
    // Only paint matching background pixels. Opaque sprites, damage
    // numbers and buttons are protected by their color difference.
    float weight=1.-smoothstep(11./255.,29./255.,error);
    if(weight<=0.) return graded;
    float2 uv=(float2(at)+.5)/arena.zw;
    float3 replacement=moon.SampleLevel(edge,uv,0).rgb;
    // Retain small local light variations from the original scene.
    return lerp(graded,saturate(replacement+(live-base)*.42),weight);
}

float4 picture(Screen s) : SV_Target {
    float3 rgb = current.SampleLevel(edge,s.uv,0).rgb;
    if (grade > 3.5) {
        if (reserved.x>0.5 && s.uv.x<0.5)
            return float4(prior.SampleLevel(edge,s.uv,0).rgb,1);
        if (reserved.x>0.5 && abs(s.pos.x-dest.x*.5)<1.) return float4(1,.74,.28,1);
        if(grade>5.5) {
            // No color pass over the live cast, environment or HUD.
            return float4(projectArena(s,rgb),1);
        } else if(grade>4.5) {
            // A fast native profile avoids optical flow and multi-tap FX.
            rgb=film(rgb,reserved.y);
        } else {
            rgb=battle(s.uv,rgb);
            if(reserved.y>.5) rgb=film(rgb,1.);
        }
        rgb=projectArena(s,rgb);
    } else if (grade > 2.5) {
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
