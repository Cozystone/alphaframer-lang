/* What the runner needs to know of Android's own C library on 64-bit ARM, so that a phone program can be built on any machine with clang, without Android's kit.
   Only what is used; the numbers are those of Linux on AArch64. */
#pragma once
#include <stddef.h>
#include <stdint.h>
typedef long ssize_t; typedef long time_t; typedef unsigned socklen_t; typedef struct FILE_ FILE; typedef struct DIR_ DIR; typedef int sig_atomic_t;
extern FILE *stdin,*stdout,*stderr;
#define EOF (-1)
struct timespec { time_t tv_sec; long tv_nsec; }; struct timeval { time_t tv_sec; long tv_usec; };
struct tm { int tm_sec,tm_min,tm_hour,tm_mday,tm_mon,tm_year,tm_wday,tm_yday,tm_isdst; long tm_gmtoff; const char*tm_zone; };
struct stat { unsigned long st_dev,st_ino; unsigned st_mode,st_nlink; unsigned char rest[104]; }; _Static_assert(sizeof(struct stat)==128,"as the kernel has it");
struct dirent { uint64_t d_ino; int64_t d_off; unsigned short d_reclen; unsigned char d_type; char d_name[256]; };
typedef struct { unsigned long b[16]; } fd_set; struct in_addr { uint32_t s_addr; }; struct sockaddr { uint16_t sa_family; char d[14]; }; struct sockaddr_in { uint16_t sin_family,sin_port; struct in_addr sin_addr; char z[8]; };
#define FD_SETSIZE 1024
#define FD_ZERO(f) memset(f,0,sizeof*(f))
#define FD_SET(s,f) ((f)->b[(s)/64]|=1ul<<((s)%64))
#define FD_ISSET(s,f) ((f)->b[(s)/64]>>((s)%64)&1)
#define S_ISLNK(m) (((m)&0170000)==0120000)
enum { O_RDONLY=0,O_NONBLOCK=04000,F_SETFL=4,EINTR=4,EAGAIN=11,EWOULDBLOCK=11,AF_INET=2,SOCK_STREAM=1,SOL_SOCKET=1,SO_REUSEADDR=2,SIGINT=2,SIGPIPE=13,SIGTERM=15,PROT_READ=1,PROT_WRITE=2,PROT_EXEC=4,MAP_PRIVATE=2,MAP_ANONYMOUS=32,TIME_UTC=1,RTLD_NOW=2 };
#define INADDR_LOOPBACK 0x7f000001u
#define MAP_FAILED ((void*)-1)
#define SIG_IGN ((void(*)(int))1)
static inline uint16_t htons(uint16_t v){ return (uint16_t)(v<<8|v>>8); } static inline uint16_t ntohs(uint16_t v){ return htons(v); } static inline uint32_t htonl(uint32_t v){ return __builtin_bswap32(v); }
void*calloc(size_t,size_t); void*malloc(size_t); void*realloc(void*,size_t); void free(void*); void exit(int) __attribute__((noreturn)); int atoi(const char*); long long atoll(const char*); double strtod(const char*,char**); long strtol(const char*,char**,int); long long strtoll(const char*,char**,int); unsigned long long strtoull(const char*,char**,int); void qsort(void*,size_t,size_t,int(*)(const void*,const void*));
static inline double atof_(const char*t){ return strtod(t,0); }
#define atof atof_
void*memcpy(void*,const void*,size_t); void*memmove(void*,const void*,size_t); void*memset(void*,int,size_t); int memcmp(const void*,const void*,size_t); size_t strlen(const char*); int strcmp(const char*,const char*); int strncmp(const char*,const char*,size_t); char*strchr(const char*,int); char*strrchr(const char*,int); char*strstr(const char*,const char*); char*strpbrk(const char*,const char*); size_t strcspn(const char*,const char*);
int printf(const char*,...); int fprintf(FILE*,const char*,...); int snprintf(char*,size_t,const char*,...); int sscanf(const char*,const char*,...); int fputs(const char*,FILE*); char*fgets(char*,int,FILE*); int fgetc(FILE*); int fflush(FILE*); size_t fread(void*,size_t,size_t,FILE*); size_t fwrite(const void*,size_t,size_t,FILE*); FILE*fopen(const char*,const char*); int fclose(FILE*); int ferror(FILE*); int fileno(FILE*); int rename(const char*,const char*);
static inline int getchar(void){ return fgetc(stdin); }
int clock_gettime(int,struct timespec*); int nanosleep(const struct timespec*,struct timespec*); struct tm*localtime(const time_t*); static inline int timespec_get(struct timespec*t,int b){ return clock_gettime(0,t)?0:b; }
int mkdir(const char*,unsigned); int unlink(const char*); int lstat(const char*,struct stat*); int open(const char*,int,...); ssize_t read(int,void*,size_t); int close(int); int fsync(int); int fcntl(int,int,...); DIR*opendir(const char*); struct dirent*readdir(DIR*); int closedir(DIR*); void(*signal(int,void(*)(int)))(int); int*__errno(void);
#define errno (*__errno())
int select(int,fd_set*,fd_set*,fd_set*,struct timeval*); int socket(int,int,int); int accept(int,struct sockaddr*,socklen_t*); int bind(int,const struct sockaddr*,socklen_t); int listen(int,int); int getsockname(int,struct sockaddr*,socklen_t*); int setsockopt(int,int,int,const void*,socklen_t); ssize_t send(int,const void*,size_t,int); ssize_t recv(int,void*,size_t,int);
void*mmap(void*,size_t,int,int,int,long); int mprotect(void*,size_t,int); int munmap(void*,size_t); char*getenv(const char*); long sysconf(int); int sched_yield(void);
#define _SC_NPROCESSORS_ONLN 97
typedef long pthread_t; typedef struct { unsigned count; int rest[3]; } sem_t; int pthread_create(pthread_t*,const void*,void*(*)(void*),void*); int pthread_detach(pthread_t); int sem_init(sem_t*,int,unsigned); int sem_post(sem_t*); int sem_wait(sem_t*);
 void*dlopen(const char*,int); void*dlsym(void*,const char*);
