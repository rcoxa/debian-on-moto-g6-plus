// SPDX-License-Identifier: GPL-2.0-only
/* Caller validates pitched input, mapped output size and distinct buffers. */
#ifndef EVERT_SCALE_H
#define EVERT_SCALE_H
#include <stdint.h>
#include <string.h>

static inline uint32_t opaque_pixel(uint32_t a, int swap) {
    if (swap) a=((a&255u)<<16)|(a&0xff00u)|((a>>16)&255u);
    return a|0xff000000u;
}

static void evert_scale(uint32_t *restrict out, unsigned out_words,
                        const uint32_t *restrict in, unsigned in_words,
                        unsigned width, unsigned height, int invert, int swap) {
    if (width==540 && height==1080) {
        for (unsigned y=0; y<1080; ++y) {
            const uint32_t *s=in+(invert ? 1079-y : y)*in_words;
            uint32_t *d=out+2*y*out_words;
            /* Never read the framebuffer. Allow unaligned pairs and row padding. */
            for (unsigned x=0; x<540; ++x) {
                uint32_t a=opaque_pixel(s[x],swap);
                uint64_t pair=((uint64_t)a<<32)|a;
                memcpy(d+2*x,&pair,sizeof pair);
                memcpy(d+out_words+2*x,&pair,sizeof pair);
            }
        }
        return;
    }
    for (unsigned y=0; y<2160; ++y) {
        unsigned row=y*height/2160;
        const uint32_t *s=in+(invert ? height-1-row : row)*in_words;
        uint32_t *d=out+y*out_words;
        for (unsigned x=0; x<1080; ++x) d[x]=opaque_pixel(s[x*width/1080],swap);
    }
}
#endif
