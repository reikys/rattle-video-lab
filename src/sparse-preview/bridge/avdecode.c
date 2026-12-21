/* Private hosted experiment: pinned FFmpeg decode only, no pixel processing. */
#define _POSIX_C_SOURCE 200809L
#include "avdecode.h"
#include <errno.h>
#include <inttypes.h>
#include <limits.h>
#include <signal.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/uio.h>
#include <time.h>
#include <unistd.h>
#include <libavcodec/avcodec.h>
#include <libavformat/avformat.h>
#include <libavutil/dict.h>
#include <libavutil/error.h>
#include <libavutil/frame.h>

struct rvl_decoder {
    AVFormatContext *format;
    AVCodecContext *codec;
    AVPacket *packet;
    AVFrame *frame;
    int stream;
    int error;
    unsigned count;       /* Whole worker lifetime, for diagnostics. */
    unsigned lab_packets;
    uint64_t lab_bytes;
    unsigned anchor_count; /* Work charged to the current verified anchor. */
    unsigned cap;
    int trace;
    int allow_dual_4k, preview_left;
    int trace_phases;
    uint64_t phase_start, open_ns, next_ns, demux_ns, output_syscall_ns, output_syscalls;
    uint64_t input_packets, next_calls;

    int open;
    int end;
    int draining;
    int current;
    int saved_pipe_handler;
    struct sigaction old_pipe;
    size_t extent[3];
};
static struct rvl_decoder d;

static uint64_t tick(void)
{
    if (!d.trace_phases) return 0;
    const int save = errno;
    struct timespec ts;
    const int code = clock_gettime(CLOCK_MONOTONIC, &ts);
    errno = save;
    return code == 0 ? UINT64_C(1000000000)*(uint64_t)ts.tv_sec + (uint64_t)ts.tv_nsec : 0;
}

static uint64_t elapsed(uint64_t origin)
{
    const uint64_t end = tick();
    return origin && end >= origin ? end - origin : 0;
}


static int fail(int code)
{
    if (!d.error)
        d.error = code;
    return d.error;
}

static int env_uint(const char *name, unsigned fallback, unsigned maximum, unsigned *out)
{
    const char *str = getenv(name);
    unsigned n = 0;
    if (!str) {
        *out = fallback;
        return 0;
    }
    if (!*str)
        return AVERROR(EINVAL);
    for (const unsigned char *p = (const unsigned char *)str; *p; ++p) {
        if (*p < '0' || *p > '9')
            return AVERROR(EINVAL);
        const unsigned digit = (unsigned)(*p - '0');
        if (n > maximum / 10 || (n == maximum / 10 && digit > maximum % 10))
            return AVERROR(EINVAL);
        n = 10 * n + digit;
    }
    *out = n;
    return 0;
}

int rvl_close(void)
{
    int ret = d.error;
    av_frame_free(&d.frame);
    av_packet_free(&d.packet);
    avcodec_free_context(&d.codec);
    avformat_close_input(&d.format);
    if (d.saved_pipe_handler && sigaction(SIGPIPE, &d.old_pipe, NULL) < 0 && !ret)
        ret = AVERROR(errno);
    if (d.trace_phases) {
        fprintf(stderr, "RVL_PHASES scope=host_thread_wall total_ns=%" PRIu64
                " open_ns=%" PRIu64 " next_including_demux_ns=%" PRIu64
                " demux_subset_ns=%" PRIu64 " output_syscall_ns=%" PRIu64
                " output_syscalls=%" PRIu64 " next_calls=%" PRIu64 " packets=%" PRIu64
                " frames=%u exit=%d\n", elapsed(d.phase_start), d.open_ns, d.next_ns,
                d.demux_ns, d.output_syscall_ns, d.output_syscalls, d.next_calls, d.input_packets, d.count, ret);
    }
    memset(&d, 0, sizeof(d));
    return ret;
}

int rvl_actual_thread_mode(void)
{
    return d.open && d.codec ? d.codec->active_thread_type : AVERROR(EINVAL);
}

