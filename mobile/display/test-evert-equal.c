// SPDX-License-Identifier: GPL-2.0-only
#include "evert-equal.h"
#include <assert.h>
#include <sys/mman.h>
#include <unistd.h>
int main(void){
    size_t page=(size_t)sysconf(_SC_PAGESIZE),size=8*1024*1024;
    unsigned char *x=mmap(NULL,size+page,PROT_READ|PROT_WRITE,MAP_PRIVATE|MAP_ANONYMOUS,-1,0);
    unsigned char *y=mmap(NULL,size+page,PROT_READ|PROT_WRITE,MAP_PRIVATE|MAP_ANONYMOUS,-1,0);
    assert(x!=MAP_FAILED && y!=MAP_FAILED);
    assert(!mprotect(x+size,page,PROT_NONE) && !mprotect(y+size,page,PROT_NONE));
    for(size_t i=0;i<size;i++)x[i]=y[i]=i*13+129;
    for(size_t i=0;i<=4097;i++){
        unsigned char *a=x+size-i,*b=y+size-i;
        assert(equal_packed(a,b,i));
        if(!i)continue;
        size_t pos=(i*33793u%4111u)%i;
        b[pos]^=1u<<(i&7);
        assert(!equal_packed(a,b,i));b[pos]=a[pos];
    }
    size_t lengths[]={524287,524288,524289,720*1376*4,720*1440*4,720*1440*4+103};
    for(unsigned i=0;i<sizeof(lengths)/sizeof(*lengths);i++){
        size_t n=lengths[i],split=n/2&~(size_t)1023;
        unsigned char *a=x+size-n,*b=y+size-n;
        size_t pos[]={0,1023,1024,split-1,split,split+1,n-1025,n-1024,n-1};
        assert(equal_packed(a,b,n));
        for(unsigned j=0;j<sizeof(pos)/sizeof(*pos);j++){
            b[pos[j]]^=128;assert(!equal_packed(a,b,n));b[pos[j]]^=128;
            assert(equal_packed(a,b,n));
        }
    }
    assert(equal_job.launched==1);
    assert(!pthread_mutex_lock(&equal_job.mu));
    assert(!equal_job.active && !equal_job.pending && !equal_job.a && !equal_job.b);
    assert(equal_packed(x,y,size));
    assert(!pthread_mutex_unlock(&equal_job.mu));
    return 0;
}
