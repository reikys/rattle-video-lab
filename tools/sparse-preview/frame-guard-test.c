/* Verify the exact bridge's branch checks without constructing encoded input. */
#include "avdecode_prefetch.c"
#include <assert.h>

static void profile(enum AVChromaLocation frame, enum AVChromaLocation stream,
                    enum AVChromaLocation codec, int left, int ok)
{
    d.frame->chroma_location=frame;
    d.format->streams[0]->codecpar->chroma_location=stream;
    d.codec->chroma_sample_location=codec;
    d.preview_left=left;
    assert(check_planes()==(ok?0:AVERROR_INVALIDDATA));
}
int main(void)
{
    const enum AVChromaLocation x=AVCHROMA_LOC_UNSPECIFIED,c=AVCHROMA_LOC_CENTER,l=AVCHROMA_LOC_LEFT,t=AVCHROMA_LOC_TOPLEFT;
    d.allow_dual_4k=1;
    d.frame=av_frame_alloc();d.format=avformat_alloc_context();d.codec=avcodec_alloc_context3(NULL);
    assert(d.frame&&d.format&&d.codec);
    assert(avformat_new_stream(d.format,NULL));
    AVCodecParameters *par=d.format->streams[0]->codecpar;
    d.frame->color_range=par->color_range=d.codec->color_range=AVCOL_RANGE_MPEG;
    d.frame->colorspace=par->color_space=d.codec->colorspace=AVCOL_SPC_BT709;
    d.frame->color_primaries=par->color_primaries=d.codec->color_primaries=AVCOL_PRI_BT709;
    d.frame->color_trc=par->color_trc=d.codec->color_trc=AVCOL_TRC_BT709;
    d.frame->format=AV_PIX_FMT_YUV420P;
    d.frame->width=3840;d.frame->height=2160;
    assert(av_frame_get_buffer(d.frame,64)==0);
    profile(c,c,c,0,1);
    profile(c,x,x,0,1);
    profile(x,c,x,0,1);
    profile(x,x,c,0,1);
    profile(x,x,x,0,0);
    profile(c,l,c,0,0);
    profile(c,c,l,0,0);
    profile(l,l,l,0,0);
    profile(l,l,l,1,1);
    profile(l,l,x,1,1);
    profile(l,l,c,1,0);
    profile(l,x,l,1,0);
    profile(x,l,l,1,0);
    profile(t,t,t,1,0);
    profile(c,c,c,1,0);
    d.frame->flags|=AV_FRAME_FLAG_INTERLACED;
    profile(c,c,c,0,0);
    profile(l,l,l,1,0);
    d.frame->flags&=~AV_FRAME_FLAG_INTERLACED;
    profile(c,c,c,0,1);
    profile(l,l,l,1,1);
    d.frame->color_range=AVCOL_RANGE_JPEG;
    profile(l,l,l,1,0);
    d.frame->color_range=AVCOL_RANGE_MPEG;
    par->color_range=AVCOL_RANGE_UNSPECIFIED;
    profile(l,l,l,1,0);
    par->color_range=AVCOL_RANGE_MPEG;
    d.codec->colorspace=AVCOL_SPC_SMPTE170M;
    profile(l,l,l,1,0);
    d.codec->colorspace=AVCOL_SPC_UNSPECIFIED;
    profile(l,l,l,1,1);
    avcodec_free_context(&d.codec);avformat_free_context(d.format);d.format=NULL;
    av_frame_free(&d.frame);
    puts("23 metadata, range, contradiction, and interlace rows passed");
    return 0;
}
