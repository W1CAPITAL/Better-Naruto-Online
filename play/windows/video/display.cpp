// Optional presentation helper. Processes only the launcher's visible window,
// in GPU memory. Only the live view passes mouse clicks to the host.
#define WIN32_LEAN_AND_MEAN
#define NOMINMAX
#include <windows.h>
#include <timeapi.h>
#include <d3d11.h>
#include <dxgi.h>
#include <dxgi1_2.h>
#include <winrt/base.h>
#include <winrt/Windows.Foundation.h>
#include <winrt/Windows.Graphics.Capture.h>
#include <winrt/Windows.Graphics.DirectX.Direct3D11.h>
#include <windows.graphics.capture.interop.h>
#include <windows.graphics.directx.direct3d11.interop.h>
#include <algorithm>
#include <atomic>
#include <chrono>
#include <cmath>
#include <cstdio>
#include <filesystem>
#include <fstream>
#include <stdexcept>
#include <thread>
#include <vector>
#include <memory>
#include "cadence.h"
#include "display_hud.h"
using winrt::com_ptr;
using winrt::check_hresult;
using namespace winrt::Windows::Graphics;
using namespace winrt::Windows::Graphics::Capture;
using Clock = std::chrono::steady_clock;
namespace fs = std::filesystem;

struct Surface {
    unsigned w = 0, h = 0;
    com_ptr<ID3D11Texture2D> data;
    com_ptr<ID3D11ShaderResourceView> read;
    com_ptr<ID3D11RenderTargetView> write;
};

std::pair<unsigned,unsigned> filterSize(unsigned w,unsigned h,bool upscale) {
    if (!upscale || w>=3840 || h>=2160) return {w,h};
    // Panels such as 1366 x 768 are within one source pixel of 16:9.
    if (std::abs(double(w)-double(h)*16./9.)<=1.) return {3840,2160};
    double scale=std::min(3840./w,2160./h);
    return {unsigned(std::round(w*scale)),unsigned(std::round(h*scale))};
}

struct Screen {
    com_ptr<ID3D11Device> device;
    com_ptr<ID3D11DeviceContext> context;
    com_ptr<IDXGISwapChain> swap;
    com_ptr<ID3D11Buffer> params;
    com_ptr<ID3D11SamplerState> sampler;
    com_ptr<ID3D11VertexShader> vertex;
    com_ptr<ID3D11PixelShader> picture, enlarge, sharpen, vectors, midpoint;
    Surface emblems, source, big, crisp, last, next, motion, output;
    bool fsr, color, smooth, remaster, lite;
    com_ptr<ID3D11ComputeShader> locate;
    com_ptr<ID3D11VertexShader> buttonVS;
    com_ptr<ID3D11PixelShader> buttonPS;
    com_ptr<ID3D11Buffer> priorCenters, currentCenters;
    com_ptr<ID3D11ShaderResourceView> priorPositions;
    com_ptr<ID3D11ShaderResourceView> positions;
    com_ptr<ID3D11UnorderedAccessView> matches;
    Clock::time_point nextSearch{};
    bool flowReady=false;
    bool fx=false, split=false;
    Surface candidate, probe;
    bool cinema=false,strong=false,winter=false;
    com_ptr<ID3D11PixelShader> changed;
    com_ptr<ID3D11Query> difference;

    static std::vector<char> shader(const char* name,const char* suffix=".cso") {
        wchar_t path[32768]{};
        if (!GetModuleFileNameW(nullptr,path,32768)) throw winrt::hresult_error(E_FAIL);
        std::ifstream f(fs::path(path).parent_path() / (std::string(name)+suffix),std::ios::binary);
        if (!f) throw std::runtime_error(name);
        return {std::istreambuf_iterator<char>(f),std::istreambuf_iterator<char>()};
    }

    void allocate(Surface& s,unsigned w,unsigned h,DXGI_FORMAT fmt=DXGI_FORMAT_B8G8R8A8_UNORM) {
        s.w = w;
        s.h = h;
        D3D11_TEXTURE2D_DESC desc{};
        desc.Width=w; desc.Height=h; desc.MipLevels=1; desc.ArraySize=1;
        desc.Format=fmt; desc.SampleDesc.Count=1;
        desc.BindFlags=D3D11_BIND_SHADER_RESOURCE|D3D11_BIND_RENDER_TARGET;
        check_hresult(device->CreateTexture2D(&desc,nullptr,s.data.put()));
        check_hresult(device->CreateShaderResourceView(s.data.get(),nullptr,s.read.put()));
        check_hresult(device->CreateRenderTargetView(s.data.get(),nullptr,s.write.put()));
    }

