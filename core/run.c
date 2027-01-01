/* The runner: wakes a life and lives it, with nothing beside it: no Python, no library but the C of the machine.
     cc -O2 core/alphaframer.c core/run.c -o afrun        (Windows: clang -O2 core/alphaframer.c core/run.c -o afrun.exe -lws2_32)
     afrun FILE.life [--allow READ,WRITE,LIST,SERVE,REPLY,SCREEN,TOUCH,SOUND,EAR,EYE] [--in FOLDER] [--port N] [--ticks N] [--every SECONDS]
   `af.py make FILE.af` puts a life, its machine code and this runner into one program.
   The life is kept in the same file the Python tool reads and writes: it may go from one to the other, in the middle of anything. */
#ifndef _WIN32
#define _GNU_SOURCE
#endif
#include "alphaframer.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>
#include <signal.h>
#include <sys/stat.h>
#ifdef _WIN32
#define WIN32_LEAN_AND_MEAN
#include <winsock2.h>
#include <windows.h>
#include <io.h>
#include <fcntl.h>
typedef SOCKET Sock; typedef int socklen;
#define shut(s) closesocket(s)
#else
#include <sys/select.h>
#include <sys/socket.h>
#include <netinet/in.h>
#include <arpa/inet.h>
#include <unistd.h>
#include <dirent.h>
#include <fcntl.h>
#include <errno.h>
#include <limits.h>
typedef int Sock; typedef socklen_t socklen;
#define INVALID_SOCKET (-1)
#define shut(s) close(s)
#endif
#ifdef AF_MADE                                        /* written by af.py make */
extern unsigned char af_seed[]; void af_unfold(void); extern const size_t af_seed_size; extern const char af_name[],af_page[],af_allow[]; void af_hard_table(Hard*,uint32_t cap); extern const uint32_t af_hard_born,af_hard_sum;
#else
#include "page.h"
#endif
typedef int32_t i; typedef uint32_t u; typedef uint64_t U; typedef unsigned char B;
enum { TALK=1,READ,WRITE,LIST,CLOCK,CHANCE,FETCH,SERVE,REPLY,SCREEN,TOUCH,POST,MAIL,BODY,SOUND,EAR,EYE,DOORS };
static const char*const DOOR[DOORS]={"","TALK","READ","WRITE","LIST","CLOCK","CHANCE","FETCH","SERVE","REPLY","SCREEN","TOUCH","POST","MAIL","BODY","SOUND","EAR","EYE"};
#define BIG (1<<24)
static void*get(size_t n){ void*p=calloc(n?n:1,1); if(!p){ fputs("not enough room\n",stderr); exit(4); } return p; }
static void*more(void*p,size_t n){ p=realloc(p,n); if(!p){ fputs("not enough room\n",stderr); exit(4); } return p; }
typedef struct { B*p; size_t n,cap; } Buf;
static void put(Buf*b,const void*p,size_t n){ if(b->n+n+1>b->cap){ b->cap=(b->n+n+1)*2; b->p=more(b->p,b->cap); } if(n) memcpy(b->p+b->n,p,n); b->n+=n; b->p[b->n]=0; }
static void puts_(Buf*b,const char*t){ put(b,t,strlen(t)); }
/* ---- letters: one cell each inside, UTF-8 outside */
static void utf(Buf*b,i v){ u c=(u)v; if(c>=0x110000||(c>=0xd800&&c<0xe000)) c=0xfffd; B t[4]; int n=0; if(c<0x80) t[n++]=(B)c; else if(c<0x800){ t[n++]=(B)(0xc0|c>>6); t[n++]=(B)(0x80|(c&63)); } else if(c<0x10000){ t[n++]=(B)(0xe0|c>>12); t[n++]=(B)(0x80|(c>>6&63)); t[n++]=(B)(0x80|(c&63)); } else { t[n++]=(B)(0xf0|c>>18); t[n++]=(B)(0x80|(c>>12&63)); t[n++]=(B)(0x80|(c>>6&63)); t[n++]=(B)(0x80|(c&63)); } put(b,t,(size_t)n); }
static size_t letter(const B*p,const B*e,u*c){ u a=*p; size_t n=a<0x80?1:a>=0xc2&&a<0xe0?2:a>=0xe0&&a<0xf0?3:a>=0xf0&&a<0xf5?4:0; if(!n){ *c=0xfffd; return 1; } if(n==1){ *c=a; return 1; } u v=a&(0x7fu>>n); size_t z=1;
    for(;z<n;z++){ if(p+z>=e) break; B q=p[z]; B lo=0x80,hi=0xbf; if(z==1){ if(a==0xe0) lo=0xa0; if(a==0xed) hi=0x9f; if(a==0xf0) lo=0x90; if(a==0xf4) hi=0x8f; } if(q<lo||q>hi) break; v=v<<6|(q&63); } if(z<n){ *c=0xfffd; return z; } *c=v; return n; }
