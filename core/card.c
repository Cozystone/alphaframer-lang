/* The graphics card as one more hand.  Part of native.c.
   It is only ever lent the big sums of flow and grow (many lessons at once, and many links), through OpenCL, which comes with the card's own driver: nothing has to be installed, and where there is none the hands do it.
   The truth stays in the cells.  The card holds copies of the links, looked over before each use, and sends back what is to be added.  Whole numbers add up to the same there as here; still, the first work it is given is done here as well, and a card that differs by one bit is never asked again.
   Which is quicker, card or hands, is measured as the life goes on.  AF_CARD=0 in the surroundings, or af_cards(0): no card. */
#if !defined(AF_BARE)
static const char*const CARD_="#define Q local int*p,local int*q\n"
"kernel void flow(global const int*W,global const int*X,global int*Y,int n,int c,int B,int g,int tr,Q){ int j=get_global_id(0),b=get_global_id(1),u=get_local_id(0),v=get_local_id(1),j0=j-u,b0=b-v; long t=g?1L<<(g-1):0; for(int k=0;k<c;k+=16){ int a=k+v,e=j0+u; p[u*16+v]=(e<n&&a<c)?(tr?W[a*n+e]:W[e*c+a]):0; e=b0+u; q[u*16+v]=(e<B&&a<c)?X[e*c+a]:0; barrier(CLK_LOCAL_MEM_FENCE); for(int z=0;z<16;z++) t+=(long)p[u*16+z]*q[v*16+z]; barrier(CLK_LOCAL_MEM_FENCE); } if(j<n&&b<B) Y[b*n+j]=(int)(t>>g); }\n"
"kernel void grow(global const int*E,global const int*X,global int*D,int n,int c,int B,int g,Q){ int j=get_global_id(0),z=get_global_id(1),u=get_local_id(0),v=get_local_id(1),j0=j-u,z0=z-v; long h=g?1L<<(g-1):0; uint t=0; for(int k=0;k<B;k+=16){ int b=k+v,e=j0+u; p[u*16+v]=(e<n&&b<B)?E[b*n+e]:0; e=z0+u; q[u*16+v]=(e<c&&b<B)?X[b*c+e]:0; barrier(CLK_LOCAL_MEM_FENCE); for(int w=0;w<16;w++) t+=(uint)(((long)p[u*16+w]*q[v*16+w]+h)>>g); barrier(CLK_LOCAL_MEM_FENCE); } if(j<n&&z<c) D[j*c+z]=(int)t; }\n";
typedef void*cl; typedef intptr_t (*ClF)();
enum { COPIES=12, CHUNK=1<<18 };
static struct { u on,busy,tried,seen; cl ctx,q,prog,flow,grow; cl buf[3]; size_t room[3]; struct { const i*at; u n; cl b; i*copy; } w[COPIES]; u nextw; u full,skip; struct { double rate[2]; u used; } how[2][64]; /* by the size of the work, each twice the one before */ i*back; size_t backroom; } C_;
static struct { ClF Platforms,Devices,Context,Queue,Program,Build,Kernel,Buffer,Arg,Run,Read,Write,Free; } cl_;
#ifdef _WIN32
static double clock_(void){ LARGE_INTEGER a,f; QueryPerformanceCounter(&a); QueryPerformanceFrequency(&f); return (double)a.QuadPart/(double)f.QuadPart; }
static void*lib_(void){ return (void*)LoadLibraryExA("OpenCL.dll",0,LOAD_LIBRARY_SEARCH_SYSTEM32); }
#define SYM(l,n) (ClF)(void*)GetProcAddress((HMODULE)(l),n)
#else
#ifndef AF_PHONE
#include <dlfcn.h>
#include <time.h>
#endif
static double clock_(void){ struct timespec t; clock_gettime(1,&t); return (double)t.tv_sec+(double)t.tv_nsec/1e9; }
static void*lib_(void){ void*l=dlopen("libOpenCL.so.1",2); if(!l) l=dlopen("libOpenCL.so",2); if(!l) l=dlopen("/vendor/lib64/libOpenCL.so",2); return l; }
#define SYM(l,n) (ClF)dlsym(l,n)
#endif
static int card_open(void){ C_.tried=1; const char*e=getenv("AF_CARD"); if(e&&*e=='0') return 0; void*l=lib_(); if(!l) return 0; static const char*const N[]={"clGetPlatformIDs","clGetDeviceIDs","clCreateContext","clCreateCommandQueue","clCreateProgramWithSource","clBuildProgram","clCreateKernel","clCreateBuffer","clSetKernelArg","clEnqueueNDRangeKernel","clEnqueueReadBuffer","clEnqueueWriteBuffer","clReleaseMemObject"};
    ClF*f=(ClF*)&cl_; for(u z=0;z<sizeof cl_/sizeof(ClF);z++) if(!(f[z]=SYM(l,N[z]))) return 0; cl pf[8],dv; u np=0,nd=0; if(cl_.Platforms((u)8,pf,&np)) return 0; if(np>8) np=8; for(u p=0;p<np;p++) if(!(int)cl_.Devices(pf[p],(U)4,(u)1,&dv,&nd)&&nd){ int er=0; C_.ctx=(cl)cl_.Context((void*)0,(u)1,&dv,(void*)0,(void*)0,&er); if(er||!C_.ctx) continue;
        C_.q=(cl)cl_.Queue(C_.ctx,dv,(U)0,&er); if(er) continue; const char*t=CARD_; C_.prog=(cl)cl_.Program(C_.ctx,(u)1,&t,(void*)0,&er); if(er||(int)cl_.Build(C_.prog,(u)1,&dv,"",(void*)0,(void*)0)) continue; C_.flow=(cl)cl_.Kernel(C_.prog,"flow",&er); if(er) continue; C_.grow=(cl)cl_.Kernel(C_.prog,"grow",&er); if(er) continue; return C_.on=1; } return 0; }