    Screen(HWND window,unsigned w,unsigned h,int flags,bool test=false)
        : fsr(flags&1),color(flags&2),smooth(flags&4),remaster(flags&16),lite(flags&32) {
        const D3D_FEATURE_LEVEL level = D3D_FEATURE_LEVEL_11_0;
        check_hresult(D3D11CreateDevice(nullptr,test?D3D_DRIVER_TYPE_WARP:D3D_DRIVER_TYPE_HARDWARE,
            nullptr,D3D11_CREATE_DEVICE_BGRA_SUPPORT,&level,1,D3D11_SDK_VERSION,
            device.put(),nullptr,context.put()));
        if (window) {
            // Limit GPU work ahead of user input, including when uncapped.
            if (auto queue=device.try_as<IDXGIDevice1>()) queue->SetMaximumFrameLatency(1);
            com_ptr<IDXGIAdapter> adapter;
            com_ptr<IDXGIFactory> factory;
            check_hresult(device.as<IDXGIDevice>()->GetAdapter(adapter.put()));
            check_hresult(adapter->GetParent(__uuidof(IDXGIFactory),factory.put_void()));
            DXGI_SWAP_CHAIN_DESC desc{};
            desc.BufferDesc.Width=w; desc.BufferDesc.Height=h;
            desc.BufferDesc.Format=DXGI_FORMAT_B8G8R8A8_UNORM;
            desc.SampleDesc.Count=1; desc.BufferUsage=DXGI_USAGE_RENDER_TARGET_OUTPUT;
            desc.BufferCount=2; desc.OutputWindow=window; desc.Windowed=TRUE;
            desc.SwapEffect=DXGI_SWAP_EFFECT_DISCARD;
            check_hresult(factory->CreateSwapChain(device.get(),&desc,swap.put()));
            factory->MakeWindowAssociation(window,DXGI_MWA_NO_ALT_ENTER);
            output.w=w; output.h=h;
            check_hresult(swap->GetBuffer(0,__uuidof(ID3D11Texture2D),output.data.put_void()));
            check_hresult(device->CreateRenderTargetView(output.data.get(),nullptr,output.write.put()));
        } else allocate(output,w,h);

        auto vs=shader("fullscreenVS");
        check_hresult(device->CreateVertexShader(vs.data(),vs.size(),nullptr,vertex.put()));
        auto pixel=[&](const char* name,com_ptr<ID3D11PixelShader>& dest) {
            auto bytes=shader(name);
            check_hresult(device->CreatePixelShader(bytes.data(),bytes.size(),nullptr,dest.put()));
        };
        pixel("picture",picture);
        pixel("enlarge",enlarge);
        pixel("sharpen",sharpen);
        pixel("vectors",vectors);
        pixel("midpoint",midpoint);
        D3D11_BUFFER_DESC cb{};
        cb.ByteWidth=32; cb.BindFlags=D3D11_BIND_CONSTANT_BUFFER;
        check_hresult(device->CreateBuffer(&cb,nullptr,params.put()));
        D3D11_SAMPLER_DESC sd{};
        sd.Filter=D3D11_FILTER_MIN_MAG_MIP_LINEAR;
        sd.AddressU=sd.AddressV=sd.AddressW=D3D11_TEXTURE_ADDRESS_CLAMP;
        sd.ComparisonFunc=D3D11_COMPARISON_NEVER;
        sd.MaxLOD=D3D11_FLOAT32_MAX;
        check_hresult(device->CreateSamplerState(&sd,sampler.put()));
        context->IASetPrimitiveTopology(D3D11_PRIMITIVE_TOPOLOGY_TRIANGLELIST);
        context->VSSetShader(vertex.get(),nullptr,0);
        auto s=sampler.get();
        context->PSSetSamplers(0,1,&s);
        auto buffer=params.get();
        context->PSSetConstantBuffers(0,1,&buffer);

        allocate(source,w,h);
        if ((flags&2048) && w<=4096 && h<=4096) {
            auto search=shader("locateUI"),vsUI=shader("buttonVS");
            check_hresult(device->CreateComputeShader(search.data(),search.size(),nullptr,locate.put()));
            check_hresult(device->CreateVertexShader(vsUI.data(),vsUI.size(),nullptr,buttonVS.put()));
            pixel("buttonPS",buttonPS);
            D3D11_BUFFER_DESC bd{};
            auto atlas=shader("emblems",".rgba");
            if (atlas.size()!=768u*2304u*4u) throw std::runtime_error("emblems");
            allocate(emblems,768,2304,DXGI_FORMAT_R8G8B8A8_UNORM);
            context->UpdateSubresource(emblems.data.get(),0,nullptr,atlas.data(),768*4,0);
            bd.ByteWidth=36*sizeof(UINT);
            bd.BindFlags=D3D11_BIND_SHADER_RESOURCE|D3D11_BIND_UNORDERED_ACCESS;
            com_ptr<ID3D11Buffer> hits;
            check_hresult(device->CreateBuffer(&bd,nullptr,hits.put()));
            currentCenters=hits;
            std::vector<UINT> initial(36,~0u);
            D3D11_SUBRESOURCE_DATA init{};
            init.pSysMem=initial.data();
            check_hresult(device->CreateBuffer(&bd,&init,priorCenters.put()));
            D3D11_SHADER_RESOURCE_VIEW_DESC rd{};
            rd.Format=DXGI_FORMAT_R32_UINT;
            rd.ViewDimension=D3D11_SRV_DIMENSION_BUFFER;
            rd.Buffer.NumElements=36;
            check_hresult(device->CreateShaderResourceView(priorCenters.get(),&rd,priorPositions.put()));
            check_hresult(device->CreateShaderResourceView(hits.get(),&rd,positions.put()));
            D3D11_UNORDERED_ACCESS_VIEW_DESC ud{};
            ud.Format=DXGI_FORMAT_R32_UINT;
            ud.ViewDimension=D3D11_UAV_DIMENSION_BUFFER;
            ud.Buffer.NumElements=36;
            check_hresult(device->CreateUnorderedAccessView(hits.get(),&ud,matches.put()));
            context->VSSetConstantBuffers(0,1,&buffer);
            context->CSSetConstantBuffers(0,1,&buffer);
            context->VSSetSamplers(0,1,&s);
            context->CSSetSamplers(0,1,&s);
        }
        fx=(flags&64)!=0;
        cinema=(flags&512)!=0;
        strong=(flags&1024)!=0;
        winter=(flags&4096)!=0;
        split=fx && (flags&128);
        if (smooth) {
            allocate(next,w,h);
            allocate(candidate,w,h);
            allocate(probe,std::min(w,256u),std::min(h,144u));
            pixel("changed",changed);
            D3D11_QUERY_DESC desc{D3D11_QUERY_OCCLUSION,0};
            check_hresult(device->CreateQuery(&desc,difference.put()));
        }
        if (smooth) {
            allocate(last,w,h);
            allocate(motion,(w+7)/8,(h+7)/8,DXGI_FORMAT_R16G16B16A16_FLOAT);
        }
        if (fsr) {
            auto [bx,by]=filterSize(w,h,(flags&8)!=0);
            if (test) { bx=w*2; by=h*2; }
            if (bx>w || by>h) allocate(big,bx,by);
            allocate(crisp,bx,by);
        }
    }

    void draw(Surface& dst,Surface& src,com_ptr<ID3D11PixelShader> const& ps,bool grade=false,
              Surface* older=nullptr,Surface* flow=nullptr,float phase=.5f) {
        float treatment=fx ? ((cinema && !fsr) ? 5.f : 4.f) : (lite?3.f:(remaster?2.f:1.f));
        const float sizes[8]={float(src.w),float(src.h),float(dst.w),float(dst.h),
            grade?treatment:0.f,phase,split?1.f:0.f,strong?1.f:0.f};
        context->UpdateSubresource(params.get(),0,nullptr,sizes,0,0);
        const D3D11_VIEWPORT vp={0,0,float(dst.w),float(dst.h),0,1};
        context->RSSetViewports(1,&vp);
        auto rtv=dst.write.get();
        context->OMSetRenderTargets(1,&rtv,nullptr);
        context->PSSetShader(ps.get(),nullptr,0);
        ID3D11ShaderResourceView* inputs[]={src.read.get(),older?older->read.get():nullptr,
                                          flow?flow->read.get():nullptr};
        context->PSSetShaderResources(0,3,inputs);
        context->Draw(3,0);
        ID3D11ShaderResourceView* empty[3]{};
        context->PSSetShaderResources(0,3,empty);
        context->OMSetRenderTargets(0,nullptr,nullptr);
    }