static i text_in(const B*p,size_t n,long long from,i*a,u na){ const B*e=p+n; long long k=0; u w=0; while(p<e){ u c; p+=letter(p,e,&c); if(k++<from) continue; if(w>=na) return na?-3:0; a[w++]=(i)c; } return (i)w; }
static u many(const i*q,u nq){ if(!nq||q[0]<=0) return 0; return (u)q[0]<nq-1?(u)q[0]:nq-1; }
static Buf text_out(const i*q,u n){ Buf b={0}; put(&b,"",0); for(u z=0;z<n;z++) utf(&b,q[z]); return b; }
/* ---- what the world looks like just now */
static struct { u allow,told; const char*root; int port; } W; static volatile sig_atomic_t dark=0;
static double now(void){ struct timespec t; timespec_get(&t,TIME_UTC); return (double)t.tv_sec+t.tv_nsec/1e9; }
static void rest_ms(int ms){ if(ms<=0) return;
#ifdef _WIN32
    Sleep((DWORD)ms);
#else
    struct timespec t={ms/1000,(ms%1000)*1000000L}; nanosleep(&t,0);
#endif
}
static int chance(void*p,size_t n){
#ifdef _WIN32
    typedef BOOLEAN(APIENTRY*Gen)(PVOID,ULONG); static Gen f; if(!f){ HMODULE h=LoadLibraryA("advapi32.dll"); if(h) f=(Gen)(void*)GetProcAddress(h,"SystemFunction036"); } return f&&f(p,(ULONG)n);
#else
    int f=open("/dev/urandom",O_RDONLY); if(f<0) return 0; size_t k=0; while(k<n){ ssize_t z=read(f,(B*)p+k,n-k); if(z<=0) break; k+=(size_t)z; } close(f); return k==n;
#endif
}
/* ---- files: only inside the one folder; no links, no way up */
#ifdef _WIN32
static wchar_t*wide(const char*t){ int n=MultiByteToWideChar(CP_UTF8,0,t,-1,0,0); wchar_t*w=get(((size_t)n+1)*sizeof*w); MultiByteToWideChar(CP_UTF8,0,t,-1,w,n); return w; }
#endif
static FILE*open_file(const char*p,const char*how){
#ifdef _WIN32
    wchar_t*a=wide(p),*b=wide(how); FILE*f=_wfopen(a,b); free(a); free(b); return f;
#else
    return fopen(p,how);
#endif
}
static int replace_file(const char*a,const char*b){
#ifdef _WIN32
    wchar_t*x=wide(a),*y=wide(b); int ok=MoveFileExW(x,y,MOVEFILE_REPLACE_EXISTING|MOVEFILE_WRITE_THROUGH)!=0; free(x); free(y); return ok;
#else
    return !rename(a,b);
#endif
}
static int there(const char*p,int*link){ *link=0;
#ifdef _WIN32
    wchar_t*a=wide(p); DWORD t=GetFileAttributesW(a); free(a); if(t==INVALID_FILE_ATTRIBUTES) return 0; *link=(t&FILE_ATTRIBUTE_REPARSE_POINT)!=0; return 1;
#else
    struct stat s; if(lstat(p,&s)) return 0; *link=S_ISLNK(s.st_mode); return 1;
#endif
}
static int inside_(const char*t,Buf*out){
    *out=(Buf){0}; puts_(out,W.root); size_t n=strlen(t); if(n>4000||strlen(t)!=n) return 0; if(*t=='/'||*t=='\\') return 0;
    while(*t){ size_t k=strcspn(t,"/"); if(k&&!(k==1&&*t=='.')){ if(k==2&&t[0]=='.'&&t[1]=='.') return 0; for(size_t z=0;z<k;z++) if((B)t[z]<32
#ifdef _WIN32
        ||strchr("\\:*?\"<>|",t[z])
#endif
        ) return 0;
#ifdef _WIN32
        if(t[k-1]=='.'||t[k-1]==' ') return 0;
        { char d[8]={0}; size_t m=strcspn(t,"./"); if(m>k) m=k; if(m==3||m==4){ for(size_t z=0;z<m;z++) d[z]=(char)(t[z]&~32); if(m==3&&(!strcmp(d,"CON")||!strcmp(d,"PRN")||!strcmp(d,"AUX")||!strcmp(d,"NUL"))) return 0; if(m==4&&(!strncmp(d,"COM",3)||!strncmp(d,"LPT",3))&&t[3]>='0'&&t[3]<='9') return 0; } }
#endif
        puts_(out,"/"); put(out,t,k); int l; if(there((char*)out->p,&l)&&l) return 0; }
        t+=k; if(*t) t++; }
    return 1; }