static cl card_buf(int z,size_t n){ if(C_.room[z]<n){ if(C_.buf[z]) cl_.Free(C_.buf[z]); int er=0; C_.room[z]=0; C_.buf[z]=(cl)cl_.Buffer(C_.ctx,(U)1,n,(void*)0,&er); if(er){ C_.buf[z]=0; return 0; } C_.room[z]=n; } return C_.buf[z]; }
typedef struct { const i*now; i*copy; u n; uint8_t*diff; } Look;
static void look_over(void*v,u a,u b){ Look*l=v; for(u z=a;z<b;z++){ size_t f=(size_t)z*CHUNK,k=l->n-f<CHUNK?l->n-f:CHUNK; if(l->diff[z]||memcmp(l->now+f,l->copy+f,k*4)){ memcpy(l->copy+f,l->now+f,k*4); l->diff[z]=1; } } }
static void spread(void(*f)(void*,u,u),void*c,u n,U work){ if(af_share) af_share(f,c,n,work); else f(c,0,n); }
/* the links as the card has them: only what has changed is sent */
static cl links(const i*at,u n){ int z; for(z=0;z<COPIES;z++) if(C_.w[z].b&&C_.w[z].at==at&&C_.w[z].n==n) break; uint8_t diff[1024]; u parts=(u)(((U)n+CHUNK-1)/CHUNK); if(parts>1024) return 0; memset(diff,0,parts); if(z==COPIES){ z=(int)C_.nextw; C_.nextw=(C_.nextw+1)%COPIES; if(C_.w[z].b){ cl_.Free(C_.w[z].b); free(C_.w[z].copy); C_.w[z].b=0; } int er=0; i*k=malloc((size_t)n*4); if(!k) return 0; cl b=(cl)cl_.Buffer(C_.ctx,(U)4,(size_t)n*4,(void*)0,&er); if(er){ free(k); return 0; } C_.w[z].at=at; C_.w[z].n=n; C_.w[z].b=b; C_.w[z].copy=k; memset(diff,1,parts); }
    Look l={at,C_.w[z].copy,n,diff}; spread(look_over,&l,parts,(U)n*8); for(u a=0;a<parts;a++) if(diff[a]){ size_t f=(size_t)a*CHUNK,k=n-f<CHUNK?n-f:CHUNK; if((int)cl_.Write(C_.q,C_.w[z].b,(u)1,f*4,k*4,C_.w[z].copy+f,(u)0,(void*)0,(void*)0)){ cl_.Free(C_.w[z].b); free(C_.w[z].copy); C_.w[z].b=0; return 0; } } return C_.w[z].b; }