    // Return 0 only when the sample grid is identical. A busy GPU gets one
    // short yield. If the result is late, count this frame as
    // unverified rather than blocking live display or losing input feedback.
    int distinct(bool testing=false) {
        context->Begin(difference.get());
        draw(probe,candidate,changed,false,&source);
        context->End(difference.get());
        UINT64 n=0;
        HRESULT result=context->GetData(difference.get(),&n,sizeof(n),0);
        for(int retry=0;result==S_FALSE && retry<(testing?100:1);++retry) {
            Sleep(1);
            result=context->GetData(difference.get(),&n,sizeof(n),D3D11_ASYNC_GETDATA_DONOTFLUSH);
        }
        check_hresult(result);
        if (result!=S_OK) return -1;
        if (n==0) return 0;
        // An opened panel, cutscene or camera jump should display at once.
        return n*8>=UINT64(probe.w)*probe.h ? 2 : 1;
    }

    void buttons(Surface& target) {
        const float sizes[8]={float(source.w),float(source.h)};
        context->UpdateSubresource(params.get(),0,nullptr,sizes,0,0);
        ID3D11ShaderResourceView* inputs[]={source.read.get(),positions.get()};
        ID3D11ShaderResourceView* none[2]{};
        const auto now=Clock::now();
        if (now>=nextSearch) {
            nextSearch=now+std::chrono::milliseconds(80);
            const UINT empty[4]={~0u,~0u,~0u,~0u};
            auto hits=matches.get();
            context->ClearUnorderedAccessViewUint(hits,empty);
            context->CSSetShader(locate.get(),nullptr,0);
            auto prior=priorPositions.get();
            context->CSSetShaderResources(1,1,&prior);
            context->CSSetShaderResources(0,1,inputs);
            context->CSSetUnorderedAccessViews(0,1,&hits,nullptr);
            context->Dispatch((source.w+15)/16,(source.h+15)/16,1);
            hits=nullptr;
            context->CSSetUnorderedAccessViews(0,1,&hits,nullptr);
            context->CSSetShaderResources(0,2,none);
            context->CopyResource(priorCenters.get(),currentCenters.get());
        }
        const D3D11_VIEWPORT vp={0,0,float(target.w),float(target.h),0,1};
        context->RSSetViewports(1,&vp);
        auto rtv=target.write.get();
        context->OMSetRenderTargets(1,&rtv,nullptr);
        context->VSSetShader(buttonVS.get(),nullptr,0);
        context->VSSetShaderResources(0,2,inputs);
        context->PSSetShader(buttonPS.get(),nullptr,0);
        context->PSSetShaderResources(0,1,inputs);
        auto atlas=emblems.read.get();
        context->PSSetShaderResources(2,1,&atlas);
        context->DrawInstanced(6,36,0,0);
        context->PSSetShaderResources(2,1,none);
        context->VSSetShader(vertex.get(),nullptr,0);
        context->VSSetShaderResources(0,2,none);
        context->PSSetShaderResources(0,1,none);
        context->OMSetRenderTargets(0,nullptr,nullptr);
    }

    void process() {
        flowReady=false;
        if (smooth) std::swap(last,next);
        if (big.w) draw(big,source,enlarge);
        if (fsr) draw(crisp,big.w?big:source,sharpen);
        // No intermediate native-size allocation or extra blit without
        // interpolation. In FPS-only mode preserve the source without a shader.
        Surface& dest=smooth ? next : output;
        if (!fsr && !color && !lite && !fx && !winter)
            context->CopyResource(dest.data.get(),source.data.get());
        else
            draw(dest,fsr?crisp:source,picture,color || lite || fx,split?&source:nullptr,
                 nullptr,winter?1.f:0.f);
        if (locate && !smooth) buttons(dest);
    }

    void present(float phase) {
        if (phase<1.f) {
            if (!flowReady) draw(motion,next,vectors,false,&last);
            flowReady=true;
            draw(output,next,midpoint,false,&last,&motion,phase);
        } else if (smooth) {
            context->CopyResource(output.data.get(),next.data.get());
        }
        // Keep controls out of flow estimation and sample the native frame
        // once at the final resolution, even for synthesized output frames.
        if (locate && smooth) buttons(output);
        if (swap) check_hresult(swap->Present(0,0));
    }

    // Single-pixel test probe, never used with a real window.
    int sample(Surface& s,int x,int y,int channel=2) {
        if (swap) throw std::logic_error("offline only");
        D3D11_TEXTURE2D_DESC d{};
        s.data->GetDesc(&d);
        d.Usage=D3D11_USAGE_STAGING; d.BindFlags=0; d.CPUAccessFlags=D3D11_CPU_ACCESS_READ;
        com_ptr<ID3D11Texture2D> staging;
        check_hresult(device->CreateTexture2D(&d,nullptr,staging.put()));
        context->CopyResource(staging.get(),s.data.get());
        D3D11_MAPPED_SUBRESOURCE m{};
        check_hresult(context->Map(staging.get(),0,D3D11_MAP_READ,0,&m));
        int result=static_cast<unsigned char*>(m.pData)[y*m.RowPitch+4*x+channel];
        context->Unmap(staging.get(),0);
        return result;
    }
};

#include "replay.h"

bool testReplay(Screen& gpu) {
    VideoHistory history;
    Playback clock;
    clock.command('p',0.);
    // Overwrite older frames. Check color and order after wrap-around.
    for (int i=0;i<150;i++) {
        float c=i/200.f;
        float gray[]={c,c,c,1};
        gpu.context->ClearRenderTargetView(gpu.source.write.get(),gray);
        history.append(gpu,i*.1);
        if (history.frames.size()>VideoHistory::limit || history.show(gpu,clock,i*.1)) return false;
    }
    if (history.frames.size()<90 || history.frames.front().time<4.89) return false;
    clock.command('p',15.);
    if (!history.show(gpu,clock,15.) || clock.cursor < 5.) return false;
    int first=gpu.sample(gpu.output,32,18);
    clock.advance(16.);
    if (!history.show(gpu,clock,16.) || std::abs(clock.cursor-7.)>.11 ||
            gpu.sample(gpu.output,32,18) <= first) return false;
    clock.command('3',16.);
    clock.advance(17.);
    if (std::abs(clock.cursor-10.)>.11) return false;
    clock.command('p',17.);
    clock.advance(18.);
    if (clock.mode!=Playback::Reading || std::abs(clock.cursor-10.)>.11) return false;
    clock.command('p',18.);
    clock.advance(22.2);
    if (clock.mode!=Playback::Live) return false;
    clock.command('p',23.);
    clock.command('l',24.);
    history.clear();
    for (int rate=2; rate<=10; ++rate) {
        Playback sample;
        sample.command('p',0.);
        sample.command(char('0'+rate%10),1.);
        sample.command('p',5.);
        sample.advance(5.25);
        if (sample.rate!=rate || std::abs(sample.cursor-rate*.25)>.001) return false;
        sample.advance(11.);
        if (sample.mode!=Playback::Live || sample.cursor!=11.) return false;
    }
    printf("PASS replay: 150 frames, pause, 2x-10x, catch-up and live reset\n");
    return history.frames.empty() && clock.mode==Playback::Live;
}