static int inside(const char*t,Buf*out){ if(inside_(t,out)) return 1; free(out->p); *out=(Buf){0}; return 0; }      /* the whole path, or 0 */
static B*whole(const char*p,size_t*n,long long most){ FILE*f=open_file(p,"rb"); if(!f) return 0; Buf b={0}; static B t[65536]; size_t k; while((k=fread(t,1,sizeof t,f))>0){ put(&b,t,k); if(most&&(long long)b.n>most){ free(b.p); fclose(f); return 0; } } int bad=ferror(f); fclose(f); if(bad){ free(b.p); return 0; } if(!b.p) put(&b,"",0); *n=b.n; return b.p; }
static int keep_whole(const char*path,const Buf*parts,int np){ Buf t={0}; puts_(&t,path); puts_(&t,".new"); FILE*f=open_file((char*)t.p,"wb"); if(!f){ free(t.p); return 0; } int ok=1; for(int z=0;z<np;z++) if(parts[z].n&&fwrite(parts[z].p,1,parts[z].n,f)!=parts[z].n) ok=0; if(fflush(f)) ok=0;
#ifdef _WIN32
    if(ok&&_commit(_fileno(f))) ok=0;
#else
    if(ok&&fsync(fileno(f))) ok=0;
#endif
    if(fclose(f)) ok=0; if(ok) ok=replace_file((char*)t.p,path); free(t.p); return ok; }
static int by_name(const void*a,const void*b){ return strcmp(*(char*const*)a,*(char*const*)b); }
static i list(const char*p,i*a,u na){ char**v=0; size_t n=0,cap=0;
#define NAME(t) do{ if(strcmp(t,".")&&strcmp(t,"..")){ if(n==cap){ cap=cap*2+16; v=more(v,cap*sizeof*v); } size_t l_=strlen(t)+1; v[n]=get(l_); memcpy(v[n++],t,l_); } }while(0)
#ifdef _WIN32
    Buf q={0}; puts_(&q,p); puts_(&q,"/*"); wchar_t*w=wide((char*)q.p); free(q.p); WIN32_FIND_DATAW d; HANDLE h=FindFirstFileW(w,&d); free(w); if(h==INVALID_HANDLE_VALUE) return -1; do{ char t[1100]; WideCharToMultiByte(CP_UTF8,0,d.cFileName,-1,t,sizeof t,0,0); NAME(t); }while(FindNextFileW(h,&d)); FindClose(h);
#else
    DIR*h=opendir(p); if(!h) return -1; struct dirent*d; while((d=readdir(h))) NAME(d->d_name); closedir(h);
#endif
    if(n) qsort(v,n,sizeof*v,by_name); Buf b={0}; put(&b,"",0); for(size_t z=0;z<n;z++){ if(z) puts_(&b,"\n"); puts_(&b,v[z]); free(v[z]); } free(v); i r=text_in(b.p,b.n,0,a,na); free(b.p); return r; }
/* ---- the web page on this machine: no second thread; whoever asks is looked after whenever the life asks for something, and between two stretches of living */
typedef struct { Sock s; Buf in; int kind; double since; unsigned long long seen; } Guest;     /* kind: 0 still talking, 1 waits for a picture, 2 its turn has not come, 3 the life is answering it */
#define GUESTS 32
static Guest G[GUESTS]; static Sock ear=INVALID_SOCKET; static Buf drawn,sounds; static unsigned long long drawn_n=0; static i touch[256][3]; static int t0=0,t1=0; static Buf heard[2]; /* sound and picture from the page: whole numbers, four bytes each */
static unsigned long long guest_no=0;
static void send_all(Sock s,const B*p,size_t n){ double end=now()+5; while(n){ int k=(int)send(s,(const char*)p,(int)(n>65536?65536:n),0); if(k>0){ p+=k; n-=(size_t)k; continue; }
#ifdef _WIN32
        if(WSAGetLastError()!=WSAEWOULDBLOCK) return;
#else
        if(errno!=EAGAIN&&errno!=EWOULDBLOCK&&errno!=EINTR) return;
#endif
        if(now()>end) return; rest_ms(1); } }