int rvl_open(void)
{
    const char *path = getenv("RVL_INPUT");
    const char *dual = getenv("RVL_ALLOW_DUAL_4K");
    const char *mode = getenv("RVL_DECODE_THREAD_MODE");
    const char *chroma = getenv("RVL_PREVIEW_CHROMA");
    int thread_type = 0;
    unsigned threads, trace, phases;
    const AVCodec *decoder = NULL;
    AVDictionary *options = NULL, *probe = NULL;
    const AVInputFormat *input_format = NULL;
    int ret;

    if (d.open)
        return AVERROR(EBUSY);
    if (path && path[0] != '/')
        return AVERROR(EINVAL);
    if (!path)
        path = "/media/input.mp4";
    /* Explicit private comparison only; an unset option keeps libav's default. */
    if (mode) {
        if (!strcmp(mode, "frame")) thread_type = FF_THREAD_FRAME;
        else if (!strcmp(mode, "slice")) thread_type = FF_THREAD_SLICE;
        else if (!strcmp(mode, "hybrid")) thread_type = FF_THREAD_FRAME | FF_THREAD_SLICE;
        else return AVERROR(EINVAL);
    }
    if ((ret = env_uint("RVL_MAX_FRAMES", 600, 600, &d.cap)) < 0 ||
        (ret = env_uint("RVL_DECODE_THREADS", 1, 16, &threads)) < 0 ||
        (ret = env_uint("RVL_TRACE_PTS", 0, 1, &trace)) < 0 ||
        (ret = env_uint("RVL_TRACE_PHASES", 0, 1, &phases)) < 0)
        goto error;
    if (!d.cap || !threads) {
        ret = AVERROR(EINVAL);
        goto error;
    }
    d.trace = (int)trace;
    d.trace_phases = (int)phases;
    d.phase_start = tick();
    if (dual && strcmp(dual, "0") && strcmp(dual, "1")) {
        ret = AVERROR(EINVAL);
        goto error;
    }
    d.allow_dual_4k = dual && !strcmp(dual, "1");
    if (chroma && strcmp(chroma,"center") && strcmp(chroma,"left")) {
        ret = AVERROR(EINVAL);
        goto error;
    }
    d.preview_left = chroma && !strcmp(chroma,"left");
    if (d.preview_left && !d.allow_dual_4k) {
        ret = AVERROR(EINVAL);
        goto error;
    }
#ifdef RVL_HOSTED_MOV_ONLY
    /* For candidate CLI validation, only accept local MOV/MP4 demuxing,
     * never HLS, playlists, or external MP4 file data references. */
    input_format = av_find_input_format("mov");
    if (!input_format) return AVERROR_DEMUXER_NOT_FOUND;
    if ((ret = av_dict_set(&options, "enable_drefs", "0", 0)) < 0) goto error;
#endif
    d.format=avformat_alloc_context();
    if(!d.format){ret=AVERROR(ENOMEM);goto error;}
    d.format->probesize=4*INT64_C(1024)*1024;
    d.format->max_analyze_duration=3*(int64_t)AV_TIME_BASE;
    d.format->max_probe_packets=128;
    d.format->max_streams=1;
    if ((ret = av_dict_set(&options, "protocol_whitelist", "file", 0)) < 0 ||
        (ret = avformat_open_input(&d.format, path, input_format, &options)) < 0)
        goto error;
    av_dict_free(&options);
    if(!d.format->pb || d.format->nb_streams!=1 ||
       !(d.format->pb->seekable&AVIO_SEEKABLE_NORMAL)) {
        ret=AVERROR_INVALIDDATA;goto error;
    }
    const AVCodecParameters *declared=d.format->streams[0]->codecpar;
    if(!declared || declared->codec_id!=AV_CODEC_ID_H264 || declared->codec_type!=AVMEDIA_TYPE_VIDEO ||
       declared->width!=3840 || declared->height!=2160 || declared->extradata_size<7 ||
       declared->extradata_size>65536 || !declared->extradata || declared->extradata[0]!=1) {
        ret=AVERROR_INVALIDDATA;goto error;
    }
    if ((ret=av_dict_set_int(&probe,"max_pixels",INT64_C(4096)*2304,0))<0 ||
        (ret=avformat_find_stream_info(d.format,&probe))<0)
        goto error;
    av_dict_free(&probe);
    d.stream = av_find_best_stream(d.format, AVMEDIA_TYPE_VIDEO, -1, -1, &decoder, 0);
    if (d.stream < 0) {
        ret = d.stream;
        goto error;
    }
    if (!decoder) {
        ret = AVERROR_DECODER_NOT_FOUND;
        goto error;
    }
    d.codec = avcodec_alloc_context3(decoder);
    d.packet = av_packet_alloc();
    d.frame = av_frame_alloc();
    if (!d.codec || !d.packet || !d.frame) {
        ret = AVERROR(ENOMEM);
        goto error;
    }
    AVStream *stream = d.format->streams[d.stream];
#ifdef RVL_HOSTED_MOV_ONLY
    if (stream->codecpar->codec_id != AV_CODEC_ID_H264 ||
        (stream->codecpar->field_order != AV_FIELD_PROGRESSIVE &&
         stream->codecpar->field_order != AV_FIELD_UNKNOWN)) {
        ret = AVERROR_INVALIDDATA;
        goto error;
    }
#endif
    if ((ret = avcodec_parameters_to_context(d.codec, stream->codecpar)) < 0)
        goto error;
    d.codec->pkt_timebase = stream->time_base;
    d.codec->thread_count = (int)threads;
    if (mode) d.codec->thread_type = thread_type;
    d.codec->max_pixels = INT64_C(4096) * 2304;
    if ((ret = avcodec_open2(d.codec, decoder, NULL)) < 0)
        goto error;

    /* Private single-caller process: make a broken stdout pipe an AVERROR. */
    struct sigaction ignored = {0};
    ignored.sa_handler = SIG_IGN;
    if (sigemptyset(&ignored.sa_mask) < 0 || sigaction(SIGPIPE, &ignored, &d.old_pipe) < 0) {
        ret = AVERROR(errno);
        goto error;
    }
    d.saved_pipe_handler = 1;
    d.open = 1;
    if (d.trace_phases) d.open_ns = elapsed(d.phase_start);
    return 0;

error:
    av_dict_free(&options);
    av_dict_free(&probe);
    (void)rvl_close();
    return ret;
}

