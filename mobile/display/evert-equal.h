// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include <arm_neon.h>
#include <string.h>
#include <stdint.h>
#include <pthread.h>
/* Exact comparison of packed bytes. No padding, fingerprint, address or
 * Wayland damage assumptions. The caller holds the read mapping throughout. */
static int equal_bytes(const unsigned char *a,const unsigned char *b,size_t n){
    while(n>=1024){
        uint8x16_t d0=vdupq_n_u8(0), d1=d0,d2=d0,d3=d0;
        for(unsigned i=0;i<1024;i+=64){
            if(n-i>512){
                __builtin_prefetch(a+i+512,0,0);
                __builtin_prefetch(b+i+512,0,0);
            }
#define EV_ACC(d,off) d=vorrq_u8(d,veorq_u8(vld1q_u8(a+i+off),vld1q_u8(b+i+off)))
            EV_ACC(d0,0); EV_ACC(d1,16); EV_ACC(d2,32); EV_ACC(d3,48);
#undef EV_ACC
        }
        if(vmaxvq_u8(vorrq_u8(vorrq_u8(d0,d1),vorrq_u8(d2,d3))))return 0;
        a+=1024;b+=1024;n-=1024;
    }
    return !n || !memcmp(a,b,n);
}
/* One process-lifetime helper for the renderer, no Wayland calls. The
 * submitting thread waits for completion even if the main half changed.
 * A busy worker or failed start always takes the serial path. */
static struct {
    pthread_mutex_t mu;
    pthread_cond_t start,finish;
    int active,pending,result,launched;
    const unsigned char *a,*b;
    size_t n;
} equal_job={.mu=PTHREAD_MUTEX_INITIALIZER,.start=PTHREAD_COND_INITIALIZER,
             .finish=PTHREAD_COND_INITIALIZER};
static void *equal_reader(void *arg){
    (void)arg;
    pthread_mutex_lock(&equal_job.mu);
    for(;;){
        while(!equal_job.pending)pthread_cond_wait(&equal_job.start,&equal_job.mu);
        const unsigned char *a=equal_job.a,*b=equal_job.b;
        size_t n=equal_job.n;
        pthread_mutex_unlock(&equal_job.mu);
        int res=equal_bytes(a,b,n);
        pthread_mutex_lock(&equal_job.mu);
        equal_job.a=equal_job.b=NULL;
        equal_job.result=res;
        equal_job.pending=0;
        pthread_cond_signal(&equal_job.finish);
    }
    return NULL;
}
static int equal_packed(const void *x,const void *y,size_t n){
    const unsigned char *a=x,*b=y;
    if(n<512*1024 || pthread_mutex_trylock(&equal_job.mu))return equal_bytes(a,b,n);
    if(!equal_job.launched){
        pthread_t th;
        if(pthread_create(&th,NULL,equal_reader,NULL))equal_job.launched=-1;
        else {pthread_detach(th);equal_job.launched=1;}
    }
    if(equal_job.launched<0||equal_job.active){
        pthread_mutex_unlock(&equal_job.mu);
        return equal_bytes(a,b,n);
    }
    size_t split=(n/2)&~(size_t)1023;
    equal_job.active=equal_job.pending=1;
    equal_job.a=a;equal_job.b=b;equal_job.n=split;
    pthread_cond_signal(&equal_job.start);
    pthread_mutex_unlock(&equal_job.mu);
    int res=equal_bytes(a+split,b+split,n-split);
    pthread_mutex_lock(&equal_job.mu);
    while(equal_job.pending)pthread_cond_wait(&equal_job.finish,&equal_job.mu);
    res &= equal_job.result;
    equal_job.active=0;
    pthread_mutex_unlock(&equal_job.mu);
    return res;
}