static void away(Guest*g){ shut(g->s); free(g->in.p); memset(g,0,sizeof*g); g->s=INVALID_SOCKET; }
static void give(Guest*g,int code,const char*kind,const void*p,size_t n){ char h[400]; int k=snprintf(h,sizeof h,"HTTP/1.1 %d %s\r\nContent-Type: %s; charset=utf-8\r\nContent-Length: %zu\r\nX-Content-Type-Options: nosniff\r\nConnection: close\r\n\r\n",code,code==200?"OK":"no",kind,n); send_all(g->s,(B*)h,(size_t)k); send_all(g->s,p,n); away(g); }
static void say_no(Guest*g,int code,const char*t){ give(g,code,"text/plain",t,strlen(t)); }
static const char*head(const Buf*b,const char*name,size_t end,char*v,size_t cap){ size_t l=strlen(name); *v=0; for(size_t z=0;z+l+2<end;z++) if(b->p[z]=='\n'){ size_t q=0; for(;q<l;q++){ B c=b->p[z+1+q]; if(c>='A'&&c<='Z') c|=32; if(c!=(B)name[q]) break; } if(q==l&&b->p[z+1+l]==':'){ size_t s=z+2+l,o=0; while(b->p[s]==' ') s++; while(s<end&&b->p[s]!='\r'&&b->p[s]!='\n'&&o+1<cap) v[o++]=(char)b->p[s++]; v[o]=0; return v; } } return 0; }
static void hear_guest(Guest*g){ /* all it said is here? then what does it want? */
    B*e=(B*)strstr((char*)g->in.p,"\r\n\r\n"); if(!e){ if(g->in.n>32768) say_no(g,413,"too much"); return; } size_t he=(size_t)(e-g->in.p)+2; char v[300]; long long n=0; if(head(&g->in,"content-length",he,v,sizeof v)) n=atoll(v); if(n<0||n>(8<<20)){ say_no(g,413,"too much"); return; } if(g->in.n<he+2+(size_t)n) return;
    char host[300],site[60]; if(!head(&g->in,"host",he,host,sizeof host)) *host=0; char*c=strrchr(host,':'); if(c) *c=0; if((strcmp(host,"localhost")&&strcmp(host,"127.0.0.1"))||(head(&g->in,"sec-fetch-site",he,site,sizeof site)&&strcmp(site,"same-origin")&&strcmp(site,"none"))){ say_no(g,403,"only from this machine"); return; }
    char*l=(char*)g->in.p,*a=strchr(l,' '); if(!a||a-l>8){ say_no(g,400,""); return; } *a=0; char*p=a+1,*q=strpbrk(p," \r\n"); if(!q){ say_no(g,400,""); return; } *q=0; int post=!strcmp(l,"POST"); if(!post&&strcmp(l,"GET")){ say_no(g,405,""); return; } B*body=g->in.p+he+2; body[n]=0;
    if(W.allow&1u<<SCREEN){ if(!strcmp(p,"/")){ give(g,200,"text/html",af_page,strlen(af_page)); return; } if(!strncmp(p,"/drawn?",7)){ g->kind=1; g->seen=strtoull(p+7,0,10); g->since=now(); return; }
        if(post&&!strcmp(p,"/touch")){ char*z=strchr((char*)body,'['); int k[3]; if(z&&sscanf(z+1," %d , %d , %d",k,k+1,k+2)==3){ if(t1-t0<256){ for(int j=0;j<3;j++) touch[t1&255][j]=k[j]; t1++; } } say_no(g,200,""); return; } 
        for(int w=0;w<2;w++) if(post&&!strcmp(p,w?"/eye":"/ear")){ if(W.allow&1u<<(EAR+w)){ if(w||heard[w].n>(4u<<20)) heard[w].n=0; put(&heard[w],body,(size_t)n&~(size_t)3); } say_no(g,200,""); return; } }
    if(!(W.allow&1u<<SERVE)){ say_no(g,404,"nothing here"); return; }
    Buf t={0}; puts_(&t,l); puts_(&t," "); puts_(&t,p); puts_(&t,"\n"); put(&t,body,(size_t)n); free(g->in.p); g->in=t; g->kind=2; g->since=now(); g->seen=++guest_no; }
static int open_web(void){ if(ear!=INVALID_SOCKET) return 1;
#ifdef _WIN32
    WSADATA w; if(WSAStartup(0x202,&w)) return 0;
#else
    signal(SIGPIPE,SIG_IGN);
#endif
    for(int z=0;z<GUESTS;z++) G[z].s=INVALID_SOCKET; ear=socket(AF_INET,SOCK_STREAM,0); if(ear==INVALID_SOCKET) return 0; struct sockaddr_in a={0}; a.sin_family=AF_INET; a.sin_port=htons((unsigned short)W.port); a.sin_addr.s_addr=htonl(INADDR_LOOPBACK);
#ifndef _WIN32
    int one=1; setsockopt(ear,SOL_SOCKET,SO_REUSEADDR,&one,sizeof one);
#endif
    if(bind(ear,(struct sockaddr*)&a,sizeof a)||listen(ear,16)){ shut(ear); ear=INVALID_SOCKET; return 0; } socklen l=sizeof a; getsockname(ear,(struct sockaddr*)&a,&l); W.port=ntohs(a.sin_port); fprintf(stderr,"(open at http://localhost:%d/)\n",W.port); return 1; }
