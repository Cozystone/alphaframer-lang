/* A true window on Windows: the same marks as page.html, drawn with what Windows brings along; the mouse, the keys, the loudspeaker and the microphone.  Part of run.c. */
#include <mmsystem.h>
static HWND win; static HDC pic; static HBITMAP sheet; static int pw=320,ph=240,held=0;
static COLORREF rgb(i v){ return RGB(v>>16&255,v>>8&255,v&255); }
static void touched(i k,i x,i y){ if(t1-t0<256){ i v[3]={k,x,y}; memcpy(touch[t1&255],v,12); t1++; } }
static void paper(int w,int h){ if(pic&&w==pw&&h==ph&&sheet) return; HDC d=GetDC(win); if(!pic){ pic=CreateCompatibleDC(d); SetBkMode(pic,TRANSPARENT); } HBITMAP n=CreateCompatibleBitmap(d,w,h); ReleaseDC(win,d); SelectObject(pic,n); if(sheet) DeleteObject(sheet); sheet=n; pw=w; ph=h; }
static RECT where_to(void){ RECT c,o; GetClientRect(win,&c); int W_=c.right,H_=c.bottom; double z=(double)W_/pw<(double)H_/ph?(double)W_/pw:(double)H_/ph; int w=(int)(pw*z),h=(int)(ph*z); o.left=(W_-w)/2; o.top=(H_-h)/2; o.right=o.left+(w>0?w:1); o.bottom=o.top+(h>0?h:1); return o; }
static LRESULT CALLBACK see(HWND h,UINT m,WPARAM a,LPARAM b){ switch(m){
    case WM_PAINT: { PAINTSTRUCT p; HDC d=BeginPaint(h,&p); RECT c,o=where_to(); GetClientRect(h,&c); HBRUSH k=GetStockObject(BLACK_BRUSH); RECT s[4]={{0,0,c.right,o.top},{0,o.bottom,c.right,c.bottom},{0,o.top,o.left,o.bottom},{o.right,o.top,c.right,o.bottom}}; for(int z=0;z<4;z++) FillRect(d,&s[z],k); SetStretchBltMode(d,COLORONCOLOR); if(pic) StretchBlt(d,o.left,o.top,o.right-o.left,o.bottom-o.top,pic,0,0,pw,ph,SRCCOPY); EndPaint(h,&p); return 0; }
    case WM_ERASEBKGND: return 1; case WM_SIZE: InvalidateRect(h,0,0); return 0; case WM_CLOSE: dark=1; return 0;
    case WM_LBUTTONDOWN: case WM_LBUTTONUP: case WM_MOUSEMOVE: { if(m==WM_MOUSEMOVE&&!held) return 0; RECT o=where_to(); int x=((short)LOWORD(b)-o.left)*pw/(o.right-o.left),y=((short)HIWORD(b)-o.top)*ph/(o.bottom-o.top); if(m==WM_LBUTTONDOWN){ held=1; SetCapture(h); } if(m==WM_LBUTTONUP){ held=0; ReleaseCapture(); } touched(m==WM_LBUTTONDOWN?1:m==WM_LBUTTONUP?2:3,x,y); return 0; }
    case WM_CHAR: if(a>=32&&a!=127) touched(4,(i)a,0); return 0;
    case WM_KEYDOWN: { UINT c=MapVirtualKeyW((UINT)a,MAPVK_VK_TO_CHAR)&0x7fffffff; if(c<32) touched(4,1000+(i)a,0); return 0; } }
    return DefWindowProcW(h,m,a,b); }
static int open_window(void){ if(win) return 1; WNDCLASSW c={0}; c.lpfnWndProc=see; c.hInstance=GetModuleHandleW(0); c.lpszClassName=L"Alphaframer"; c.hCursor=LoadCursorW(0,(LPCWSTR)IDC_ARROW); RegisterClassW(&c); SetProcessDPIAware(); RECT r={0,0,960,720}; AdjustWindowRect(&r,WS_OVERLAPPEDWINDOW,0);
    win=CreateWindowExW(0,L"Alphaframer",L"Alphaframer",WS_OVERLAPPEDWINDOW,CW_USEDEFAULT,CW_USEDEFAULT,r.right-r.left,r.bottom-r.top,0,0,c.hInstance,0); if(!win) return 0; paper(pw,ph); PatBlt(pic,0,0,pw,ph,BLACKNESS); ShowWindow(win,SW_SHOWNOACTIVATE); return 1; }
