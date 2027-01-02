"""A program for a phone (Android, 64-bit ARM) from any machine that has clang and lld.  Android's kit is not needed: the phone brings its C library along; here only its names have to be known, so a hollow one with the same names is made to link against."""
import os,re,subprocess,tempfile
HERE=os.path.dirname(os.path.abspath(__file__)); TARGET=['--target=aarch64-linux-android24','-ffreestanding','-fPIC','-fno-stack-protector','-DAF_PHONE=1']
START='''__asm__(".text\\n.globl _start\\n_start:\\n mov x29,#0\\n mov x30,#0\\n mov x0,sp\\n b af_start_c\\n"); int main(int,char**,char**); void __libc_init(void*,void(*)(void),int(*)(int,char**,char**),void*); typedef void(*F)(void); static F none[2]={(F)-1,0}; static struct { F*a,*b,*c; } all={none,none,none}; void af_start_c(void*raw){ __libc_init(raw,0,main,&all); }'''
def build(sources,out,more=()):
    d=tempfile.mkdtemp(); h=open(HERE+'/core/phone.h',encoding='utf8').read(); h=re.sub(r'/\*.*?\*/','',h,flags=re.S); h=re.sub(r'(?m)^#[^\n]*$|static inline[^{]*\{[^}]*\}|typedef[^;]*;|struct \w+ \{[^}]*\};','',h); names=set(re.findall(r'\b(\w+)\)?\((?!\*)',h))-{'__attribute__','_Static_assert','sizeof','int','void','signal'}|{'signal','__libc_init','abort'}
    def run(a):
        r=subprocess.run(['clang',*TARGET,*a],capture_output=True,text=True)
        if r.returncode: raise RuntimeError('the C compiler refused:\n'+r.stderr[:2000])
    dl={'dlopen','dlsym'}
    for lib,ns in(('libc',names-dl),('libdl',dl)):
        open(f'{d}/{lib}.c','w').write(''.join(f'void {n}(void){{}}\n' for n in sorted(ns))+('void*stdin,*stdout,*stderr;' if lib=='libc' else '')); run(['-w','-fno-builtin','-nostdlib','-shared','-fuse-ld=lld',f'-Wl,-soname,{lib}.so',f'{d}/{lib}.c','-o',f'{d}/{lib}.so'])
    open(d+'/start.c','w').write(START); run(['-O3','-w','-mno-outline-atomics','-nostdlib','-pie','-fuse-ld=lld','-Wl,--dynamic-linker=/system/bin/linker64','-Wl,-z,max-page-size=16384','-Wl,-z,noexecstack','-Wl,--build-id=none','-s',*more,d+'/start.c',*sources,'-L'+d,'-lc','-ldl','-o',out])