static void show_all(void){ for(int z=0;z<GUESTS;z++) if(G[z].s!=INVALID_SOCKET&&G[z].kind==1&&(G[z].seen!=drawn_n||now()-G[z].since>10)){ Buf b={0}; char t[60]; snprintf(t,sizeof t,"{\"n\":%llu,\"d\":[",drawn_n); puts_(&b,t); if(drawn.n) put(&b,drawn.p,drawn.n); puts_(&b,"],\"s\":["); if(sounds.n) put(&b,sounds.p,sounds.n); sounds.n=0; snprintf(t,sizeof t,"],\"w\":%d}",(W.allow>>EAR&1)+2*(int)(W.allow>>EYE&1)); puts_(&b,t); give(&G[z],200,"application/json",b.p,b.n); free(b.p); } }
static void tend(int ms){ if(ear==INVALID_SOCKET){ rest_ms(ms); return; } fd_set f; FD_ZERO(&f); Sock top=ear; FD_SET(ear,&f); for(int z=0;z<GUESTS;z++) if(G[z].s!=INVALID_SOCKET&&!G[z].kind){ FD_SET(G[z].s,&f); if(G[z].s>top) top=G[z].s; } struct timeval t={ms/1000,(ms%1000)*1000};
    if(select((int)top+1,&f,0,0,&t)>0){
        for(int z=0;z<GUESTS;z++) if(G[z].s!=INVALID_SOCKET&&!G[z].kind&&FD_ISSET(G[z].s,&f)){ static char b[65536]; int k=(int)recv(G[z].s,b,sizeof b,0); if(k<=0) away(&G[z]); else { put(&G[z].in,b,(size_t)k); hear_guest(&G[z]); } }
        if(FD_ISSET(ear,&f)){ Sock s=accept(ear,0,0); if(s!=INVALID_SOCKET){ int z=0; while(z<GUESTS&&G[z].s!=INVALID_SOCKET) z++; 
#ifdef _WIN32
            u_long one=1; ioctlsocket(s,FIONBIO,&one);
#else
            if(s>=FD_SETSIZE) z=GUESTS; fcntl(s,F_SETFL,O_NONBLOCK);
#endif
            if(z==GUESTS) shut(s); else { memset(&G[z],0,sizeof G[z]); G[z].s=s; G[z].since=now(); put(&G[z].in,"",0); } } } }
    for(int z=0;z<GUESTS;z++) if(G[z].s!=INVALID_SOCKET&&G[z].kind!=1&&now()-G[z].since>20){ if(G[z].kind) say_no(&G[z],503,"no answer"); else away(&G[z]); } show_all(); }
