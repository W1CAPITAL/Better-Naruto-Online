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
#include "arena.h"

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
    Surface source, big, crisp, last, next, motion, output;
    bool fsr, color, smooth, remaster, lite;
    bool flowReady=false;
    bool fx=false, split=false;
    Surface candidate, probe;
    bool winter=false,cinema=false,strong=false,pack=false,pendingGrid=false;
    Surface grid,base,moon;
    ArenaMatch match;
    ArenaImage reference;
    double nextCheck=0;
    com_ptr<ID3D11Texture2D> stagingGrid;
    com_ptr<ID3D11PixelShader> landmarks;
    com_ptr<ID3D11PixelShader> changed;
    com_ptr<ID3D11Query> difference;

    static std::vector<char> shader(const char* name) {
        wchar_t path[32768]{};
        if (!GetModuleFileNameW(nullptr,path,32768)) throw winrt::hresult_error(E_FAIL);
        std::ifstream f(fs::path(path).parent_path() / (std::string(name)+".cso"),std::ios::binary);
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
        cb.ByteWidth=48; cb.BindFlags=D3D11_BIND_CONSTANT_BUFFER;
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
        fx=(flags&64)!=0;
        winter=(flags&2048)!=0;
        cinema=(flags&512)!=0;
        strong=(flags&1024)!=0;
        if (cinema) pixel("landmarks",landmarks);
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

    void prepareArena(const ArenaImage& replacement) {
        auto upload=[&](Surface& surface,const ArenaImage& img) {
            allocate(surface,img.width,img.height);
            context->UpdateSubresource(surface.data.get(),0,nullptr,img.pixels.data(),4*img.width,0);
        };
        upload(base,reference);
        upload(moon,replacement);
        if (fsr && big.w) {
            // Prepare the new art once with the same FSR shaders. The native Arena path skips this.
            auto [tw,th]=filterSize(moon.w,moon.h,true);
            if (tw>moon.w || th>moon.h) {
                Surface scaled,finished;
                allocate(scaled,tw,th);
                allocate(finished,tw,th);
                draw(scaled,moon,enlarge);
                draw(finished,scaled,sharpen);
                moon=std::move(finished);
            }
        }
        allocate(grid,ArenaMatch::cols,ArenaMatch::rows);
        D3D11_TEXTURE2D_DESC desc{};
        grid.data->GetDesc(&desc);
        desc.BindFlags=0; desc.Usage=D3D11_USAGE_STAGING;
        desc.CPUAccessFlags=D3D11_CPU_ACCESS_READ;
        check_hresult(device->CreateTexture2D(&desc,nullptr,stagingGrid.put()));
        pack=true;
    }

    void loadArena(const fs::path& dir) {
        try {
            reference.read(dir/L"Base.jpg",true);
            ArenaImage replacement;
            replacement.read(dir/L"Luar.png",false);
            prepareArena(replacement);
            printf("ARENA READY\n");
        } catch (...) {
            printf("ARENA MISSING\n");
        }
        fflush(stdout);
    }

    // Submit a tiny asynchronous read occasionally. Never wait for the GPU
    // on the live path. Only the fixed reference is retained on the CPU.
    void registerScene(double now,bool testing=false) {
        if (!pack) return;
        if (pendingGrid) {
            D3D11_MAPPED_SUBRESOURCE m{};
            HRESULT hr=context->Map(stagingGrid.get(),0,D3D11_MAP_READ,
                                   testing?0:D3D11_MAP_FLAG_DO_NOT_WAIT,&m);
            if (hr==DXGI_ERROR_WAS_STILL_DRAWING) return;
            check_hresult(hr);
            bool before=match.active();
            match=ArenaMatch::locate(static_cast<const std::uint8_t*>(m.pData),m.RowPitch,
                                     source.w,source.h,reference.pixels.data(),base.w,base.h);
            context->Unmap(stagingGrid.get(),0);
            pendingGrid=false;
            if (before!=match.active()) {
                printf("ARENA %s\n",match.active()?"ON":"READY");
                fflush(stdout);
            }
        }
        if (now>=nextCheck) {
            draw(grid,source,landmarks);
            context->CopyResource(stagingGrid.get(),grid.data.get());
            pendingGrid=true;
            nextCheck=now+.4;
        }
    }

    void draw(Surface& dst,Surface& src,com_ptr<ID3D11PixelShader> const& ps,bool grade=false,
              Surface* older=nullptr,Surface* flow=nullptr,float phase=.5f) {
        bool on=grade && pack && match.active() && dst.w==source.w && dst.h==source.h;
        float treatment=winter && !strong ? 6.f : fx ? ((cinema && !fsr) ? 5.f : 4.f) : (lite?3.f:(remaster?2.f:1.f));
        const float sizes[12]={float(src.w),float(src.h),float(dst.w),float(dst.h),
            grade?treatment:0.f,phase,split?1.f:0.f,strong?1.f:0.f,
            float(match.x),float(match.y),on?float(base.w):0.f,on?float(base.h):0.f};
        context->UpdateSubresource(params.get(),0,nullptr,sizes,0,0);
        const D3D11_VIEWPORT vp={0,0,float(dst.w),float(dst.h),0,1};
        context->RSSetViewports(1,&vp);
        auto rtv=dst.write.get();
        context->OMSetRenderTargets(1,&rtv,nullptr);
        context->PSSetShader(ps.get(),nullptr,0);
        ID3D11ShaderResourceView* inputs[]={src.read.get(),older?older->read.get():nullptr,
                                          flow?flow->read.get():nullptr,
                                          on?base.read.get():nullptr,on?moon.read.get():nullptr,
                                          on?source.read.get():nullptr};
        context->PSSetShaderResources(0,6,inputs);
        context->Draw(3,0);
        ID3D11ShaderResourceView* empty[6]{};
        context->PSSetShaderResources(0,6,empty);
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
        return result==S_OK ? int(n!=0) : -1;
    }

    void process() {
        flowReady=false;
        if (smooth) std::swap(last,next);
        if (big.w) draw(big,source,enlarge);
        if (fsr) draw(crisp,big.w?big:source,sharpen);
        // No intermediate native-size allocation or extra blit without
        // interpolation. In FPS-only mode preserve the source without a shader.
        Surface& dest=smooth ? next : output;
        if (!fsr && !color && !lite && !fx)
            context->CopyResource(dest.data.get(),source.data.get());
        else
            draw(dest,fsr?crisp:source,picture,color || lite || fx,split?&source:nullptr);
    }

    void present(float phase) {
        if (phase<1.f) {
            if (!flowReady) draw(motion,next,vectors,false,&last);
            flowReady=true;
            draw(output,next,midpoint,false,&last,&motion,phase);
        } else if (smooth) {
            context->CopyResource(output.data.get(),next.data.get());
        }
        if (swap) check_hresult(swap->Present(0,0));
    }

    // Single-pixel test probe, never used with a real window.
    int sample(Surface& s,int x,int y) {
        if (swap) throw std::logic_error("offline only");
        D3D11_TEXTURE2D_DESC d{};
        s.data->GetDesc(&d);
        d.Usage=D3D11_USAGE_STAGING; d.BindFlags=0; d.CPUAccessFlags=D3D11_CPU_ACCESS_READ;
        com_ptr<ID3D11Texture2D> staging;
        check_hresult(device->CreateTexture2D(&d,nullptr,staging.put()));
        context->CopyResource(staging.get(),s.data.get());
        D3D11_MAPPED_SUBRESOURCE m{};
        check_hresult(context->Map(staging.get(),0,D3D11_MAP_READ,0,&m));
        int result=static_cast<unsigned char*>(m.pData)[y*m.RowPitch+4*x+2];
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
    printf("PASS replay: 150 frames, pause, 2x/3x, catch-up and live reset\n");
    return history.frames.empty() && clock.mode==Playback::Live;
}

int offline() {
    if (filterSize(1366,768,true)!=std::pair{3840u,2160u} ||
        filterSize(1600,1200,true)!=std::pair{2880u,2160u} ||
        filterSize(1366,768,false)!=std::pair{1366u,768u}) return 30;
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
        if (combat.distinct(true)!=1) return 35;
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
        Screen arena(nullptr,320,200,64|512,true);
        auto& ref=arena.reference;
        ref.width=320;ref.height=200;
        ref.pixels.resize(320*200*4);
        ArenaImage moon=ref;
        for(int i=0;i<320*200;++i) {
            ref.pixels[i*4]=10+(i%320)/3;
            ref.pixels[i*4+1]=32+(i/320);
            ref.pixels[i*4+2]=165;
            ref.pixels[i*4+3]=255;
            moon.pixels[i*4]=210;
            moon.pixels[i*4+1]=90;
            moon.pixels[i*4+2]=20;
            moon.pixels[i*4+3]=255;
        }
        arena.prepareArena(moon);
        auto frame=ref.pixels;
        for(int j=84;j<124;++j)
            for(int i=100;i<200;++i) frame[(j*320+i)*4+2]=254;
        arena.context->UpdateSubresource(arena.source.data.get(),0,nullptr,frame.data(),320*4,0);
        arena.registerScene(0,true);
        arena.registerScene(.01,true);
        if (!arena.match.active()) return 43;
        arena.process();
        int background=arena.sample(arena.output,75,108);
        int foreground=arena.sample(arena.output,138,108);
        printf("WARP arena RGB background %d actor %d\n",background,foreground);
        if (abs(background-20)>3 || foreground<230) return 44;
        arena.split=true;
        arena.process();
        if (arena.sample(arena.output,75,108)<155 || arena.sample(arena.output,250,108)>25) return 45;
        float blank[]={0,0,0,1};
        arena.context->ClearRenderTargetView(arena.source.write.get(),blank);
        arena.registerScene(1,true);
        arena.registerScene(1.1,true);
        if (arena.match.active()) return 46;
        printf("PASS arena background, foreground and scene exit, load fallback\n");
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

int project(HWND host, DWORD pid, int flags, bool test, HWND bar=nullptr, int rate=2, bool pauseOnStart=false, bool exercise=false, int fps=60,const wchar_t* arenaDir=nullptr) {
    if (!validHost(host,pid) || !GraphicsCaptureSession::IsSupported()) return 2;
    auto factory=winrt::get_activation_factory<GraphicsCaptureItem,IGraphicsCaptureItemInterop>();
    GraphicsCaptureItem item{nullptr};
    check_hresult(factory->CreateForWindow(host,winrt::guid_of<GraphicsCaptureItem>(),winrt::put_abi(item)));
    auto size=item.Size();
    RECT r{};
    if (!GetWindowRect(host,&r) || size.Width<100 || size.Height<100 ||
        size.Width!=r.right-r.left || size.Height!=r.bottom-r.top) return 3;
    HWND layer=CreateWindowExW(WS_EX_TRANSPARENT|WS_EX_NOACTIVATE|WS_EX_TOOLWINDOW|WS_EX_LAYERED,
        L"STATIC",L"BNO Display",WS_POPUP,r.left,r.top,size.Width,size.Height,
        nullptr,nullptr,GetModuleHandleW(nullptr),nullptr);
    if (!layer || !SetLayeredWindowAttributes(layer,0,254,LWA_ALPHA)) return 4;
    // The only captured item is the host, never this independent output window.
    Screen gpu(layer,size.Width,size.Height,flags,test);
    if (gpu.cinema && arenaDir) gpu.loadArena(arenaDir);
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
    session.StartCapture();
    Cadence pace(fps);
    DisplayHud hud(!(flags&256) && !exercise && flags);
    LatencyGuard guard;
    int announced=-1;
    auto tick=Clock::now(), stats=tick, previous=tick;
    auto signalFrame=tick;
    unsigned received=0;
    double busy=0.;
    RenderBudget budget;
    unsigned captured=0,shown=0,extra=0,duplicates=0,uncertain=0;
    bool visible=false, have=false;
    int result=0;
    Playback replay;
    replay.rate=rate==3 ? 3 : 2;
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
        if (!test && ((active!=host && !toolbar) || IsIconic(host) || !IsWindowVisible(host))) {
            replay.command('l',seconds);
            history.clear();
            passMouse(layer,true);
            lastMode=-1;
            budget={};
            if (!flags) break;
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
        if (!GetWindowRect(host,&rect) || !EqualRect(&r,&rect)) { result=3; break; }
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
                        gpu.registerScene(seconds);
                        gpu.process();
                        ++captured;
                        if (gpu.smooth && have && (arrivals>=3 || (pace.pending() && !pace.target)))
                            guard.overload(seconds);
                        const bool flow=gpu.smooth && have && guard.allow(seconds);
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
                if (!SetWindowPos(layer,HWND_TOPMOST,r.left,r.top,size.Width,size.Height,
                                  SWP_SHOWWINDOW|SWP_NOACTIVATE)) { result=4; break; }
                visible=true;
            }
            if (test && !exercise) {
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
        hud.visibility(visible && !(bar && IsWindowVisible(bar)),r);
        if (now-signalFrame>std::chrono::seconds(have?2:5)) {
            if (!have) { result=5; break; }
            if (visible) ShowWindow(layer,SW_HIDE);
            visible=have=false;
            signalFrame=previous=now;
            hud.hide();
        }
        double elapsed=std::chrono::duration<double>(now-stats).count();
        if (elapsed>=1.0) {
            bool limited=gpu.smooth && !guard.allow(seconds);
            hud.update(flags,pace.target,shown/elapsed,extra/elapsed,limited,gpu.match.active());
            printf("LOAD %.1f %.1f\n",received/elapsed,100.*busy/elapsed);
            if (!test && budget.exceeded(busy/elapsed,shown/elapsed)) { result=9; break; }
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
        if (argc==3 && !wcscmp(argv[1],L"--arena-test")) {
            Screen demo(nullptr,320,200,64|512,true);
            demo.loadArena(argv[2]);
            if (!demo.pack || demo.base.w!=320 || demo.base.h!=200) return 47;
            demo.context->CopyResource(demo.source.data.get(),demo.base.data.get());
            demo.registerScene(0,true);
            demo.registerScene(.1,true);
            demo.process();
            if(!demo.match.active() || abs(demo.sample(demo.output,159,115)-24)>1) return 48;
            printf("PASS WIC JPEG reference and PNG replacement on the Windows video path\n");
            return 0;
        }
        const bool exercise=argc==2 && !wcscmp(argv[1],L"--playback-test");
        if (exercise || (argc==2 && !wcscmp(argv[1],L"--window-test"))) {
            HWND host=CreateWindowExW(0,L"STATIC",L"Test",WS_POPUP|WS_VISIBLE,0,0,320,240,
                                      nullptr,nullptr,GetModuleHandleW(nullptr),nullptr);
            int result=project(host,GetCurrentProcessId(),exercise ? 27 : 68,true,nullptr,2,exercise,exercise);
            DestroyWindow(host);
            return result;
        }
        if (argc!=8 && argc!=9) return 1;
        return project(reinterpret_cast<HWND>(_wcstoui64(argv[1],nullptr,10)),
                       wcstoul(argv[2],nullptr,10),_wtoi(argv[3]),false,
                       reinterpret_cast<HWND>(_wcstoui64(argv[4],nullptr,10)),
                       _wtoi(argv[5]),_wtoi(argv[6])!=0,false,_wtoi(argv[7]),argc==9?argv[8]:nullptr);
    } catch (const winrt::hresult_error& e) {
        fwprintf(stderr,L"HRESULT %08x %ls\n",static_cast<unsigned>(e.code().value),e.message().c_str());
        return 6;
    } catch (const std::exception& e) {
        fprintf(stderr,"%s\n",e.what());
        return 7;
    } catch (...) { return 8; }
}
