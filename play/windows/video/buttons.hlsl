// BR native-size toolbar presentation only. No window messages or hit boxes.
#include "hud_signatures.hlsl"
Texture2D<float4> captureUI : register(t0);
SamplerState edgeUI : register(s0);
cbuffer Params : register(b0) {float2 sizeUI; float2 unusedSize; float4 unusedFlags;};
float3 measureUI(int2 c) {
    return captureUI.SampleLevel(edgeUI,(float2(c)+1.0)/sizeUI,0).rgb*255.;
}
float3 sampleUI(uint id,uint i) {
    uint v=samplesUI[id*12u+i];
    return float3(v>>16,(v>>8)&255u,v&255u);
}
float errorUI(int2 c,uint id) {
    float score=0.;
    [loop] for(uint j=0;j<12;j++) {
        float3 d=measureUI(c+deltaUI[j])-sampleUI(id,j);
        score+=dot(d,d);
        if(score>=17424.) break;
    }
    return score;
}
#ifdef SEARCH_UI
RWBuffer<uint> resultsUI : register(u0);
[numthreads(16,16,1)]
void locateUI(uint3 dispatchID : SV_DispatchThreadID) {
    int2 c=int2(dispatchID.xy);
    if(any(c<18)||any(c>=int2(sizeUI)-18)) return;
    uint region=(c.y<364?0x007fffffu:0u)|(c.y>=sizeUI.y-166?0xff800000u:0u);
    if(!region) return;
    uint3 rgb=min(uint3(measureUI(c)),255u)/32u;
    uint candidates=lookupUI[(rgb.x<<6)|(rgb.y<<3)|rgb.z]&region;
    [loop] while(candidates!=0u) {
        uint i=firstbitlow(candidates);
        candidates&=candidates-1u;
        float3 diff=abs(measureUI(c)-sampleUI(i,0));
        if(max(diff.r,max(diff.g,diff.b))>32.5) continue;
        float e=errorUI(c,i);
        if(e<17424.) {
            uint rank=min(254u,uint(e/69.));
            InterlockedMin(resultsUI[i],(rank<<24)|(dispatchID.y<<12)|dispatchID.x);
        }
    }
}
#else
Buffer<uint> centersUI : register(t1);
struct Button {
    float4 pos:SV_Position;
    float2 local:TEXCOORD0;
    nointerpolation uint style:TEXCOORD1;
};
Button buttonVS(uint v:SV_VertexID,uint id:SV_InstanceID) {
    Button r;
    r.style=id;
    r.local=0.;
    r.pos=float4(-3,-3,0,1);
    uint best=centersUI[id];
    if(best==0xffffffffu) return r;
    int2 c=int2(best&4095u,(best>>12)&4095u);
    // Require a second toolbar control in the same row, then recheck the live
    // source each frame. A pop-up or cut cannot inherit an earlier badge.
    bool paired=false;
    [loop] for(uint j=(id<23?0:23);j<(id<23?23:32);j++) {
        uint other=centersUI[j];
        int2 offset=abs(c-int2(other&4095u,(other>>12)&4095u));
        if(other!=0xffffffffu && offset.y<=5 && offset.x>=48 && offset.x<310) {paired=true;break;}
    }
    if(!paired || errorUI(c,id)>=17424.) return r;
    float radius=id<23?24.:21.;
    float2 corner=float2(v==1||v==4||v==5?1:-1,v==2||v==3||v==5?1:-1);
    r.local=corner*radius;
    r.pos=float4((float2(c)+r.local)/sizeUI*float2(2,-2)+float2(-1,1),0,1);
    return r;
}
float4 buttonPS(Button s):SV_Target {
    float2 q=s.local;
    float2 u=abs(q);
    float edge=max(max(u.x,u.y),.707107*(u.x+u.y));
    float radius=s.style<23?23.:20.;
    clip(radius-edge);
    clip(18.5-q.y);
    float3 ink=captureUI.Load(int3(int2(s.pos.xy),0)).rgb;
    float l=dot(ink,float3(.25,.65,.10));
    float3 hue=s.style%3==0?float3(.20,.85,1.):s.style%3==1?float3(.77,.56,1.):float3(.21,.96,.74);
    float3 low=float3(.035,.059,.17);
    float3 enamel=lerp(low,hue,saturate(l*1.36));
    enamel=lerp(enamel,float3(1.,.96,.81),smoothstep(.60,.97,l));
    float3 art=lerp(ink,enamel,.64)+.12*exp(-abs(q.x+.53*q.y+8.)*.55);
    float gap=radius-edge;
    float3 bevel=lerp(hue*.48,float3(.96,.99,1.),saturate(.52-(q.y+.4*q.x)*.023));
    float3 rim=gap<.85||gap>2.75?low:bevel;
    if(u.x<2.5 && q.y< -radius+5.) rim=float3(1.,.79,.42);
    return float4(saturate(lerp(rim,art,smoothstep(3.,4.,gap))),1);
}
#endif