/* ---- the doors */
static i door(i d,const i*q,u nq,i*a,u na){ switch(d){
    case TALK: if(nq){ Buf b=text_out(q+1,many(q,nq)); fwrite(b.p,1,b.n,stdout); fflush(stdout); free(b.p); return 0; } { fflush(stdout); Buf b={0}; int c; put(&b,"",0); while((c=getchar())!=EOF&&c!='\n'){ B z=(B)c; put(&b,&z,1); } if(c==EOF&&!b.n){ free(b.p); return -1; } while(b.n&&b.p[b.n-1]=='\r') b.n--; i r=text_in(b.p,b.n,0,a,na); free(b.p); return r; }
    case READ: { Buf t=text_out(q+1,many(q,nq)),p; char*n=strchr((char*)t.p,'\n'); long long from=0; if(n){ *n=0; from=atoll(n+1); } i r=-1; size_t k; if(strlen((char*)t.p)&&inside((char*)t.p,&p)&&from>=0){ B*w=whole((char*)p.p,&k,BIG); if(w){ r=text_in(w,k,from,a,na); free(w); } free(p.p); } free(t.p); return r; }
    case WRITE: { Buf t=text_out(q+1,many(q,nq)),p; char*n=strchr((char*)t.p,'\n'); i r=-1; if(n){ *n=0; if(*t.p&&strcmp((char*)t.p,".")&&inside((char*)t.p,&p)){ Buf w={(B*)n+1,t.n-(size_t)((B*)n+1-t.p),0}; if(keep_whole((char*)p.p,&w,1)){ r=na>0; if(na) a[0]=1; } free(p.p); } } free(t.p); return r; }
    case LIST: { Buf t=text_out(q+1,many(q,nq)),p; i r=-1; if(inside((char*)t.p,&p)){ r=list((char*)p.p,a,na); free(p.p); } free(t.p); return r; }
    case CLOCK: { int ms=nq?q[0]<0?0:q[0]>1000?1000:q[0]:0; double end=now()+ms/1000.; if(ms) for(;;){ double l=end-now(); if(l<=0||dark) break; tend((int)(l*1000)+1); } struct timespec t; timespec_get(&t,TIME_UTC); struct tm*l=localtime(&t.tv_sec); i v[8]={(i)t.tv_sec,(i)(t.tv_nsec/1000000),l->tm_year+1900,l->tm_mon+1,l->tm_mday,l->tm_hour,l->tm_min,l->tm_sec}; u n=na<8?na:8; memcpy(a,v,n*4); return (i)n; }
    case CHANCE: { u n=na<4096?na:4096; return chance(a,n*4)?(i)n:-1; }
    case SERVE: { if(!open_web()) return -1; double end=now()+.2; for(;;){ Guest*g=0; for(int z=0;z<GUESTS;z++) if(G[z].s!=INVALID_SOCKET&&G[z].kind==2&&(!g||G[z].seen<g->seen)) g=&G[z]; if(g){ for(int z=0;z<GUESTS;z++) if(G[z].s!=INVALID_SOCKET&&G[z].kind==3) say_no(&G[z],503,"no answer"); g->kind=3; return text_in(g->in.p,g->in.n,0,a,na); } double l=end-now(); if(l<=0||dark) return -1; tend((int)(l*1000)+1); } }
    case REPLY: { Guest*g=0; for(int z=0;z<GUESTS;z++) if(ear!=INVALID_SOCKET&&G[z].s!=INVALID_SOCKET&&G[z].kind==3) g=&G[z]; if(!g) return -1; Buf t=text_out(q+1,many(q,nq)); char*n=strchr((char*)t.p,'\n'); size_t at=t.n; if(n){ *n=0; at=(size_t)((B*)n+1-t.p); } char*k=(char*)t.p; int fine=!strncmp(k,"go /",4)&&k[4]!='/'&&k[4]!='\\'; for(char*z=k;*z&&fine;z++) if((B)*z<32||(B)*z>126) fine=0;
        if(fine){ Buf h={0}; puts_(&h,"HTTP/1.1 303 go\r\nLocation: "); puts_(&h,k+3); puts_(&h,"\r\nContent-Length: 0\r\nConnection: close\r\n\r\n"); send_all(g->s,h.p,h.n); away(g); free(h.p); } else { static const char*const K[]={"text/html","text/plain","application/json","text/css"}; const char*w="text/plain"; for(int z=0;z<4;z++) if(!strcmp(k,K[z])) w=K[z]; give(g,200,w,t.p+at,t.n-at); } free(t.p); if(na) a[0]=1; return na>0; }
    case SCREEN: case SOUND: { if(!open_web()) return -1; u n=many(q,nq); Buf*b=d==SCREEN?&drawn:&sounds; if(d==SCREEN) b->n=0; else { if(b->n>(8u<<20)) b->n=0; puts_(b,b->n?",[":"["); } char t[16]; for(u z=0;z<n;z++){ int l=snprintf(t,sizeof t,"%s%d",z?",":"",q[1+z]); put(b,t,(size_t)l); } if(d==SOUND) puts_(b,"]"); drawn_n++; tend(0); if(na) a[0]=1; return na>0; }
    case TOUCH: if(!open_web()) return -1; tend(0); if(t0==t1) return -1; { u n=na<3?na:3; for(u z=0;z<n;z++) a[z]=touch[t0&255][z]; t0++; return (i)n; }
    case EAR: case EYE: { if(!open_web()) return -1; tend(0); Buf*b=&heard[d-EAR]; if(!b->n) return -1; u n=(u)(b->n/4),k=n<na?n:na; for(u z=0;z<k;z++){ const B*p=b->p+4*z; a[z]=(i)((u)p[0]|(u)p[1]<<8|(u)p[2]<<16|(u)p[3]<<24); } if(d==EAR){ memmove(b->p,b->p+4*k,b->n-4*k); b->n-=4*k; return (i)k; } b->n=0; return n>na?-3:(i)k; }
    default: fprintf(stderr,"(this runner has no door %s)\n",d>0&&d<DOORS?DOOR[d]:"of that number"); return -1; } }
static i ask(void*w,i d,const i*q,u nq,i*a,u na){ (void)w; if(d<=0||d>=DOORS){ fprintf(stderr,"(there is no door %d)\n",d); return -2; } if(!(W.allow&1u<<d)){ if(!(W.told&1u<<d)){ W.told|=1u<<d; fprintf(stderr,"(the door %s is shut; whoever runs this life can open it with --allow %s)\n",DOOR[d],DOOR[d]); } return -2; } return door(d,q,nq,a,na); }
/* ---- what it says */
static char**hopes; static u nhopes=0,wrong=0; static i side[64]; static u nside=0;
static void say(void*w,i port,i v){ (void)w; if(port==-4){ if(nside<64) side[nside++]=v; return; } if(port==-1){ wrong++; fflush(stdout); fprintf(stderr,"%s",v>=0&&(u)v<nhopes?hopes[v]:"something expected is not so"); for(u z=0;z<nside;z++) fprintf(stderr,"%s%d",z?", ":"   (here: ",side[z]); fputs(nside?")\n":"\n",stderr); nside=0; return; }
    if(port==-2){ printf("%d",v); return; } if(port==-3){ Buf b={0}; utf(&b,v>=0&&v<0x110000&&!(v>=0xd800&&v<0xe000)?v:'?'); fwrite(b.p,1,b.n,stdout); free(b.p); if(v=='\n') fflush(stdout); return; } printf("says to %d: %d\n",port,v); fflush(stdout); }