int offline() {
    if (filterSize(1366,768,true)!=std::pair{3840u,2160u} ||
        filterSize(1600,1200,true)!=std::pair{2880u,2160u} ||
        filterSize(1366,768,false)!=std::pair{1366u,768u}) return 30;
    {
        Screen bar(nullptr,194,96,2048,true);
        std::vector<UINT> rgb(194*96,0xff404040u);
        const int dx[]={0,-10,9,-8,7,12,-13,0,0,6,-5,3};
        const int dy[]={0,-8,8,7,-10,0,0,12,-12,4,4,-6};
        const UINT colors[]={0x56300fu,0x06272eu,0xc47c38u,0x532717u,0x402509u,0x3e1d04u,0x102d38u,0xcecfc5u,0xdaa151u,0xffea74u,0xd99643u,0x340c02u,0xfed9c1u,0xd29da7u,0xfff7feu,0xbb5733u,0xb3443bu,0xf6f2f0u,0x8d9099u,0xf7d2c7u,0xde4b50u,0xc14f41u,0xb94f47u,0xead1b6u,};
        for(int j=0;j<24;++j)
            for(int x=0;x<2;++x) for(int y=0;y<2;++y)
                rgb[194*(45+y+dy[j%12])+45+85*(j/12)+x+dx[j%12]]=0xff000000u|colors[j];
        bar.context->UpdateSubresource(bar.source.data.get(),0,nullptr,rgb.data(),194*4,0);
        bar.process();
        if(bar.sample(bar.output,45,45)==0x56 || bar.sample(bar.output,45,69)!=64) return 52;
        // Native and interpolated presentations must agree on the same control.
        for(int preset : {4,68,576,32,1631}) {
            Screen filtered(nullptr,194,96,2048|preset,true);
            filtered.context->UpdateSubresource(filtered.source.data.get(),0,nullptr,rgb.data(),194*4,0);
            filtered.process();
            filtered.present(1.f);
            if(filtered.sample(filtered.output,45,24)!=bar.sample(bar.output,45,24)) return 55;
            if(filtered.smooth) {
                filtered.process();
                filtered.present(.5f);
                if(filtered.sample(filtered.output,45,24)!=bar.sample(bar.output,45,24)) return 56;
            }
        }
        printf("PASS toolbar across FPS, battle, cinema, lite and UHD including intermediate frames\n");
        // A dialogue dims the toolbar but leaves the same controls in place.
        const int rim=bar.sample(bar.output,45,24);
        auto dimmed=rgb;
        for(auto& pixel:dimmed) pixel=0xff000000u|((pixel&0xfcfcfcu)>>2);
        bar.context->UpdateSubresource(bar.source.data.get(),0,nullptr,dimmed.data(),194*4,0);
        bar.nextSearch={};
        bar.process();
        if(abs(4*bar.sample(bar.output,45,24)-rim)>5) return 57;
        // A transient highlight covers the search anchor and two more samples.
        for(int j=0;j<3;++j)
            for(int x=0;x<2;++x) for(int y=0;y<2;++y)
                rgb[194*(45+y+dy[j])+45+x+dx[j]]=0xffffffffu;
        bar.context->UpdateSubresource(bar.source.data.get(),0,nullptr,rgb.data(),194*4,0);
        bar.nextSearch={};
        bar.process();
        if(bar.sample(bar.output,45,24)==64) return 54;
        float gray[]={.25f,.25f,.25f,1.f};
        bar.context->ClearRenderTargetView(bar.source.write.get(),gray);
        bar.process();
        if(bar.sample(bar.output,45,45)!=64) return 53;
        printf("PASS toolbar detection, caption exclusion and stale overlay removal\n");
    }
    {
        // Exercise the real pixel shader. A green field should turn pale,
        // while a saturated red marker and the top strip keep their colours.
        Screen snow(nullptr,640,420,4096,true);
        auto probe=[&](float red,float green,float blue) {
            float rgba[]={red,green,blue,1.f};
            snow.context->ClearRenderTargetView(snow.source.write.get(),rgba);
            snow.process();
            return snow.sample(snow.output,320,210);
        };
        if (probe(.36f,.68f,.12f)<146 || abs(snow.sample(snow.output,320,10)-92)>2) return 58;
        if (abs(snow.sample(snow.output,320,210,0)-snow.sample(snow.output,320,210))>5) return 61;
        if (abs(probe(.90f,.08f,.03f)-230)>2) return 59;
        if (abs(probe(.47f,.47f,.47f)-120)>2) return 60;
        // Exercise the actual startup profile, then the low-load recovery path.
        for (int mode : {68,0}) {
            Screen themed(nullptr,640,420,4096|2048|mode,true);
            float grass[]={.36f,.68f,.12f,1.f};
            themed.context->ClearRenderTargetView(themed.source.write.get(),grass);
            themed.process();
            themed.present(1.f);
            if (themed.sample(themed.output,320,210)<146) return 62;
            if (themed.smooth) {
                themed.process();
                themed.present(.5f);
                if (themed.sample(themed.output,320,210)<146) return 63;
            }
        }
        printf("PASS winter terrain, neutral text and red marker preservation\n");
    }
    Cadence limits;
    if (!limits.select('d') || limits.target!=30 ||
        !limits.select('e') || limits.target!=45) return 31;
    LatencyGuard guard;
    guard.overload(10.);
    if (guard.allow(11.) || !guard.allow(11.51)) return 32;
    for (int preset : {32,27,4}) {
        Screen quick(nullptr,64,36,preset,true);
        float gray[]={.4f,.4f,.4f,1.f};
        quick.context->ClearRenderTargetView(quick.source.write.get(),gray);
        quick.process();
        quick.present(1.f);
        int value=quick.sample(quick.output,32,18);
        if (value<90 || value>114 || (preset==32 && (quick.next.w || quick.motion.w || quick.crisp.w))) return 33;
    }
    printf("PASS direct, lite, 4K geometry, 30/45 Hz, automatic latency guard\n");
    {
        Screen combat(nullptr,96,54,68,true);
        float dark[]={.14f,.16f,.19f,1.f};
        combat.context->ClearRenderTargetView(combat.source.write.get(),dark);
        combat.context->ClearRenderTargetView(combat.candidate.write.get(),dark);
        if (combat.distinct(true)!=0) return 34;
        float brighter[]={.40f,.40f,.40f,1.f};
        combat.context->ClearRenderTargetView(combat.candidate.write.get(),brighter);
        if (combat.distinct(true)!=2) return 35;
        combat.split=true;
        combat.process();
        combat.present(1.f);
        int original=combat.sample(combat.output,24,24);
        int f1=combat.sample(combat.output,72,24),f2=combat.sample(combat.output,74,24);
        if (abs(original-36)>1 || abs(f1-f2)<3 || abs(combat.sample(combat.output,72,1)-36)>1) return 36;
        printf("PASS GPU repeat, change, FX split %d / weave %d and %d, HUD preserved\n",original,f1,f2);
        // Replay a 30 Hz input delivered twice per animation frame.
        combat.split=false;
        combat.fx=false;
        Cadence testPace(60);
        int inputs=0,duplicates=0,interpolated=0,submitted=0;
        for(int i=0;i<61;++i) {
            float v=.2f+.01f*((i+1)/2);
            float tex[]={v,v,v,1.f};
            combat.context->ClearRenderTargetView(combat.candidate.write.get(),tex);
            int delta=i==0 ? 1 : combat.distinct(true);
            if (delta<0) return 37;
            if (!delta) ++duplicates;
            else {
                std::swap(combat.candidate,combat.source);
                combat.process();
                testPace.plan(i!=0,2./60.);
                ++inputs;
            }
            if(testPace.pending()) {
                float phase=testPace.next();
                combat.present(phase);
                ++submitted;
                if (phase<1.f) ++interpolated;
            }
        }
        if(inputs!=31 || duplicates!=30 || interpolated!=30 || submitted!=61) return 38;
        printf("PASS WARP initial frame + 30 changes, %d repeats, %d generated, %d outputs\n",duplicates,interpolated,submitted-1);
    }
    {
        RenderBudget limit;
        if (limit.exceeded(.03,2) || limit.exceeded(.01,0) || limit.exceeded(.91,32) ||
            limit.exceeded(.7,14) || !limit.exceeded(.77,11) || limit.exceeded(.3,15)) return 42;
        Screen layers(nullptr,96,60,64|512,true);
        std::vector<unsigned> frame(96*60,0xffc2331f);
        auto drawFrame=[&]() {
            layers.context->UpdateSubresource(layers.source.data.get(),0,nullptr,frame.data(),96*4,0);
            layers.process();
        };
        drawFrame();
        const int base=layers.sample(layers.output,10,10);
        for(int y=14;y<46;++y)
            for(int x=22;x<66;++x) frame[y*96+x]=0xff3075ba;
        drawFrame();
        const int panel=layers.sample(layers.output,30,25);
        const int outside=layers.sample(layers.output,10,10);
        printf("WARP current background %d, outside panel %d, inside panel %d\n",base,outside,panel);
        if (std::abs(outside-base)>1 || std::abs(panel-base)<50) return 43;
        std::fill(frame.begin(),frame.end(),0xffc2331f);
        drawFrame();
        if (std::abs(layers.sample(layers.output,30,25)-base)>1) return 44;
        printf("PASS only current client pixels during panel open and close\n");
    }

    // Translation of a hard silhouette. The intermediate edge must move,
    // rather than just reporting an extra presentation of the latest frame.
    {
        Screen slide(nullptr,96,56,4,true);
        auto stripe=[&](int left) {
            std::vector<unsigned> pixels(96*56,0xff151515);
            for(int y=8;y<48;++y)
                for(int x=left;x<left+40;++x) pixels[y*96+x]=0xffeaeaea;
            slide.context->UpdateSubresource(slide.source.data.get(),0,nullptr,pixels.data(),96*4,0);
            slide.process();
        };
        stripe(24);
        stripe(32);
        slide.present(.25f);
        int early=slide.sample(slide.output,28,28);
        slide.present(.75f);
        int late=slide.sample(slide.output,28,28);
        printf("WARP moving edge at x=28: %d -> %d\n",early,late);
        if (early<165 || late>85) return 39;
    }
    {
        Screen occlusion(nullptr,96,56,4,true);
        const float background[]={.08f,.08f,.08f,1.f};
        occlusion.context->ClearRenderTargetView(occlusion.source.write.get(),background);
        occlusion.process();
        std::vector<unsigned> pixels(96*56,0xff141414);
        for(int y=16;y<40;++y)
            for(int x=20;x<52;++x) pixels[y*96+x]=0xffe8c878;
        occlusion.context->UpdateSubresource(occlusion.source.data.get(),0,nullptr,pixels.data(),96*4,0);
        occlusion.process();
        for (const float phase : {.25f,.5f,.75f}) {
            occlusion.present(phase);
            if (std::abs(occlusion.sample(occlusion.output,32,28)-232)>1) return 45;
        }
        occlusion.context->ClearRenderTargetView(occlusion.source.write.get(),background);
        occlusion.process();
        occlusion.present(.5f);
        if (std::abs(occlusion.sample(occlusion.output,32,28)-20)>1) return 46;
        printf("PASS interpolation keeps current pixels when a panel appears or disappears\n");
    }
    Screen gpu(nullptr,64,36,15,true);
    auto frame=[&](float value) {
        float gray[]={value,value,value,1};
        gpu.context->ClearRenderTargetView(gpu.source.write.get(),gray);
        gpu.process();
        gpu.present(1.f);
        return gpu.sample(gpu.output,32,18);
    };
    int a=frame(.40f);
    int b=frame(.46f);
    gpu.present(.5f);
    int m=gpu.sample(gpu.output,32,18);
    int big=gpu.sample(gpu.big,127,71);
    printf("WARP RGB %d -> %d -> %d / FSR %ux%u edge %d\n",a,m,b,gpu.big.w,gpu.big.h,big);
    if (a<85 || m<=a || m>=b || b>135 || gpu.big.w!=128 || abs(big-117)>3) return 12;
    for (int target : {60,90,120,0}) {
        Cadence pace(target);
        if ((target==0)!=(pace.period().count()==0)) return 17;
        if (target && std::abs(pace.period().count()*target-1000000000LL)>60) return 18;
        pace.plan(true,1./30);
        int prev=a, outputs=0;
        while (pace.pending()) {
            gpu.present(pace.next());
            int c=gpu.sample(gpu.output,32,18);
            if (c<=prev || c>b) return 19;
            prev=c;
            ++outputs;
        }
        if (prev!=b || outputs!=(target ? target/30 : 4)) return 20;
        printf("PASS target %d, %d presentations per 30 Hz pair, period %lld ns\n",
               target,outputs,(long long)pace.period().count());
    }
    // Exercise five distinct time positions on the GPU, including the
    // source frame. Reusing a midpoint for the extra slots must fail.
    for (int target : {120,0}) {
        Cadence pace(target);
        pace.plan(true,1./24);
        int prev=a, outputs=0;
        while (pace.pending()) {
            gpu.present(pace.next());
            const int c=gpu.sample(gpu.output,32,18);
            if (c<=prev || c>b) return 21;
            prev=c;
            ++outputs;
        }
        if (prev!=b || outputs!=5) return 22;
    }
    for (int target : {60,90,120,0}) {
        Cadence pace(target);
        int count=0;
        for (int i=0;i<24*60;i++) {
            pace.plan(true,1./24);
            count+=pace.slots;
        }
        if (count!=60*(target ? target : 120)) return 23;
        printf("PASS 24 Hz source, preset %d: %d scheduled outputs over 60 simulated seconds\n",
               target,count);
    }
    Cadence uneven(120);
    uneven.plan(true,2./60);
    if (uneven.slots!=4) return 24;
    uneven.plan(true,3./60);
    if (uneven.slots!=6) return 25;
    uneven.skipLate();
    if (uneven.next()!=1.f || uneven.pending()) return 26;
    uneven.plan(true,.2);
    if (uneven.slots!=1) return 27;
    printf("PASS WARP: five distinct phases, uneven 24 Hz, late frame and reset\n");
    frame(.9f);
    gpu.present(.5f);
    if (gpu.sample(gpu.output,32,18)<218) return 13;
    if (!testReplay(gpu)) return 14;
    gpu.remaster=true;
    int neutral=frame(.50f);
    if (neutral<120 || neutral>136) return 15;
    printf("PASS remaster: RGB midgray %d\n",neutral);
    return 0;
}

