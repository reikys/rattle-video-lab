/* Test valid decoded AVFrame flags independent of stream field-order probe. */
#include "avdecode_prefetch.c"
#include <assert.h>
int main(void)
{
    d.allow_dual_4k=1;
    d.frame=av_frame_alloc();
    assert(d.frame);
    d.frame->format=AV_PIX_FMT_YUV420P;
    d.frame->width=3840;
    d.frame->height=2160;
    d.frame->chroma_location=AVCHROMA_LOC_CENTER;
    assert(av_frame_get_buffer(d.frame,64)==0);
    assert(check_planes()==0);
    d.frame->flags|=AV_FRAME_FLAG_INTERLACED;
    assert(check_planes()==AVERROR_INVALIDDATA);
    d.frame->flags&=~AV_FRAME_FLAG_INTERLACED;
    assert(check_planes()==0);
    av_frame_free(&d.frame);
    puts("4K decoded frame-only interlace guard: accept → reject → accept");
    return 0;
}