static i hear(void*w,i port){ (void)w; (void)port; fflush(stdout); char t[200]; if(!fgets(t,sizeof t,stdin)) return 0; return (i)strtol(t,0,10); }
/* ---- a life, kept and woken */
static u crc(u c,const B*p,size_t n){ static u T[8][256]; if(!T[0][1]) for(u z=0;z<256;z++){ u v=z; for(int k=0;k<8;k++) v=v&1?v>>1^0xEDB88320u:v>>1; T[0][z]=v; } if(!T[1][1]) for(int k=1;k<8;k++) for(u z=0;z<256;z++) T[k][z]=T[k-1][z]>>8^T[0][T[k-1][z]&255];
    c=~c; while(n>=8){ c^=(u)p[0]|(u)p[1]<<8|(u)p[2]<<16|(u)p[3]<<24; c=T[7][c&255]^T[6][c>>8&255]^T[5][c>>16&255]^T[4][c>>24]^T[3][p[4]]^T[2][p[5]]^T[1][p[6]]^T[0][p[7]]; p+=8; n-=8; } while(n--) c=c>>8^T[0][(c^*p++)&255]; return ~c; }
static struct { Shelf s; Run r; U n[9]; B*about; } L; static uint64_t*const BIGS[8]={&L.r.tr,&L.r.low,&L.r.said,&L.r.begun,&L.r.floor,&L.r.dead,&L.r.ticks,&L.r.owe}; static u*const SMALLS[12]={&L.r.cells,&L.r.stcap,&L.r.trmask,&L.r.top,&L.r.last,&L.r.base,&L.r.size,&L.r.trial,&L.r.wlo,&L.r.wlen,&L.r.slips,&L.r.going};
enum { HEAD=12+72+64+48 };
static const char*wake(const B*d,size_t n){ if(n<HEAD) return "is torn"; if(memcmp(d,"AFLIFE05",8)) return "is not a life of this version"; u c; memcpy(&c,d+8,4); if(crc(0,d+12,n-12)!=c) return "is torn"; memcpy(L.n,d+12,72); U b[8]; u s[12]; memcpy(b,d+84,64); memcpy(s,d+148,48);
    U named=L.n[0],spare=L.n[1],cap=L.n[2],st=L.n[3],nt=L.n[4],la=L.n[6],lh=L.n[8],sn=L.n[5]&NONE,born=L.n[5]>>32; if(!named||named>=1u<<30||spare>=1u<<30||!cap||cap>=1u<<28||!st||st>=1u<<20||nt<1024||nt>1u<<30||nt&(nt-1)||sn>cap||s[3]>st||la>n||lh>n) return "does not hold together"; U keep=b[0]<nt?b[0]:nt; if(HEAD+la+lh+20*sn+4*(named+spare)+24*(U)s[3]+4*keep!=n) return "does not hold together";
    u t=1; while(t<=cap*2) t*=2; u cells=(u)(named+spare); Piece*p=get(cap*sizeof*p); u*tab=get((size_t)t*4); i*m=get((size_t)cells*4),*tr=get(nt*4); Frame*f=get(st*sizeof*f); if(!af_init(&L.s,p,(u)cap,tab,t,(u)named)||!af_born(&L.r,m,cells,(u)named,f,(u)st,tr,(u)nt)) return "cannot be";
    const B*q=d+HEAD; L.about=get(la+lh); memcpy(L.about,q,la+lh); q+=la+lh; memcpy(p,q,20*sn); q+=20*sn; memcpy(m,q,4*(size_t)cells); q+=4*(size_t)cells; memcpy(f,q,24*(size_t)s[3]); q+=24*(size_t)s[3]; memcpy(tr,q,4*keep); if(af_load(&L.s,(u)sn)!=sn) return "holds a torn piece"; L.s.born=(u)(born<sn?born:sn); for(int z=0;z<8;z++) *BIGS[z]=b[z]; for(int z=3;z<12;z++) *SMALLS[z]=s[z]; if(!af_sound(&L.r,&L.s)) return "would go astray";
    static char*h; h=more(h,lh+1); h[lh]=0; memcpy(h,L.about+la,lh); hopes=0; nhopes=0; for(char*z=h;*z;){ char*e=strchr(z,'\n'); if(!e) break; *e=0; hopes=more(hopes,(nhopes+1)*sizeof*hopes); hopes[nhopes++]=z; z=e+1; } L.r.hear=hear; L.r.say=say; L.r.ask=ask; return 0; }