static void box(int x,int y,int w,int h,i v){ RECT r={x,y,x+w,y+h}; if(w<0){ r.left=x+w; r.right=x; } if(h<0){ r.top=y+h; r.bottom=y; } SetBkColor(pic,rgb(v)); ExtTextOutW(pic,0,0,ETO_OPAQUE,&r,0,0,0); }
static void draw(const i*d,u n){ u q=0;
#define HAS(k) if(n-q<(u)(k)) break
    while(q<n){ i k=d[q++]; if(k==1){ HAS(3); i w=d[q],h=d[q+1]; if(w<1||h<1||w>4096||h>4096) break; paper(w,h); box(0,0,w,h,d[q+2]); q+=3; } else if(k==2){ HAS(5); box(d[q],d[q+1],d[q+2],d[q+3],d[q+4]); q+=5; }
        else if(k==3){ HAS(4); i x=d[q],y=d[q+1],r=d[q+2]<0?0:d[q+2]; HBRUSH b=CreateSolidBrush(rgb(d[q+3])); HGDIOBJ o=SelectObject(pic,b),p=SelectObject(pic,GetStockObject(NULL_PEN)); Ellipse(pic,x-r,y-r,x+r+1,y+r+1); SelectObject(pic,p); SelectObject(pic,o); DeleteObject(b); q+=4; }
        else if(k==4){ HAS(6); LOGBRUSH l={BS_SOLID,rgb(d[q+5]),0}; HPEN p=ExtCreatePen(PS_GEOMETRIC|PS_SOLID|PS_ENDCAP_ROUND,(DWORD)(d[q+4]>0?d[q+4]:1),&l,0,0); HGDIOBJ o=SelectObject(pic,p); MoveToEx(pic,d[q],d[q+1],0); LineTo(pic,d[q+2],d[q+3]); SelectObject(pic,o); DeleteObject(p); q+=6; }
        else if(k==5){ HAS(5); i x=d[q],y=d[q+1],s=d[q+2],v=d[q+3],m=d[q+4]<0?0:d[q+4]; q+=5; HAS(m); Buf t=text_out(d+q,(u)m); q+=(u)m; wchar_t*w=wide((char*)t.p); HFONT f=CreateFontW(-s,0,0,0,400,0,0,0,DEFAULT_CHARSET,0,0,CLEARTYPE_QUALITY,0,L"Segoe UI"); HGDIOBJ o=SelectObject(pic,f); SetTextColor(pic,rgb(v)); SetBkMode(pic,TRANSPARENT); TextOutW(pic,x,y,w,(int)wcslen(w)); SelectObject(pic,o); DeleteObject(f); free(w); free(t.p); }
        else if(k==6){ HAS(5); i x=d[q],y=d[q+1],w=d[q+2],h=d[q+3],s=d[q+4]; q+=5; if(w<1||h<1||(I64)w*h>1000000) break; HAS(w*h); for(i z=0;z<w*h;z++) box(x+z%w*s,y+z/w*s,s,s,d[q+(u)z]); q+=(u)(w*h); } else break; }
#undef HAS
    InvalidateRect(win,0,0); }
/* ---- loudspeaker and microphone */
typedef struct Wave { WAVEHDR h; struct Wave*next; short s[1]; } Wave; static HWAVEOUT horn; static Wave*playing; static u horn_rate; static HWAVEIN mic; static Wave*pools[8];
static void horn_rest(void){ for(Wave**z=&playing;*z;){ Wave*w=*z; if(w->h.dwFlags&WHDR_DONE){ waveOutUnprepareHeader(horn,&w->h,sizeof w->h); *z=w->next; free(w); } else z=&w->next; } }
static int play(const i*q,u n){ if(n<2) return 1; u rate=(u)(q[0]<8000?8000:q[0]>96000?96000:q[0]); horn_rest(); if(horn&&rate!=horn_rate){ while(playing){ horn_rest(); rest_ms(5); } waveOutClose(horn); horn=0; } if(!horn){ WAVEFORMATEX f={WAVE_FORMAT_PCM,1,rate,rate*2,2,16,0}; if(waveOutOpen(&horn,WAVE_MAPPER,&f,0,0,CALLBACK_NULL)){ horn=0; return 0; } horn_rate=rate; }
    Wave*w=get(sizeof*w+n*2); for(u z=1;z<n;z++) w->s[z-1]=(short)(q[z]<-32768?-32768:q[z]>32767?32767:q[z]); w->h.lpData=(char*)w->s; w->h.dwBufferLength=(n-1)*2; waveOutPrepareHeader(horn,&w->h,sizeof w->h); if(waveOutWrite(horn,&w->h,sizeof w->h)){ waveOutUnprepareHeader(horn,&w->h,sizeof w->h); free(w); return 0; } w->next=playing; playing=w; return 1; }
static void mic_rest(void){ static int at=0; while(mic&&pools[at]->h.dwFlags&WHDR_DONE){ Wave*w=pools[at]; for(u z=0;z<w->h.dwBytesRecorded/2;z++){ i v=w->s[z]; put(&heard[0],&v,4); } if(heard[0].n>(4u<<20)) heard[0].n=0; w->h.dwBytesRecorded=0; waveInAddBuffer(mic,&w->h,sizeof w->h); at=(at+1)&7; } }
static int open_mic(void){ if(mic) return 1; WAVEFORMATEX f={WAVE_FORMAT_PCM,1,16000,32000,2,16,0}; if(waveInOpen(&mic,WAVE_MAPPER,&f,0,0,CALLBACK_NULL)){ mic=0; return 0; } for(int z=0;z<8;z++){ Wave*w=pools[z]=get(sizeof*w+3200); w->h.lpData=(char*)w->s; w->h.dwBufferLength=3200; waveInPrepareHeader(mic,&w->h,sizeof w->h); waveInAddBuffer(mic,&w->h,sizeof w->h); } waveInStart(mic); fputs("(the microphone is open)\n",stderr); return 1; }
static void window_tend(void){ MSG m; while(PeekMessageW(&m,0,0,0,PM_REMOVE)){ TranslateMessage(&m); DispatchMessageW(&m); } horn_rest(); mic_rest(); }
