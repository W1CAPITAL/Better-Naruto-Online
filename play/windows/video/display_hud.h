#pragma once
#include <cwchar>

// This is a sibling of the output layer, outside the captured host. A
// transparent, non-activating layered window lets clicks reach the game.
class DisplayHud {
    HWND handle=nullptr;
    bool enabled, shown=false;
    static LRESULT CALLBACK paint(HWND w,UINT msg,WPARAM a,LPARAM b) {
        if (msg==WM_NCHITTEST) return HTTRANSPARENT;
        if (msg==WM_PAINT) {
            PAINTSTRUCT ps{};
            HDC dc=BeginPaint(w,&ps);
            RECT box{};
            GetClientRect(w,&box);
            SetDCBrushColor(dc,RGB(11,24,40));
            FillRect(dc,&box,(HBRUSH)GetStockObject(DC_BRUSH));
            SetTextColor(dc,RGB(112,237,225));
            SetBkMode(dc,TRANSPARENT);
            wchar_t label[144]{};
            GetWindowTextW(w,label,144);
            auto font=SelectObject(dc,GetStockObject(DEFAULT_GUI_FONT));
            DrawTextW(dc,label,-1,&box,DT_CENTER|DT_VCENTER|DT_SINGLELINE|DT_NOPREFIX);
            SelectObject(dc,font);
            EndPaint(w,&ps);
            return 0;
        }
        return DefWindowProcW(w,msg,a,b);
    }
public:
    explicit DisplayHud(bool on) : enabled(on) {}
    ~DisplayHud() { if (handle) DestroyWindow(handle); }
    void hide() {
        if (shown) ShowWindow(handle,SW_HIDE);
        shown=false;
    }
    bool visible() const { return shown && IsWindowVisible(handle); }
    void toggle() { enabled=!enabled; if (!enabled) hide(); }
    void visibility(bool visible,const RECT& area) {
        if (!enabled || !visible) { hide(); return; }
        if (shown) return;
        if (!handle) {
            WNDCLASSW klass{};
            klass.lpfnWndProc=paint;
            klass.hInstance=GetModuleHandleW(nullptr);
            klass.lpszClassName=L"BnoVideoStats";
            if (!RegisterClassW(&klass) && GetLastError()!=ERROR_CLASS_ALREADY_EXISTS) { enabled=false; return; }
            handle=CreateWindowExW(WS_EX_TRANSPARENT|WS_EX_NOACTIVATE|WS_EX_TOOLWINDOW|WS_EX_LAYERED,
                klass.lpszClassName,L"BNO   |   Medindo a saída de vídeo...",WS_POPUP,0,0,370,23,
                nullptr,nullptr,klass.hInstance,nullptr);
            if (!handle || !SetLayeredWindowAttributes(handle,0,227,LWA_ALPHA)) { enabled=false; return; }
        }
        shown=!!SetWindowPos(handle,HWND_TOPMOST,(area.left+area.right-370)/2,area.top+8,370,23,
                             SWP_SHOWWINDOW|SWP_NOACTIVATE);
    }
    void update(int flags,int target,double output,double generated,bool limited,bool matched=false) {
        if (!enabled || !handle) return;
        wchar_t title[144]{},cap[20]{};
        if (target) swprintf_s(cap,L"%d",target);
        else wcscpy_s(cap,L"livre");
        const wchar_t* preset=(flags&128)?L"Original / FX":matched?L"Luar":(flags&512)?L"Cinema":(flags&64)?((flags&8)?L"FX UHD":L"Batalha"):
                              (flags&32)?L"Leve":(flags&8)?L"Até 4K":L"BNO";
        swprintf_s(title,L"%ls  |  Meta %ls  |  Saída %.0f FPS  |  %.0f ger./s%ls",preset,cap,output,generated,
                   limited?L"  |  Pausa FG":L"");
        SetWindowTextW(handle,title);
        InvalidateRect(handle,nullptr,FALSE);
    }
};