static int keep(const char*path){ U nt=L.r.tr<L.n[4]?L.r.tr:L.n[4]; L.n[5]=L.s.n|(U)L.s.born<<32; B h[HEAD]; memcpy(h,"AFLIFE05",8); memcpy(h+12,L.n,72); for(int z=0;z<8;z++) memcpy(h+84+8*z,BIGS[z],8); for(int z=0;z<12;z++) memcpy(h+148+4*z,SMALLS[z],4);
    Buf v[6]={{h,HEAD,0},{L.about,L.n[6]+L.n[8],0},{(B*)L.s.p,20*(size_t)L.s.n,0},{(B*)L.r.m,4*(size_t)L.r.cells,0},{(B*)L.r.st,24*(size_t)L.r.top,0},{(B*)L.r.trail,4*(size_t)nt,0}}; u c=crc(0,h+12,HEAD-12); for(int z=1;z<6;z++) c=crc(c,v[z].p,v[z].n); memcpy(h+8,&c,4);
    Buf b={0}; puts_(&b,path); puts_(&b,".before"); int l; if(there(path,&l)) replace_file(path,(char*)b.p); free(b.p); int ok=keep_whole(path,v,6); if(!ok) fprintf(stderr,"could not keep the life in %s\n",path); return ok; }
static void going_dark(int s){ (void)s; dark=1; }
int main(int c,char**v){ char*path=0; double every=10; long long ticks=-1; W.root="."; W.allow=1u<<TALK|1u<<CLOCK|1u<<CHANCE; const char*open_=0;
#ifdef AF_MADE
    path=(char*)af_name; open_=af_allow;
#endif
#ifdef _WIN32
    SetConsoleOutputCP(65001); SetConsoleCP(65001); _setmode(_fileno(stdin),_O_BINARY); _setmode(_fileno(stdout),_O_BINARY);
#endif
    for(int z=1;z<c;z++){ char*o=v[z]; if(!strcmp(o,"--allow")&&z+1<c) open_=v[++z]; else if(!strcmp(o,"--in")&&z+1<c) W.root=v[++z]; else if(!strcmp(o,"--port")&&z+1<c) W.port=atoi(v[++z]); else if(!strcmp(o,"--ticks")&&z+1<c) ticks=atoll(v[++z]); else if(!strcmp(o,"--every")&&z+1<c) every=atof(v[++z]); else if(*o!='-') path=o; else { fprintf(stderr,"I do not know %s\n",o); return 2; } }
    if(!path){ fputs("afrun FILE.life [--allow DOORS] [--in FOLDER] [--port N] [--ticks N] [--every SECONDS]\n",stderr); return 2; }
    for(const char*z=open_;z&&*z;){ size_t k=strcspn(z,","); int d=1; while(d<DOORS&&(strlen(DOOR[d])!=k||strncmp(z,DOOR[d],k))) d++; if(k&&d==DOORS){ fprintf(stderr,"there is no door %.*s\n",(int)k,z); return 2; } if(k) W.allow|=1u<<d; z+=k; if(*z) z++; }
    Buf bf={0}; puts_(&bf,path); puts_(&bf,".before"); const char*bad="is not there",*try_[2]={path,(char*)bf.p}; int first=1; for(int z=0;z<2&&bad;z++){ size_t n; B*d=whole(try_[z],&n,0); if(d){ first=0; bad=wake(d,n); free(d); if(bad) fprintf(stderr,"%s %s\n",try_[z],bad); else if(z) fputs("the one kept before it goes on\n",stderr); } }
#ifdef AF_MADE
    if(first){ af_unfold(); bad=wake(af_seed,af_seed_size); }
#endif
    free(bf.p); (void)first; if(bad){ fprintf(stderr,"%s: this life cannot be woken\n",path); return 1; }
#ifdef AF_MADE
    if(L.s.born==af_hard_born&&crc(0,(B*)L.s.p,20*(size_t)L.s.born)==af_hard_sum){ Hard*h=get(L.s.cap*sizeof*h); af_hard_table(h,L.s.cap); L.r.hard=h; }
#endif
    signal(SIGINT,going_dark); signal(SIGTERM,going_dark); if(!L.r.top&&!L.r.owe&&!af_start(&L.r,&L.s,(u)L.n[7])){ fputs("there is nothing in it to live\n",stderr); return 1; } int going=1; double last=now();
    while(going&&!dark&&ticks&&!L.r.slips){ long long s=1<<20; if(ticks>=0&&ticks<s) s=ticks; going=af_go(&L.r,&L.s,s); if(ticks>=0) ticks-=s; if(ear!=INVALID_SOCKET) tend(0); if(now()-last>every){ keep(path); last=now(); } }
    fflush(stdout); if(L.r.slips) fprintf(stderr,"%u times something was left out: a call to what is no piece, or too many calls within calls, or rows that lie over one another\n",L.r.slips); int ok=keep(path); fprintf(stderr,"%s | %llu ticks\n",going?"still going, kept":"done",(unsigned long long)L.r.ticks); return !ok?4:L.r.slips?3:wrong?1:0; }
