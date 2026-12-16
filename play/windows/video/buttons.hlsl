// BR native-size toolbar presentation only. No window messages or hit boxes.
#include "hud_signatures.hlsl"
#include "status.hlsl"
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
// A glow or counter may cover several samples, but not most of the glyph.
// Relax the check only at a previously verified native toolbar position.
bool stillVisible(int2 c,uint id) {
    uint votes=0;
    float sumError=0.;
    [loop] for(uint i=0;i<12;i++) {
        float3 delta=measureUI(c+deltaUI[i])-sampleUI(id,i);
        float e=dot(delta,delta);
        if(e<4700.) {votes++;sumError+=e;}
    }
    return votes>=8u && sumError<26000.;
}
// Test artwork inside the glyphs, avoiding adjacent values and counters.
float statusError(int2 c,uint id) {
    float score=0.;
    [loop] for(uint i=0;i<12u;i++) {
        uint n=(id-32u)*12u+i;
        uint v=statusColor[n];
        float3 d=measureUI(c+statusOffset[n])-float3(v>>16,(v>>8)&255u,v&255u);
        score+=dot(d,d);
        if(score>13500.) break;
    }
    return score;
}
#ifdef SEARCH_UI
Buffer<uint> priorUI : register(t1);
RWBuffer<uint> resultsUI : register(u0);
[numthreads(16,16,1)]
void locateUI(uint3 dispatchID : SV_DispatchThreadID) {
    // Seed a search with confirmed positions from the preceding pass.
    // A fresh match always wins against a retained position.
    if(dispatchID.y==0u && dispatchID.x<32u) {
        uint id=dispatchID.x;
        uint prior=priorUI[id];
        if(prior!=0xffffffffu) {
            int2 old=int2(prior&4095u,(prior>>12)&4095u);
            if(stillVisible(old,id))
                InterlockedMin(resultsUI[id],(prior&0xffffffu)|0xff000000u);
        }
    }
    int2 c=int2(dispatchID.xy);
    if(any(c<18)||any(c>=int2(sizeUI)-18)) return;
    if(c.x<540 && c.y<190) {
        [loop] for(uint k=32u;k<36u;k++) {
            float e=statusError(c,k);
            if(e<13500.) {
                uint quality=min(254u,uint(e/54.));
                InterlockedMin(resultsUI[k],(quality<<24)|(dispatchID.y<<12)|dispatchID.x);
            }
        }
    }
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
Texture2D<float4> emblemUI : register(t2);
// Known positions within the icon sheet. -1 retains the live emblem.
static const int badge[32]={
    16,17,18,-1,19,20,-1,21,-1,-1,-1,-1,-1,-1,-1,-1,
    -1,22,23,-1,-1,-1,-1,24,25,26,27,28,29,30,31,4};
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
    if(id>=32u) {
        if(statusError(c,id)>=13500.) return r;
        // Verify the spacing of two different glyphs before painting the wallet.
        if(id<35u) {
            uint mate=id==33u?32u:33u;
            uint hit=centersUI[mate];
            int2 anchor=int2(hit&4095u,(hit>>12)&4095u);
            int2 expected=id==32u?int2(74,27):(id==33u?int2(-74,-27):int2(-83,0));
            if(hit==0xffffffffu || any(abs(anchor-c-expected)>3) || statusError(anchor,mate)>=13500.) return r;
        }
        float2 dir=float2(v==1||v==4||v==5?1:-1,v==2||v==3||v==5?1:-1);
        r.local=dir;
        float2 halfSize=id==32u?float2(29,12):float2(12,12);
        r.pos=float4((float2(c)+dir*halfSize)/sizeUI*float2(2,-2)+float2(-1,1),0,1);
        return r;
    }
    // Require a second toolbar control in the same row, then recheck the live
    // source each frame. A pop-up or cut cannot inherit an earlier badge.
    bool paired=false;
    [loop] for(uint j=(id<23?0:23);j<(id<23?23:32);j++) {
        uint other=centersUI[j];
        int2 offset=abs(c-int2(other&4095u,(other>>12)&4095u));
        if(other!=0xffffffffu && offset.y<=5 && offset.x>=48 && offset.x<310) {paired=true;break;}
    }
    if(!paired || !stillVisible(c,id)) return r;
    if(badge[id]>=0 && errorUI(c,id)>=17424.) return r;
    float radius=id<23?24.:21.;
    float2 corner=float2(v==1||v==4||v==5?1:-1,v==2||v==3||v==5?1:-1);
    r.local=corner*radius;
    r.pos=float4((float2(c)+r.local)/sizeUI*float2(2,-2)+float2(-1,1),0,1);
    return r;
}
float4 emblem(uint tile,float2 uv) {
    return emblemUI.SampleLevel(edgeUI,(float2(tile%4u,tile/4u)+clamp(uv,.008,.992))/float2(4,8),0);
}
float4 buttonPS(Button s):SV_Target {
    if(s.style>=32u) {
        uint tile=s.style==32u?0u:(s.style==35u?1u:s.style-31u);
        float2 uv=s.local;
        float edge=length(uv);
        if(s.style==32u) {
            edge=length(float2(max(0.,abs(uv.x)*2.42-1.42),uv.y));
            uv.x*=2.42;
        }
        clip(1.-edge);
        float4 icon=emblem(tile,uv*.5+.5);
        float3 bg=edge>.88?float3(1.,.77,.36):float3(.055,.085,.15);
        return float4(lerp(bg,icon.rgb,abs(uv.x)<1.?icon.a:0.),1.);
    }
    float2 q=s.local;
    float2 u=abs(q);
    float edge=max(max(u.x,u.y),.707107*(u.x+u.y));
    float radius=s.style<23?23.:20.;
    clip(radius-edge);
    clip(18.5-q.y);
    float3 ink=captureUI.Load(int3(int2(s.pos.xy),0)).rgb;
    // Carved bezel, inset brass keylines, ivory corner studs and a top gem.
    // The source pictogram keeps its own color and animation.
    int2 p=int2(s.pos.xy);
    float3 around=(captureUI.Load(int3(p+int2(1,0),0)).rgb+
                   captureUI.Load(int3(p-int2(1,0),0)).rgb+
                   captureUI.Load(int3(p+int2(0,1),0)).rgb+
                   captureUI.Load(int3(p-int2(0,1),0)).rgb)*.25;
    float3 art=saturate(ink+.48*(ink-around));
    int tileId=badge[min(31u,s.style)];
    if(tileId>=0 && s.style<32u) {
        // Keep the notification corner and captions untouched.
        if(q.x>9. && q.y< -9.) discard;
        float4 glyph=emblem(uint(tileId),q/(2.*radius)+.5);
        art=lerp(float3(.052,.082,.145)+.10*saturate(1.-length(q)/radius),glyph.rgb,glyph.a);
    }
    float gap=radius-edge;
    float3 obsidian=float3(.064,.048,.061);
    float light=saturate(.54-(q.y+.48*q.x)*.023);
    float3 metal=lerp(float3(.46,.20,.09),float3(1.,.89,.62),light);
    float3 rim=gap<.88 || (gap>2.10 && gap<3.2)?obsidian:metal;
    float stud=abs(u.x-radius*.67)+abs(u.y-radius*.67);
    if(stud<1.9) rim=float3(1.,.96,.84);
    float jewel=u.x+abs(q.y+radius-3.);
    float3 result=lerp(rim,art,smoothstep(3.65,4.35,gap));
    if(jewel<3.6) result=jewel>2.6?obsidian:(jewel>1.5?metal:float3(1.,.98,.87));
    return float4(result,1.);
}
#endif