bool validHost(HWND hwnd, DWORD pid) {
    DWORD owner=0;
    return IsWindow(hwnd) && GetWindowThreadProcessId(hwnd,&owner) && owner==pid;
}

// Read only the launcher's private command pipe. No access to the client's input.
void pollCommands(Playback& replay,Cadence& pace,double now,DisplayHud& hud) {
    HANDLE pipe=GetStdHandle(STD_INPUT_HANDLE);
    DWORD bytes=0;
    if (!pipe || pipe==INVALID_HANDLE_VALUE || !PeekNamedPipe(pipe,nullptr,0,nullptr,&bytes,nullptr) || !bytes) return;
    char keys[32];
    DWORD n=0;
    if (ReadFile(pipe,keys,std::min<DWORD>(bytes,sizeof keys),&n,nullptr))
        for (DWORD i=0;i<n;i++) {
            if (keys[i]=='h') hud.toggle();
            else if (!pace.select(keys[i])) replay.command(keys[i],now);
        }
}

void passMouse(HWND layer,bool live) {
    auto style=GetWindowLongPtrW(layer,GWL_EXSTYLE);
    SetWindowLongPtrW(layer,GWL_EXSTYLE,live ? style | WS_EX_TRANSPARENT : style & ~LONG_PTR(WS_EX_TRANSPARENT));
}

