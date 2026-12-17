// SPDX-License-Identifier: GPL-2.0-only
/* Adreno 508 EGL/GLES2 offscreen test. See docs/server.md for prerequisites.
 * For an isolated Bionic runtime with KGSL and the board's allocator. */
typedef unsigned long Size;
typedef unsigned int U;
extern int access(const char*,int),getuid(void);
typedef void *Obj;
extern char *strstr(const char*,const char*);
extern void *dlopen(const char*,int), *dlsym(void*,const char*);
extern void _exit(int) __attribute__((noreturn));
extern int open(const char *,int,...),close(int),*__errno(void);
extern long write(int,const void*,Size);
#define FN(o,t,k,...) t (*k)(__VA_ARGS__)=(void*)dlsym(o,#k); if(!k)return 32
#define EGL(t,k,...) FN(e,t,k,__VA_ARGS__)
#define GL(t,k,...) FN(g,t,k,__VA_ARGS__)
static int gpu(void){
    if(!getuid())return 26;
    if(access("/dev/kgsl-3d0",6))return 27;
    for(int i=0;i<4;i++){
        const char *file[]={"/fw/a508_zap.mdt","/fw/a508_zap.b02","/fw/a530_pm4.fw","/fw/a530_pfp.fw"};
        if(access(file[i],4))return 50+i;
    }
    int fd=open("/dev/kgsl-3d0",2);
    if(fd<0){
        int err=*__errno();
        return err>0&&err<128?80+err:79;
    }
    if(write(1,"K",1)!=1)return 54;
    Obj e=dlopen("libEGL_adreno.so",2|256);
    if(!e)return 30;
    Obj g=dlopen("libGLESv2_adreno.so",2|256);
    if(!g)return 31;
    EGL(int,eglGetError,void);
    EGL(Obj,eglGetDisplay,Obj);
    EGL(U,eglInitialize,Obj,int*,int*);
    EGL(U,eglChooseConfig,Obj,const int*,Obj*,int,int*);
    EGL(Obj,eglCreateContext,Obj,Obj,Obj,const int*);
    EGL(Obj,eglCreatePbufferSurface,Obj,Obj,const int*);
    EGL(U,eglMakeCurrent,Obj,Obj,Obj,Obj);
    EGL(U,eglDestroySurface,Obj,Obj);
    EGL(U,eglDestroyContext,Obj,Obj);
    EGL(U,eglTerminate,Obj);
    GL(const char*,glGetString,U);
    GL(void,glClearColor,float,float,float,float);
    GL(void,glClear,U);
    GL(void,glReadPixels,int,int,int,int,U,U,void*);
    GL(void,glFinish,void);
    GL(U,glGetError,void);
    GL(void,glScissor,int,int,int,int);
    GL(void,glEnable,U);
    GL(void,glDisable,U);
    Obj d=eglGetDisplay(0);
    if(!d)return 33;
    int major=0,minor=0;
    if(!eglInitialize(d,&major,&minor)){
        int err=eglGetError();
        return err>=0x3000&&err<=0x302d ? 210+err-0x3000:34;
    }
    int attrs[]={0x3033,1,0x3040,4,0x3024,8,0x3023,8,0x3022,8,0x3021,8,0x3038};
    int n=0;Obj cfg=0;
    if(!eglChooseConfig(d,attrs,&cfg,1,&n)||!n)return 35;
    int ca[]={0x3098,2,0x3038},pa[]={0x3057,64,0x3056,64,0x3038};
    Obj ctx=eglCreateContext(d,cfg,0,ca);
    if(!ctx)return 36;
    Obj surface=eglCreatePbufferSurface(d,cfg,pa);
    if(!surface)return 37;
    if(!eglMakeCurrent(d,surface,surface,ctx))return 38;
    const char *renderer=glGetString(0x1f01);
    if(!renderer||!strstr(renderer,"Adreno")||!strstr(renderer,"508"))return 39;
    if(write(1,"A",1)!=1)return 40;
    unsigned char px[64*64*4];
    for(int i=0;i<8;i++){
        glDisable(0xc11);
        glClearColor(0,0,1,1);glClear(0x4000);
        glEnable(0xc11);
        glScissor(0,0,4+7*i,64);glClearColor(1,0,0,1);glClear(0x4000);
        glFinish();
        glReadPixels(0,0,64,64,0x1908,0x1401,px);
        if(glGetError())return 41;
        for(int j=0;j<4096;j++){
            unsigned char *q=px+j*4;int left=j%64<4+7*i;
            if(q[0]!=(left?255:0)||q[1]!=0||q[2]!=(left?0:255)||q[3]!=255)return 42;
        }
        if(write(1,"P",1)!=1)return 43;
    }
    GL(U,glCreateShader,U);
    GL(void,glShaderSource,U,int,const char*const*,const int*);
    GL(void,glCompileShader,U);
    GL(void,glGetShaderiv,U,U,int*);
    GL(U,glCreateProgram,void);
    GL(void,glAttachShader,U,U);
    GL(void,glLinkProgram,U);
    GL(void,glGetProgramiv,U,U,int*);
    GL(void,glUseProgram,U);
    GL(int,glGetAttribLocation,U,const char*);
    GL(void,glEnableVertexAttribArray,U);
    GL(void,glVertexAttribPointer,U,int,U,unsigned char,int,const void*);
    GL(void,glDrawArrays,U,int,int);
    GL(void,glDeleteProgram,U);
    GL(void,glDeleteShader,U);
    const char *src[]={"attribute vec2 v; void main(){gl_Position=vec4(v,0.,1.);}",
                       "precision mediump float; void main(){gl_FragColor=vec4(0.,1.,0.,1.);}"};
    U program=glCreateProgram();
    if(!program)return 55;
    int good=0;
    for(int j=0;j<2;j++){
        U s=glCreateShader(j?0x8b30:0x8b31);
        if(!s)return 56;
        glShaderSource(s,1,&src[j],0);glCompileShader(s);
        glGetShaderiv(s,0x8b81,&good);
        if(!good)return 57+j;
        glAttachShader(program,s);glDeleteShader(s);
    }
    glLinkProgram(program);glGetProgramiv(program,0x8b82,&good);
    if(!good)return 59;
    glUseProgram(program);
    int a=glGetAttribLocation(program,"v");
    if(a<0)return 60;
    float verts[]={-1,-1,3,-1,-1,3};
    glEnableVertexAttribArray(a);glVertexAttribPointer(a,2,0x1406,0,0,verts);
    glDisable(0xc11);
    glDrawArrays(4,0,3);
    glFinish();glReadPixels(0,0,64,64,0x1908,0x1401,px);
    if(glGetError())return 61;
    for(int j=0;j<4096;j++){
        unsigned char *q=px+j*4;
        if(q[0]||q[1]!=255||q[2]||q[3]!=255)return 62;
    }
    if(write(1,"S",1)!=1)return 63;
    glUseProgram(0);glDeleteProgram(program);
    if(!eglMakeCurrent(d,0,0,0)||!eglDestroySurface(d,surface)||
       !eglDestroyContext(d,ctx)||!eglTerminate(d))return 44;
    close(fd);
    return 0;
}
void _start(void){_exit(gpu());}