static int left_color_is_supported(const AVFrame *f, const AVCodecParameters *p,
                                   const AVCodecContext *codec)
{
    /* The exact supported LEFT profile is bounded to the evidence.
     * Require both explicit frame and container metadata and reject any
     * contradictory codec declaration; unknown codec-only fields are allowed. */
    return f->color_range==AVCOL_RANGE_MPEG && p->color_range==AVCOL_RANGE_MPEG &&
           (codec->color_range==AVCOL_RANGE_MPEG || codec->color_range==AVCOL_RANGE_UNSPECIFIED) &&
           f->colorspace==AVCOL_SPC_BT709 && p->color_space==AVCOL_SPC_BT709 &&
           (codec->colorspace==AVCOL_SPC_BT709 || codec->colorspace==AVCOL_SPC_UNSPECIFIED) &&
           f->color_primaries==AVCOL_PRI_BT709 && p->color_primaries==AVCOL_PRI_BT709 &&
           (codec->color_primaries==AVCOL_PRI_BT709 || codec->color_primaries==AVCOL_PRI_UNSPECIFIED) &&
           f->color_trc==AVCOL_TRC_BT709 && p->color_trc==AVCOL_TRC_BT709 &&
           (codec->color_trc==AVCOL_TRC_BT709 || codec->color_trc==AVCOL_TRC_UNSPECIFIED);
}