int displayTarget(HWND host) {
    MONITORINFOEXW monitor{};
    monitor.cbSize=sizeof monitor;
    DEVMODEW mode{};
    mode.dmSize=sizeof mode;
    if (!GetMonitorInfoW(MonitorFromWindow(host,MONITOR_DEFAULTTONEAREST),
                         reinterpret_cast<MONITORINFO*>(&monitor)) ||
        !EnumDisplaySettingsW(monitor.szDevice,ENUM_CURRENT_SETTINGS,&mode)) return 60;
    const auto hz=mode.dmDisplayFrequency;
    return hz>=119 ? 120 : hz>=89 ? 90 : 60;
}

int project(HWND host, DWORD pid, int flags, bool test, HWND bar=nullptr, int rate=2,
            bool pauseOnStart=false, bool exercise=false, int fps=60, bool testFocus=false) {
    if (!validHost(host,pid) || !GraphicsCaptureSession::IsSupported()) return 2;
    auto factory=winrt::get_activation_factory<GraphicsCaptureItem,IGraphicsCaptureItemInterop>();
    GraphicsCaptureItem item{nullptr};
    check_hresult(factory->CreateForWindow(host,winrt::guid_of<GraphicsCaptureItem>(),winrt::put_abi(item)));
    auto size=item.Size();
    RECT r{};
    if (!GetWindowRect(host,&r) || size.Width<100 || size.Height<100 ||
        size.Width!=r.right-r.left || size.Height!=r.bottom-r.top) return 3;
    // Owned, non-activating output follows the host in the normal Z order.
    // A browser covering part of the game must stay above the same part of the layer.
    HWND layer=CreateWindowExW(WS_EX_TRANSPARENT|WS_EX_NOACTIVATE|WS_EX_TOOLWINDOW|WS_EX_LAYERED,
        L"STATIC",L"BNO Display",WS_POPUP,r.left,r.top,size.Width,size.Height,
        host,nullptr,GetModuleHandleW(nullptr),nullptr);
    if (!layer || !SetLayeredWindowAttributes(layer,0,255,LWA_ALPHA)) return 4;
    // The only captured item is the host, never this independent output window.
    Screen gpu(layer,size.Width,size.Height,flags,test);
    com_ptr<::IInspectable> interop;
    check_hresult(CreateDirect3D11DeviceFromDXGIDevice(gpu.device.as<IDXGIDevice>().get(),interop.put()));
    auto device=interop.as<winrt::Windows::Graphics::DirectX::Direct3D11::IDirect3DDevice>();
    auto pool=Direct3D11CaptureFramePool::CreateFreeThreaded(device,
        winrt::Windows::Graphics::DirectX::DirectXPixelFormat::B8G8R8A8UIntNormalized,3,size);
    auto session=pool.CreateCaptureSession(item);
    session.IsCursorCaptureEnabled(false);
    // Wake on a new sample in uncapped mode. A bounded wait when idle keeps
    // toolbar commands responsive without a CPU busy loop or a fixed FPS cap.
    auto ready=std::make_shared<winrt::handle>(CreateEventW(nullptr,FALSE,FALSE,nullptr));
    if (!ready->get()) winrt::throw_last_error();
    auto notify=pool.FrameArrived(winrt::auto_revoke,[ready](auto const&,auto const&){
        SetEvent(ready->get());
    });
    auto ended=std::make_shared<std::atomic_bool>(false);
    auto closed=item.Closed(winrt::auto_revoke,[ended](auto const&,auto const&){ ended->store(true); });
    session.StartCapture();
    const int preferred=fps<0 ? displayTarget(host) : fps;
    Cadence pace(preferred);
    unsigned stable=0;
    HWND other=nullptr;
    double switchedAt=0.;
    unsigned backgroundFrames=0;
    DisplayHud hud(!(flags&256) && !exercise && flags);
    LatencyGuard guard;
    int announced=-1;
    auto tick=Clock::now(), stats=tick, previous=tick;
    auto signalFrame=tick;
    unsigned received=0;
    double busy=0.;
    RenderBudget budget;
    unsigned captured=0,shown=0,extra=0,duplicates=0,uncertain=0;
    bool visible=false, have=false, suspended=false;
    int result=0;
    Playback replay;
    replay.rate=rate>=2 && rate<=10 ? rate : 2;
    VideoHistory history;
    auto origin=tick, signal=tick;
    int lastMode=-1, lastRate=0;
    bool freshLive=false;
    bool sawPause=false, sawResume=false;
    timeBeginPeriod(1);
    while (validHost(host,pid) && IsWindow(layer)) {
        MSG msg{};
        while (PeekMessageW(&msg,nullptr,0,0,PM_REMOVE)) {
            TranslateMessage(&msg);
            DispatchMessageW(&msg);
        }
        const auto now=Clock::now();
        if (now<tick) { std::this_thread::sleep_until(tick); continue; }
        double seconds=std::chrono::duration<double>(now-origin).count();
        if (ended->load()) { result=5; break; }
        if (testFocus) {
            if (seconds>12.) { result=42; break; }
            if (other) {
                if (!IsWindowVisible(layer) || GetWindow(layer,GW_OWNER)!=host ||
                    (GetWindowLongPtrW(layer,GWL_EXSTYLE)&WS_EX_TOPMOST) ||
                    GetActiveWindow()!=other) { result=43; break; }
                // Animate the test host while another top-level window is active.
                HDC dc=GetDC(host);
                RECT box{0,0,100,100};
                FillRect(dc,&box,reinterpret_cast<HBRUSH>(GetStockObject(int(seconds*10)%2 ? BLACK_BRUSH : WHITE_BRUSH)));
                ReleaseDC(host,dc);
                if (seconds-switchedAt>2.5 && backgroundFrames>=2) {
                    printf("PASS focus: %u changed frames under another window, same layer and session\n",backgroundFrames);
                    break;
                }
            }
        }
        const auto before=replay.mode;
        replay.advance(seconds);
        if (!test || exercise) pollCommands(replay,pace,seconds,hud);
        if (announced!=pace.target) {
            budget={};
            announced=pace.target;
            printf("LIMIT %d\n",announced);
            fflush(stdout);
            tick=stats=now;
            captured=shown=extra=duplicates=uncertain=received=0; busy=0.;
        }
        const auto period=replay.mode==Playback::Live ? pace.period()
                            : std::chrono::nanoseconds(16666667);
        if (!period.count()) tick=now;
        else if (now-tick>=period) {
            if (pace.pending() && gpu.smooth) guard.overload(seconds);
            pace.skipLate();
            tick=now+period;
        } else tick+=period;
        auto active=GetAncestor(GetForegroundWindow(),GA_ROOT);
        const bool toolbar=bar && active==bar && validHost(bar,pid);
        const bool foreground=active==host || toolbar;
        // Focus controls input only. Keep draining the same window capture while
        // another app is active, including on a different monitor.
        if (IsIconic(host) || !IsWindowVisible(host)) {
            replay.command('l',seconds);
            history.clear();
            passMouse(layer,true);
            lastMode=-1;
            budget={};
            if (!flags) break;
            suspended=true;
            pauseOnStart=false;
            if (visible) ShowWindow(layer,SW_HIDE);
            visible=have=false;
            pace.clear();
            signalFrame=previous=stats=now;
            hud.hide();
            captured=shown=extra=duplicates=uncertain=received=0; busy=0.;
            std::this_thread::sleep_for(std::chrono::milliseconds(100));
            continue;
        }
        RECT rect{};
        if (!GetWindowRect(host,&rect) || rect.right-rect.left!=size.Width ||
            rect.bottom-rect.top!=size.Height) { result=3; break; }
        if (!EqualRect(&r,&rect)) {
            r=rect;
            if (!SetWindowPos(layer,nullptr,r.left,r.top,0,0,
                              SWP_NOZORDER|SWP_NOOWNERZORDER|SWP_NOACTIVATE|SWP_NOSIZE)) { result=4; break; }
        }
        if (suspended) {
            // Only a real minimize/hide requires discarding stale surfaces.
            // Keep the same profile and wait for a fresh frame before showing it.
            pool.Recreate(device,winrt::Windows::Graphics::DirectX::DirectXPixelFormat::B8G8R8A8UIntNormalized,3,size);
            guard={};
            signalFrame=previous=stats=now;
            suspended=false;
        }
        if (!have && replay.mode!=Playback::Live) {
            pauseOnStart=true;
            replay.command('l',seconds);
        }
        if (before==Playback::Live && replay.mode!=Playback::Live && have) {
            history.append(gpu,seconds);
            passMouse(layer,false);
            pace.clear();
        }
        freshLive=before!=Playback::Live && replay.mode==Playback::Live;
        if (freshLive) {
            history.clear();
            passMouse(layer,true);
            // Immediately uncover the actual game, never allow clicks on old pixels.
            ShowWindow(layer,SW_HIDE);
            visible=have=false;
            pace.clear();
            signalFrame=previous=now;
        }
        if (lastMode!=replay.mode || lastRate!=replay.rate ||
                (replay.mode!=Playback::Live && now-signal>std::chrono::milliseconds(200))) {
            printf("VIEW %d %d %.1f\n",int(replay.mode),replay.rate,
                   std::min(VideoHistory::horizon,std::max(0.,seconds-replay.cursor)));
            fflush(stdout);
            signal=now; lastMode=replay.mode; lastRate=replay.rate;
        }
        if (exercise) {
            if (seconds>12) { result=16; break; }
            if (replay.mode==Playback::Reading) sawPause=true;
            if (sawPause && replay.mode==Playback::CatchingUp && replay.rate==3) sawResume=true;
            if (sawResume && replay.mode==Playback::Live) break;
        }
        // Always drain the capture queue. A newer source takes priority
        // over synthetic phases of the preceding image.
        {
            Direct3D11CaptureFrame frame{nullptr};
            unsigned arrivals=0;
            for (int i=0;i<3;++i) {
                auto fresh=pool.TryGetNextFrame();
                if (!fresh) break;
                ++arrivals;
                frame=std::move(fresh);
            }
            if (frame) {
                auto dim=frame.ContentSize();
                if (dim.Width!=size.Width || dim.Height!=size.Height) { result=3; break; }
                auto access=frame.Surface().as<::Windows::Graphics::DirectX::Direct3D11::IDirect3DDxgiInterfaceAccess>();
                com_ptr<ID3D11Texture2D> texture;
                check_hresult(access->GetInterface(__uuidof(ID3D11Texture2D),texture.put_void()));
                signalFrame=now;
                received+=arrivals;
                const bool compare=gpu.smooth && have && replay.mode==Playback::Live;
                Surface& input=compare ? gpu.candidate : gpu.source;
                gpu.context->CopyResource(input.data.get(),texture.get());
                frame.Close();
                if (replay.mode!=Playback::Live) {
                    history.append(gpu,seconds);
                } else {
                    int change=compare ? gpu.distinct() : 1;
                    if (!change) {
                        // A duplicate must not replace a pending generated phase.
                        ++duplicates;
                    } else {
                        if (change<0) ++uncertain;
                        if (compare) std::swap(gpu.source,gpu.candidate);
                        gpu.process();
                        ++captured;
                        if (other) ++backgroundFrames;
                        if (gpu.smooth && have && (arrivals>=3 || (pace.pending() && !pace.target)))
                            guard.overload(seconds);
                        const bool flow=gpu.smooth && have && change==1 && guard.allow(seconds);
                        pace.plan(flow,std::chrono::duration<double>(now-previous).count());
                        previous=now;
                        have=true;
                    }
                }
            }
        }
        if (replay.mode!=Playback::Live) {
            hud.hide();
            budget={};
            history.show(gpu,replay,seconds);
            stats=previous=now;
            shown=captured=extra=duplicates=uncertain=received=0; busy=0.;
            continue;
        }
        if (pace.pending()) {
            float phase=pace.next();
            gpu.present(phase);
            ++shown;
            if (phase<1.f) ++extra;
            if (gpu.smooth && !pace.target && phase<1.f &&
                Clock::now()-now>std::chrono::milliseconds(9)) {
                guard.overload(seconds);
                pace.skipLate();
            }
            if (!visible) {
                if (!SetWindowPos(layer,nullptr,r.left,r.top,size.Width,size.Height,
                                  SWP_NOZORDER|SWP_NOOWNERZORDER|SWP_SHOWWINDOW|SWP_NOACTIVATE)) { result=4; break; }
                visible=true;
            }
            if (testFocus && !other) {
                other=CreateWindowExW(0,L"STATIC",L"Second window",WS_POPUP|WS_VISIBLE,
                                      160,0,320,240,nullptr,nullptr,GetModuleHandleW(nullptr),nullptr);
                if (!other) { result=44; break; }
                SetActiveWindow(other);
                switchedAt=seconds;
            }
            if (test && !exercise && !testFocus) {
                hud.visibility(true,r);
                hud.update(flags,60,60.,30.,false);
                if (!hud.visible()) result=40;
                hud.toggle();
                if (hud.visible()) result=41;
                break;
            }
            if (pauseOnStart) {
                pauseOnStart=false;
                replay.command('p',seconds);
                history.append(gpu,seconds);
                passMouse(layer,false);
                pace.clear();
            }
        }
        busy+=std::chrono::duration<double>(Clock::now()-now).count();
        if(!pace.target && !pace.pending()) WaitForSingleObject(ready->get(),12);
        hud.visibility(visible && foreground && !(bar && IsWindowVisible(bar)),r);
        // WGC can emit no frames for a static or completely occluded window.
        // Keep its last image. A closed capture item is handled independently.
        if (!foreground) signalFrame=now;
        if (!have && now-signalFrame>std::chrono::seconds(8)) { result=5; break; }
        double elapsed=std::chrono::duration<double>(now-stats).count();
        if (elapsed>=1.0) {
            bool limited=gpu.smooth && !guard.allow(seconds);
            hud.update(flags,pace.target,shown/elapsed,extra/elapsed,limited);
            printf("LOAD %.1f %.1f\n",received/elapsed,100.*busy/elapsed);
            if (!test && budget.exceeded(busy/elapsed,shown/elapsed)) {
                // Reduce work in this session, never drop the visual profile.
                guard.overload(seconds);
                if (fps<0) pace.select(pace.target>60 ? 'a' : pace.target>45 ? 'e' : 'd');
                stable=0;
                budget={};
            } else if (fps<0 && pace.target<preferred) {
                stable=busy/elapsed<.45 && !limited && shown/elapsed>=20. ? stable+1 : 0;
                if (stable>=10) {
                    pace.select(pace.target<45 ? 'e' : pace.target<60 ? 'a' : preferred==90 ? 'b' : 'c');
                    stable=0;
                }
            }
            printf("%.1f %.1f %.1f %u %u %u %u %d %.1f %.1f\n",captured/elapsed,extra/elapsed,shown/elapsed,
                   gpu.fsr?gpu.crisp.w:gpu.source.w,gpu.fsr?gpu.crisp.h:gpu.source.h,
                   gpu.output.w,gpu.output.h,int(limited),duplicates/elapsed,uncertain/elapsed);
            fflush(stdout);
            stats=now;
            captured=shown=extra=duplicates=uncertain=received=0; busy=0.;
        }
    }
    ShowWindow(layer,SW_HIDE);
    timeEndPeriod(1);
    if (other) DestroyWindow(other);
    closed.revoke();
    notify.revoke();
    session.Close();
    pool.Close();
    DestroyWindow(layer);
    return result;
}

