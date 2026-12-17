// SPDX-License-Identifier: GPL-2.0-only
/* Deterministic artificial pixels only. No device access. */
#include "evert-scale.h"
#include <assert.h>
#include <stdio.h>
#include <stdlib.h>
#include <time.h>
static void original(uint32_t *out,unsigned pitch,const uint32_t *pixels,unsigned stride,
                     unsigned width,unsigned height,int invert,int swap) {
    for(unsigned y=0;y<2160;y++){
        unsigned row=y*height/2160;
        const uint32_t *src=pixels+(invert?height-1-row:row)*stride;
        uint32_t *dst=out+y*pitch;
        for(unsigned x=0;x<1080;x++){
            uint32_t a=src[x*width/1080];
            if(swap)a=((a&255)<<16)|(a&0xff00)|((a>>16)&255);
            dst[x]=a|0xff000000;
        }
    }
}
static unsigned long long now(void){
    struct timespec t;
    assert(clock_gettime(CLOCK_MONOTONIC,&t)==0);
    return (unsigned long long)t.tv_sec*1000u*1000u*1000u+t.tv_nsec;
}
typedef void (*scaler)(uint32_t *, unsigned, const uint32_t *, unsigned, unsigned, unsigned, int, int);
static scaler volatile methods[]={original,evert_scale};
int main(void){
    unsigned dims[][4]={{540,1080,540,1088},{540,1080,543,1081},{540,1080,545,1080},
                        {240,320,240,1081},{719,1079,725,1088},{1080,2160,1080,1100},
                        {2160,2400,2161,2048}};
    unsigned count=0;
    for(unsigned i=0;i<sizeof(dims)/sizeof(dims[0]);i++){
        unsigned w=dims[i][0],h=dims[i][1],s=dims[i][2],d=dims[i][3];
        size_t n=(d*2160u+18)*sizeof(uint32_t);
        uint32_t *in=malloc(s*h*sizeof(*in)),*a=malloc(n),*b=malloc(n);
        assert(a&&b&&in);
        uint32_t x=97531;
        /* Fixed linear congruential generator for reproducible artificial pixels. */
        for(unsigned k=0;k<s*h;k++)in[k]=(x=x*1664525u+0x3c6ef35fu);
        for(int inv=0;inv<2;inv++)for(int swap=0;swap<2;swap++){
            memset(a,0x91,n);memset(b,0x91,n);
            original(a+9,d,in,s,w,h,inv,swap);
            evert_scale(b+9,d,in,s,w,h,inv,swap);
            assert(!memcmp(a,b,n));count++;
        }
        if(i==0){
            unsigned long long t[2]={0};
            for(unsigned r=0;r<12;r++)for(unsigned j=0;j<2;j++){
                unsigned k=(r+j)%2;
                unsigned long long start=now();
                methods[k](k?b+9:a+9,d,in,s,w,h,r&1,(r>>1)&1);
                t[k]+=now()-start;
            }
            assert(!memcmp(a,b,n));
            printf("synthetic 12 frames us %llu %llu\n",t[0]/1000,t[1]/1000);
        }
        free(a);free(b);free(in);
    }
    printf("%u parity cases passed\n",count);
    return 0;
}