static int check_planes(void)
{
    AVFrame *f = d.frame;
    if (f->format != AV_PIX_FMT_YUV420P ||
        f->width <= 0 || f->height <= 0 || (f->width & 1) || (f->height & 1) ||
        ((f->width > 1920 || f->height > 1080) &&
         !(d.allow_dual_4k && f->width == 3840 && f->height == 2160)) ||
        (f->flags & AV_FRAME_FLAG_CORRUPT) ||
        (d.allow_dual_4k && (f->flags & AV_FRAME_FLAG_INTERLACED)))
        return AVERROR_INVALIDDATA;
    if (f->width == 3840 && f->height == 2160) {
        const enum AVChromaLocation codec = d.codec->chroma_sample_location;
        const AVCodecParameters *params = d.format->streams[d.stream]->codecpar;
        const enum AVChromaLocation stream = params->chroma_location;
        if (d.preview_left) {
            if (f->chroma_location != AVCHROMA_LOC_LEFT || stream != AVCHROMA_LOC_LEFT ||
                (codec != AVCHROMA_LOC_LEFT && codec != AVCHROMA_LOC_UNSPECIFIED) ||
                !left_color_is_supported(f,params,d.codec))
                return AVERROR_INVALIDDATA;
        } else {
            if ((codec != AVCHROMA_LOC_CENTER && codec != AVCHROMA_LOC_UNSPECIFIED) ||
                (stream != AVCHROMA_LOC_CENTER && stream != AVCHROMA_LOC_UNSPECIFIED) ||
                (f->chroma_location != AVCHROMA_LOC_CENTER &&
                 (f->chroma_location != AVCHROMA_LOC_UNSPECIFIED ||
                  (codec != AVCHROMA_LOC_CENTER && stream != AVCHROMA_LOC_CENTER))))
                return AVERROR_INVALIDDATA;
        }
    }
    for (size_t p = 0; p < 3; ++p) {
        const unsigned shift = p ? 1 : 0;
        const size_t width = (size_t)f->width >> shift;
        const size_t rows = (size_t)f->height >> shift;
        const int pitch = f->linesize[p];
        if (pitch <= 0 || (size_t)pitch < width || !f->data[p])
            return AVERROR_INVALIDDATA;
        if (rows - 1 > (SIZE_MAX - width) / (size_t)pitch)
            return AVERROR(EOVERFLOW);
        const size_t n = (rows - 1) * (size_t)pitch + width;
        const AVBufferRef *buf = av_frame_get_plane_buffer(f, (int)p);
        if (!buf || !buf->data)
            return AVERROR_INVALIDDATA;
        const uintptr_t start = (uintptr_t)buf->data;
        const uintptr_t ptr = (uintptr_t)f->data[p];
        if (ptr < start || ptr - start > buf->size ||
            n > buf->size - (size_t)(ptr - start) || n > UINTPTR_MAX - ptr)
            return AVERROR_INVALIDDATA;
        d.extent[p] = n;
    }
    return 0;
}

/* In the research bridge only, validate the first actual packet read
 * after each seek before it may enter the full-fidelity decoder. */
struct PreviewAnchor { int64_t pts, dts, pos; int size; };
static struct PreviewAnchor seek_anchor;
static int verify_first_packet;
static unsigned anchors_verified, seek_calls;

static int packet_is_idr(const AVPacket *p)
{
    const uint8_t *extra=d.codec->extradata;
    if (!extra || d.codec->extradata_size<7 || extra[0]!=1 ||
        (extra[4]&252)!=252 || !p->data || p->size<=0) return 0;
    unsigned width=1+(extra[4]&3);
    if(width==3) return 0;
    size_t at=0, end=(size_t)p->size;
    unsigned idr=0;
    while(at<end){
        if(end-at<width) return 0;
        uint32_t n=0;
        for(unsigned i=0;i<width;i++)n=(n<<8)|p->data[at++];
        if(!n || n>end-at || p->data[at]&128) return 0;
        unsigned type=p->data[at]&31;
        if(type==5){ if(!(p->data[at]&96))return 0; idr=1; }
        else if(type!=6 && type!=7 && type!=8 && type!=9 && type!=12)return 0;
        at+=n;
    }
    return (int)idr;
}
static int verify_seek_anchor(const AVPacket *p)
{
    if(p->pts!=seek_anchor.pts || p->dts!=seek_anchor.dts || p->pos!=seek_anchor.pos ||
       p->size!=seek_anchor.size || !(p->flags&AV_PKT_FLAG_KEY) ||
       (p->flags&(AV_PKT_FLAG_CORRUPT|AV_PKT_FLAG_DISCARD)) || !packet_is_idr(p)) {
        if(d.trace_phases)
            fprintf(stderr,"RVL_SEEK_MISMATCH want=%"PRId64":%"PRId64":%"PRId64":%d actual=%"PRId64":%"PRId64":%"PRId64":%d flags=%d\n",
             seek_anchor.pts,seek_anchor.dts,seek_anchor.pos,seek_anchor.size,
             p->pts,p->dts,p->pos,p->size,p->flags);
        return AVERROR_INVALIDDATA;
    }
    verify_first_packet=0;
    ++anchors_verified;
    return 0;
}
static int begin_anchor(const struct PreviewAnchor *anchor,int initial)
{
    if(!d.open || d.error || verify_first_packet || !d.codec || !d.format)
        return AVERROR(EINVAL);
    if(!initial || anchor->pts!=0){
        av_packet_unref(d.packet);
        av_frame_unref(d.frame);
        /* MOV accepts presentation time and maps it to its DTS index. */
        int rc=av_seek_frame(d.format,d.stream,anchor->pts,AVSEEK_FLAG_BACKWARD);
        if(rc<0)return rc;
        ++seek_calls;
        avcodec_flush_buffers(d.codec);
        d.draining=d.end=d.current=0;
    }
#ifdef RVL_CFR24_HOOK
    d.codec->skip_frame=AVDISCARD_DEFAULT;
    d.lab_packets=0;
    d.lab_bytes=0;
#endif
    seek_anchor=*anchor;
    verify_first_packet=1;
    return 0;
}