int wmain(int argc, wchar_t** argv) {
    try {
        SetProcessDpiAwarenessContext(DPI_AWARENESS_CONTEXT_PER_MONITOR_AWARE_V2);
        winrt::init_apartment(winrt::apartment_type::multi_threaded);
        if (argc==2 && !wcscmp(argv[1],L"--test")) return offline();
        const bool exercise=argc==2 && !wcscmp(argv[1],L"--playback-test");
        const bool focus=argc==2 && !wcscmp(argv[1],L"--focus-test");
        if (focus || exercise || (argc==2 && !wcscmp(argv[1],L"--window-test"))) {
            HWND host=CreateWindowExW(0,L"STATIC",L"Test",WS_POPUP|WS_VISIBLE,0,0,320,240,
                                      nullptr,nullptr,GetModuleHandleW(nullptr),nullptr);
            int result=project(host,GetCurrentProcessId(),focus ? (69|256|2048) : exercise ? 27 : 68,
                               true,nullptr,2,exercise,exercise,focus ? -1 : 60,focus);
            DestroyWindow(host);
            return result;
        }
        if (argc!=8) return 1;
        return project(reinterpret_cast<HWND>(_wcstoui64(argv[1],nullptr,10)),
                       wcstoul(argv[2],nullptr,10),_wtoi(argv[3]),false,
                       reinterpret_cast<HWND>(_wcstoui64(argv[4],nullptr,10)),
                       _wtoi(argv[5]),_wtoi(argv[6])!=0,false,_wtoi(argv[7]));
    } catch (const winrt::hresult_error& e) {
        fwprintf(stderr,L"HRESULT %08x %ls\n",static_cast<unsigned>(e.code().value),e.message().c_str());
        return 6;
    } catch (const std::exception& e) {
        fprintf(stderr,"%s\n",e.what());
        return 7;
    } catch (...) { return 8; }
}