typedef struct { i*to; const i*d; int neg; } Put; static void put_back(void*v,u a,u b){ Put*p=v; for(U z=(U)a*4096;z<(U)b*4096;z++) p->to[z]=(i)(p->neg?(u)p->to[z]-(u)p->d[z]:(u)p->to[z]+(u)p->d[z]); }
static void add_back(i*to,const i*d,size_t n,int neg){ Put p={to,d,neg}; u whole=(u)(n/4096); spread(put_back,&p,whole,(U)n*6); for(size_t z=(size_t)whole*4096;z<n;z++) to[z]=(i)(neg?(u)to[z]-(u)d[z]:(u)to[z]+(u)d[z]); }
/* what is to be added, in C_.back; 0 if it did not come about */
static int card_sum(int grow,const i*W,const i*y,const i*x,u n,u c,u B,u k){ size_t out=grow?(size_t)n*c:(size_t)B*n; if(C_.backroom<out){ free(C_.back); C_.back=malloc(out*4); C_.backroom=C_.back?out:0; if(!C_.back) return 0; }
    cl a=grow?card_buf(0,(size_t)B*n*4):links(W,n*c),b=card_buf(1,(size_t)B*c*4),o=card_buf(2,out*4); if(!a||!b||!o) return 0; int bad=0; if(grow) bad|=(int)cl_.Write(C_.q,a,(u)1,(size_t)0,(size_t)B*n*4,y,(u)0,(void*)0,(void*)0); bad|=(int)cl_.Write(C_.q,b,(u)1,(size_t)0,(size_t)B*c*4,x,(u)0,(void*)0,(void*)0);
    cl f=grow?C_.grow:C_.flow; i v[5]={(i)n,(i)c,(i)B,(i)(k&31),(k&32)!=0}; u g=0; bad|=(int)cl_.Arg(f,g++,sizeof a,&a); bad|=(int)cl_.Arg(f,g++,sizeof b,&b); bad|=(int)cl_.Arg(f,g++,sizeof o,&o); for(int z=0;z<(grow?4:5);z++) bad|=(int)cl_.Arg(f,g++,(size_t)4,&v[z]); for(int z=0;z<2;z++) bad|=(int)cl_.Arg(f,g++,(size_t)1024,(void*)0);
    size_t G[2]={((size_t)n+15)/16*16,((size_t)(grow?c:B)+15)/16*16},L[2]={16,16}; bad=bad||(int)cl_.Run(C_.q,f,(u)2,(void*)0,G,L,(u)0,(void*)0,(void*)0); bad=bad||(int)cl_.Read(C_.q,o,(u)1,(size_t)0,out*4,C_.back,(u)0,(void*)0,(void*)0); return !bad; }
U af_lent=0; u af_least_card=1u<<28;      /* how often the card has done it; below so many links times lessons it is not asked; 1: always, for the tests */
/* W, y and x are where they stand in the cells.  1: done, by whomever */
static int card(i*m,u y,u W,u x,u n,u c,u B,u k,int neg,int grow){ U size=(U)n*c*B; if(size<af_least_card||B<8||!size||C_.skip||(C_.tried&&!C_.on)||size>1ull<<38||(U)n*c>1ull<<28) return 0; if(__atomic_exchange_n(&C_.busy,1,__ATOMIC_SEQ_CST)) return 0; int did=0; if(!C_.tried&&!card_open()) goto end;
    { i*to=m+(grow?W:y); size_t out=grow?(size_t)n*c:(size_t)B*n; int z2=63-__builtin_clzll(size); u t=C_.how[grow][z2].used++; double*rate=C_.how[grow][z2].rate; int first=!(C_.seen>>grow&1); int mine=!first&&af_least_card>1&&(t%64==63?rate[0]<=rate[1]:t==1?0:t==2?1:rate[1]<rate[0]); double at=clock_();
      if(!mine){ if(!card_sum(grow,m+W,m+y,m+x,n,c,B,k)){ C_.on=0; goto end; } af_lent++; if(first){ i*old=malloc(out*4); if(!old){ C_.on=0; goto end; } memcpy(old,to,out*4); C_.skip=1; if(grow) af_grows(m,W,0,y,x,n*c,B*n,B*c,k,neg,0,0); else af_flows(m,y,W,x,B*n,n*c,B*c,k,neg); C_.skip=0; add_back(old,C_.back,out,neg); if(memcmp(old,to,out*4)) C_.on=0; free(old); C_.seen|=1u<<grow; did=1; goto end; }
          add_back(to,C_.back,out,neg); did=1; }
      else { C_.skip=1; if(grow) af_grows(m,W,0,y,x,n*c,B*n,B*c,k,neg,0,0); else af_flows(m,y,W,x,B*n,n*c,B*c,k,neg); C_.skip=0; did=1; }
      double s=(clock_()-at)/(double)size; if(t) rate[mine]=rate[mine]>0&&s>rate[mine]?rate[mine]*.9+s*.1:s;      /* the very first time carries the links over, and does not count; one slow time is not held against it */ }
end: STORE(C_.busy,0); return did; }
int af_cards(int on){ if(!on){ af_card=0; return 0; } af_card=card; return C_.tried?(int)C_.on:1; }
#else
int af_cards(int on){ (void)on; return 0; }
#endif