static int next_impl(void)
{
    if (!d.open)
        return AVERROR(EINVAL);
    d.current = 0;
    av_frame_unref(d.frame);
    if (d.error)
        return d.error;
    if (d.end || d.anchor_count >= d.cap)
        return 0;

    for (;;) {
        int ret = avcodec_receive_frame(d.codec, d.frame);
        if (ret == 0) {
            if ((ret = check_planes()) < 0)
                return fail(ret);
            if (d.trace) {
                const AVRational t = d.codec->pkt_timebase;
                if (fprintf(stderr,
                            "RVL_FRAME n=%u pts=%" PRId64 " best_effort=%" PRId64 " tb=%d/%d\n",
                            d.count, d.frame->pts, d.frame->best_effort_timestamp,
                            t.num, t.den) < 0)
                    return fail(AVERROR(EIO));
            }
            d.count++;
            d.anchor_count++;
            d.current = 1;
            return 1;
        }
        if (ret == AVERROR_EOF) {
            d.end = 1;
            return 0;
        }
        if (ret != AVERROR(EAGAIN))
            return fail(ret);
        if (d.draining)
            return fail(AVERROR_BUG);

        do {
            av_packet_unref(d.packet);
            const uint64_t begin = tick();
            ret = av_read_frame(d.format, d.packet);
            if (d.trace_phases) {
                d.demux_ns += elapsed(begin);
                d.input_packets += ret == 0;
            }
        } while (ret == 0 && d.packet->stream_index != d.stream);

        if(verify_first_packet && (ret!=0 || verify_seek_anchor(d.packet)<0))
            return fail(AVERROR_INVALIDDATA);
        if (ret == AVERROR_EOF) {
            d.draining = 1;
#ifdef RVL_CFR24_HOOK
            d.codec->skip_frame=AVDISCARD_DEFAULT;
#endif
            ret = avcodec_send_packet(d.codec, NULL);
        } else if (ret == 0) {
#ifdef RVL_CFR24_HOOK
            d.codec->skip_frame=AVDISCARD_DEFAULT;
            if(rvl_cfr_cfr_active()){
                if(d.packet->size<=0||d.packet->size>16*1024*1024||
                   d.lab_packets>=616u||d.lab_bytes>UINT64_C(134217728)-(uint64_t)d.packet->size)
                    return fail(AVERROR_INVALIDDATA);
                d.lab_packets++;d.lab_bytes+=(uint64_t)d.packet->size;
                if(!rvl_cfr_cfr_decode_all(d.packet->pts))d.codec->skip_frame=AVDISCARD_NONREF;
            }
#endif
            ret = avcodec_send_packet(d.codec, d.packet);
            av_packet_unref(d.packet);
        }
        if (ret == AVERROR_EOF && d.draining) {
            d.end = 1;
            return 0;
        }
        /* The decode API guarantees send and receive cannot both yield EAGAIN. */
        if (ret < 0)
            return fail(ret == AVERROR(EAGAIN) ? AVERROR_BUG : ret);
    }
}

int rvl_next(void)
{
    if (!d.trace_phases) return next_impl();
    const uint64_t before=tick();
    const int rc=next_impl();
    d.next_ns+=elapsed(before);
    d.next_calls++;
    return rc;
}

size_t rvl_width(void) { return d.current ? (size_t)d.frame->width : 0; }
size_t rvl_height(void) { return d.current ? (size_t)d.frame->height : 0; }
size_t rvl_stride(uint32_t p) { return d.current && p < 3 ? (size_t)d.frame->linesize[p] : 0; }
size_t rvl_extent(uint32_t p) { return d.current && p < 3 ? d.extent[p] : 0; }
const uint8_t *rvl_plane(uint32_t p) { return d.current && p < 3 ? d.frame->data[p] : NULL; }

int rvl_write_fd(uint32_t fd, const uint8_t *bytes, size_t length)
{
    if (!d.open)
        return AVERROR(EINVAL);
    if (d.error)
        return d.error;
    if ((fd != STDOUT_FILENO && fd != 4) || (!bytes && length))
        return fail(AVERROR(EINVAL));
    if (length > UINTPTR_MAX - (uintptr_t)bytes)
        return fail(AVERROR(EOVERFLOW));
    while (length) {
        const size_t n = length > (size_t)SSIZE_MAX ? (size_t)SSIZE_MAX : length;
        const uint64_t begin = tick();
        const ssize_t wrote = write((int)fd, bytes, n);
        if (d.trace_phases) {d.output_syscall_ns+=elapsed(begin); d.output_syscalls++;}
        if (wrote < 0 && errno == EINTR)
            continue;
        if (wrote <= 0)
            return fail(AVERROR(wrote == 0 ? EIO : errno));
        bytes += (size_t)wrote;
        length -= (size_t)wrote;
    }
    return 0;
}

int rvl_write_rows_fd(uint32_t fd, const uint8_t *src, size_t stride, size_t col_bytes, size_t rows)
{
    if (!d.open)
        return AVERROR(EINVAL);
    if (d.error)
        return d.error;
    if (fd != STDOUT_FILENO && fd != 4)
        return fail(AVERROR(EINVAL));
    if (!rows || !col_bytes)
        return 0;
    if (!src || stride < col_bytes)
        return fail(AVERROR(EINVAL));
    if (col_bytes > (size_t)SSIZE_MAX || rows - 1 > (SIZE_MAX - col_bytes) / stride ||
        (rows - 1) * stride + col_bytes > UINTPTR_MAX - (uintptr_t)src)
        return fail(AVERROR(EOVERFLOW));
    if (stride == col_bytes)
        return rvl_write_fd(fd, src, rows * col_bytes);

    /* 16 is POSIX's minimum supported iov count. Bound the total as well. */
    enum { IOV_BATCH = 16 };
    for (size_t row = 0; row < rows;) {
        struct iovec v[IOV_BATCH];
        int count = 0;
        for (; count < IOV_BATCH && (size_t)count < rows - row &&
               (size_t)count < (size_t)SSIZE_MAX / col_bytes; ++count) {
            v[count].iov_base = (void *)(src + (row + (size_t)count) * stride);
            v[count].iov_len = col_bytes;
        }
        row += (size_t)count;
        for (int first = 0; first < count;) {
            const uint64_t begin = tick();
            const ssize_t wrote = writev((int)fd, &v[first], count - first);
            if (d.trace_phases) {d.output_syscall_ns+=elapsed(begin);d.output_syscalls++;}
            if (wrote < 0 && errno == EINTR)
                continue;
            if (wrote <= 0)
                return fail(AVERROR(wrote == 0 ? EIO : errno));
            size_t consumed = (size_t)wrote;
            while (first < count && consumed >= v[first].iov_len) {
                consumed -= v[first].iov_len;
                first++;
            }
            if (first < count && consumed) {
                v[first].iov_base = (uint8_t *)v[first].iov_base + consumed;
                v[first].iov_len -= consumed;
            }
        }
    }
    return 0;
}

int rvl_write(const uint8_t *bytes, size_t length)
{
    return rvl_write_fd(STDOUT_FILENO, bytes, length);
}

int rvl_write_rows(const uint8_t *src, size_t stride, size_t col_bytes, size_t rows)
{
    return rvl_write_rows_fd(STDOUT_FILENO, src, stride, col_bytes, rows);
}
