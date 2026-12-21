#define _GNU_SOURCE
/* Private experiment only. Codec/demux remain owned by one dedicated thread.
 * A two-slot queue transfers checked AVFrame references, never pixel copies.
 * No application/release default changes; use a separate research link target.
 */
#define rvl_open src_open
#define rvl_actual_thread_mode src_actual_thread_mode
#define rvl_next src_next
#define rvl_width src_width
#define rvl_height src_height
#define rvl_stride src_stride
#define rvl_extent src_extent
#define rvl_plane src_plane
#define rvl_close src_close
#define rvl_write_fd src_write_fd
#define rvl_write_rows_fd src_write_rows_fd
#define rvl_write src_write
#define rvl_write_rows src_write_rows
/* Internal CFR24 fast path, available only through the validated coordinator. */
#include <stdint.h>
#define RVL_CFR24_HOOK 1
static int rvl_cfr_cfr_decode_all(int64_t);
static int rvl_cfr_cfr_active(void);
#include "avdecode.c"
#undef rvl_open
#undef rvl_actual_thread_mode
#undef rvl_next
#undef rvl_width
#undef rvl_height
#undef rvl_stride
#undef rvl_extent
#undef rvl_plane
#undef rvl_close
#undef rvl_write_fd
#undef rvl_write_rows_fd
#undef rvl_write
#undef rvl_write_rows
#include <pthread.h>

enum { PREFETCH_SLOTS = 2 };
struct Prefetched {
    AVFrame *frame;
    size_t extent[3];
};
static struct {
    pthread_mutex_t lock;
    pthread_cond_t changed;
    pthread_t producer;
    int open, stopped, done, result, output_error, reported_thread_mode, preview_left;
    unsigned head, count;
    int trace;
    uint64_t phase_start, consumer_wait_ns, consumer_write_ns, producer_backpressure_ns;
    unsigned produced, consumed, empty_wait_calls, full_wait_calls, out_syscalls;
    struct Prefetched queued[PREFETCH_SLOTS], current;
} q = {.lock=PTHREAD_MUTEX_INITIALIZER, .changed=PTHREAD_COND_INITIALIZER};

/* The producer and consumer each own their own counters until join.
 * Expose intervals, not disjoint times: decode can overlap consumer writes. */
static uint64_t sample_time(void)
{
    if (!q.trace) return 0;
    int saved=errno;
    struct timespec ts;
    int rc=clock_gettime(CLOCK_MONOTONIC,&ts);
    errno=saved;
    return rc==0?UINT64_C(1000000000)*(uint64_t)ts.tv_sec+(uint64_t)ts.tv_nsec:0;
}
static uint64_t interval(uint64_t begin)
{
    uint64_t now=sample_time();
    return begin && now>=begin ? now-begin : 0;
}

/* Private exact sparse selection. The values are request lower bounds in
 * validated stream ticks, NOT preselected frame indices from an oracle. */
static struct {
    int64_t target[32], last;
    int64_t last_output;
    int have_output;
    unsigned count, at;
    int trace, have_last, have_anchor;
    unsigned indexed, scanned_packets;
    int selfscan;
    struct PreviewAnchor anchors[32], current;
} preview;

static int same_anchor(const struct PreviewAnchor *a,const struct PreviewAnchor *b)
{
    return a->pts==b->pts && a->dts==b->dts && a->pos==b->pos && a->size==b->size;
}
static int decimal(const char **cursor,int negative,int64_t *v)
{
    const char *p=*cursor;
    if(*p=='-' && negative){ negative=1; p++; }else negative=0;
    if(*p<'0' || *p>'9')return AVERROR(EINVAL);
    uint64_t n=0;
    do {
        unsigned c=(unsigned)(*p-'0');
        if(n>((uint64_t)INT64_MAX-c)/10)return AVERROR(EOVERFLOW);
        n=n*10+c; p++;
    }while(*p>='0' && *p<='9');
    *v=negative?-(int64_t)n:(int64_t)n;
    *cursor=p;
    return 0;
}
static int parse_anchors(const char *src)
{
    if(!src)return 0;
    if(!*src)return AVERROR(EINVAL);
    for(unsigned i=0;i<preview.count;i++){
        struct PreviewAnchor *a=&preview.anchors[i];
        int64_t size=0;
        if(decimal(&src,0,&a->pts)<0 || *src!=':' ||
           (++src,decimal(&src,1,&a->dts))<0 || *src!=':' ||
           (++src,decimal(&src,0,&a->pos))<0 || *src!=':' ||
           (++src,decimal(&src,0,&size))<0 || size<1 || size>16*1024*1024 ||
           a->dts>a->pts || a->pts>preview.target[i])return AVERROR(EINVAL);
        a->size=(int)size;
        if(i && !same_anchor(a,&preview.anchors[i-1]) &&
           (a->pts<=preview.anchors[i-1].pts || a->dts<=preview.anchors[i-1].dts ||
            a->pos<=preview.anchors[i-1].pos)) return AVERROR(EINVAL);
        if(i+1<preview.count){ if(*src!=',')return AVERROR(EINVAL); ++src; }
        else if(*src)return AVERROR(EINVAL);
    }
    preview.indexed=1;
    return 0;
}

/* Research-only in-process index. Keep the same strict MOV demux,
 * and verify the retrieved IDR packet again post-seek. Never infer frame
 * timestamps from an index entry that stores only decode timestamps. */
static int derive_anchors(void)
{
    if(d.format->nb_streams!=1 || !d.format->pb ||
       !(d.format->pb->seekable&AVIO_SEEKABLE_NORMAL))return AVERROR(EINVAL);
    int64_t size=avio_size(d.format->pb);
    if(size<=0 || size>INT64_C(1073741824))return AVERROR(EINVAL);
    struct PreviewAnchor previous={0};
    unsigned ready=0;
    int have_previous=0, result=0;
    for(;;) {
        av_packet_unref(d.packet);
        int rc=av_read_frame(d.format,d.packet);
        if(rc==AVERROR_EOF)break;
        if(rc<0){result=rc;break;}
        if(++preview.scanned_packets>4096 || d.packet->stream_index!=d.stream) {
            result=AVERROR_INVALIDDATA;break;
        }
        AVPacket *p=d.packet;
        if(p->size<=0 || p->size>16*1024*1024 || p->pos<0 || p->pos>size-p->size ||
           (p->flags&(AV_PKT_FLAG_CORRUPT|AV_PKT_FLAG_DISCARD))) {
            result=AVERROR_INVALIDDATA;break;
        }
        if(!(p->flags&AV_PKT_FLAG_KEY))continue;
        struct PreviewAnchor a={p->pts,p->dts,p->pos,p->size};
        if(a.pts<0 || a.dts==AV_NOPTS_VALUE || a.dts>a.pts || !packet_is_idr(p) ||
          (!have_previous && a.pts!=0) ||
          (have_previous && (a.pts<=previous.pts || a.dts<=previous.dts || a.pos<=previous.pos))) {
            result=AVERROR_INVALIDDATA;break;
        }
        while(ready<preview.count && preview.target[ready]<a.pts) {
            if(!have_previous){result=AVERROR_INVALIDDATA;break;}
            preview.anchors[ready++]=previous;
        }
        if(result<0 || ready==preview.count)break;
        previous=a;
        have_previous=1;
    }
    av_packet_unref(d.packet);
    if(result<0)return result;
    if(!have_previous)return AVERROR_INVALIDDATA;
    while(ready<preview.count)preview.anchors[ready++]=previous;
    preview.selfscan=1;
    preview.indexed=1;
    return 0;
}

static int parse_rational_times(const char *src,AVRational tb)
{
    while(*src){
        int64_t n, den;
        if(preview.count>=32 || decimal(&src,0,&n)<0 || *src!='/' ||
           (++src,decimal(&src,0,&den))<0 || !den)return AVERROR(EINVAL);
        __int128 numer=(__int128)n*tb.den;
        __int128 denom=(__int128)den*tb.num;
        __int128 ceil_ticks=(numer+denom-1)/denom;
        if(ceil_ticks>INT64_MAX ||
           (preview.count && ceil_ticks<=preview.target[preview.count-1]))return AVERROR(EINVAL);
        preview.target[preview.count++]=(int64_t)ceil_ticks;
        if(!*src)break;
        if(*src++!=',' || !*src)return AVERROR(EINVAL);
    }
    return preview.count?0:AVERROR(EINVAL);
}

static int preview_init(void)
{
    const char *src=getenv("RVL_PREVIEW_TICKS");
    const char *timebase=getenv("RVL_PREVIEW_TIMEBASE");
    const char *trace=getenv("RVL_PREVIEW_TRACE");
    const char *times=getenv("RVL_PREVIEW_TIMES");
    const char *self=getenv("RVL_PREVIEW_INDEX_SELF");
    const AVRational tb=d.codec->pkt_timebase;
    AVStream *st=d.format->streams[d.stream];
    char expected[64];
    memset(&preview,0,sizeof(preview));
    seek_calls=anchors_verified=0;
    verify_first_packet=0;
    if (tb.num<=0 || tb.den<=0 || st->start_time!=0 ||
        (trace && strcmp(trace,"0") && strcmp(trace,"1"))) return AVERROR(EINVAL);
    preview.trace=trace && !strcmp(trace,"1");
    if(self){
        if(strcmp(self,"1") || !times || src || timebase || getenv("RVL_PREVIEW_ANCHORS"))
            return AVERROR(EINVAL);
        int rc=parse_rational_times(times,tb);
        return rc<0?rc:derive_anchors();
    }
    if (!src || !*src || !timebase || times) return AVERROR(EINVAL);
    int written=snprintf(expected,sizeof(expected),"%d/%d",tb.num,tb.den);
    if(written<=0 || (size_t)written>=sizeof(expected) || strcmp(timebase,expected)) return AVERROR(EINVAL);
    while (*src) {
        if(preview.count>=32 || *src<'0' || *src>'9')return AVERROR(EINVAL);
        uint64_t value=0;
        do {
            unsigned digit=(unsigned)(*src-'0');
            if(value>((uint64_t)INT64_MAX-digit)/10)return AVERROR(EOVERFLOW);
            value=value*10+digit;
            src++;
        } while(*src>='0' && *src<='9');
        if(preview.count && (int64_t)value<=preview.target[preview.count-1])return AVERROR(EINVAL);
        preview.target[preview.count++]=(int64_t)value;
        if(!*src)break;
        if(*src++!=',' || !*src)return AVERROR(EINVAL);
    }
    preview.trace=trace && !strcmp(trace,"1");
    return preview.count?parse_anchors(getenv("RVL_PREVIEW_ANCHORS")):AVERROR(EINVAL);
}

static int64_t rvl_cfr_exact_target(int64_t ticks)
{
    return ticks<0||ticks>INT64_MAX-511 ? -1 : (ticks+511)&~(int64_t)511;
}

static int rvl_cfr_cfr_active(void)
{
    const char *s=getenv("RVL_CFR24_ACTIVE");
    return s && !strcmp(s,"1") && preview.indexed && !preview.selfscan &&
        d.codec && d.codec->thread_count==1 && !d.codec->active_thread_type &&
        d.codec->pkt_timebase.num==1 &&
        d.codec->pkt_timebase.den==12288;
}

static int rvl_cfr_cfr_decode_all(int64_t pts)
{
    if(!rvl_cfr_cfr_active()||pts<0||(pts&511))return 1;
    /* Decoder still decides whether data is a reference; caller proves
     * cadence and validates actual chosen frames against the oracle. */
    for(unsigned i=0;i<preview.count;i++)
        if(rvl_cfr_exact_target(preview.target[i])==pts)return 1;
    return 0;
}

static int next_selected(void)
{
    if(preview.at==preview.count)return 0;
    if(preview.indexed && (!preview.have_anchor ||
       !same_anchor(&preview.current,&preview.anchors[preview.at]))) {
        int n=begin_anchor(&preview.anchors[preview.at],!preview.have_anchor && !preview.selfscan);
        if(n<0)return n;
        /* Separate alpha.10 workers started each explicit IDR group
         * with a fresh decoded-frame budget and monotonic frame sequence.
         * Preserve that boundary here; never relax order across outputs.
         * Self-scanning single-job profiles keep their existing total cap. */
        if(preview.have_anchor && !preview.selfscan) {
            preview.have_last=0;
            d.anchor_count=0;
        }
        preview.current=preview.anchors[preview.at];
        preview.have_anchor=1;
    }
    for(;;) {
        int n=src_next();
        if(n!=1)return n<0?n:AVERROR_INVALIDDATA;
        const int64_t pts=d.frame->pts;
        if(pts<0 || pts!=d.frame->best_effort_timestamp ||
            (preview.indexed && pts<preview.current.pts) ||
            (preview.have_last && pts<=preview.last))return AVERROR_INVALIDDATA;
        preview.have_last=1;
        preview.last=pts;
        if(pts<preview.target[preview.at])continue;
        if(rvl_cfr_cfr_active()){
            const int reject=pts!=rvl_cfr_exact_target(preview.target[preview.at]);
            if(reject){
                const unsigned char event=0x43;
                ssize_t sent;
                do sent=write(5,&event,sizeof(event));while(sent<0&&errno==EINTR);
                if(sent!=(ssize_t)sizeof(event))return AVERROR(EIO);
                return AVERROR_INVALIDDATA;
            }
        }
        if(preview.have_output && pts<=preview.last_output)
            return AVERROR_INVALIDDATA;
        preview.last_output=pts;
        preview.have_output=1;
        // Duplicate requests are deliberately rejected, not silently collapsed.
        if(preview.at+1<preview.count && pts>=preview.target[preview.at+1]) return AVERROR(EINVAL);
        if(preview.trace && fprintf(stderr,"RVL_PREVIEW row=%u pts=%" PRId64 " tb=%d/%d\n",
            preview.at, pts, d.codec->pkt_timebase.num, d.codec->pkt_timebase.den)<0)return AVERROR(EIO);
        preview.at++;
        return 1;
    }
}

static void *run_decoder(void *unused)
{
    (void)unused;
    int result=0;
    for (;;) {
        pthread_mutex_lock(&q.lock);
        while (!q.stopped && q.count == PREFETCH_SLOTS) {
            uint64_t begin=sample_time();
            pthread_cond_wait(&q.changed,&q.lock);
            if (q.trace) { q.producer_backpressure_ns+=interval(begin); ++q.full_wait_calls; }
        }
        int stop=q.stopped;
        pthread_mutex_unlock(&q.lock);
        if (stop) break;
        int n=next_selected();
        if (n!=1) { result=n; break; }
        struct Prefetched frame={.frame=av_frame_clone(d.frame)};
        if (!frame.frame) { result=AVERROR(ENOMEM); break; }
        for (unsigned i=0;i<3;i++) frame.extent[i]=src_extent(i);
        pthread_mutex_lock(&q.lock);
        if (q.stopped) {
            pthread_mutex_unlock(&q.lock);
            av_frame_free(&frame.frame);
            break;
        }
        /* Only this producer can increase count; the consumer can only pop. */
        q.queued[(q.head+q.count)%PREFETCH_SLOTS]=frame;
        ++q.count;
        ++q.produced;
        pthread_cond_broadcast(&q.changed);
        pthread_mutex_unlock(&q.lock);
    }
    pthread_mutex_lock(&q.lock);
    q.done=1;
    q.result=result;
    pthread_cond_broadcast(&q.changed);
    pthread_mutex_unlock(&q.lock);
    return NULL;
}

/* Private positioned-output mode: one child owns only validated, disjoint
 * request slots provided by its parent. Never enabled by the shipped launcher. */
#include <fcntl.h>
#include <sys/stat.h>
#include "native-positioned-write.h"
enum { MAX_SLOTS=32 };
static const uint64_t slot_bytes[2]={UINT64_C(3110400),UINT64_C(777600)};
static struct {
    int active, low, last;
    unsigned count, next, slot[MAX_SLOTS];
    uint64_t wrote[2];
} slotout;
int rvl_preview_output_mode(void);
static int slot_fd(int fd,uint64_t bytes,unsigned greatest,struct stat *st)
{
    int flags=fcntl(fd,F_GETFL);
    if(flags<0 || (flags&O_PATH) || (flags&O_ACCMODE)==O_RDONLY || (flags&O_APPEND) ||
       fstat(fd,st)<0 || !S_ISREG(st->st_mode) ||
       st->st_size<0 || (uint64_t)st->st_size%bytes ||
       (uint64_t)st->st_size/bytes>MAX_SLOTS || (uint64_t)st->st_size/bytes<=greatest)
        return AVERROR(EINVAL);
    return 0;
}
static int slot_init(void)
{
    memset(&slotout,0,sizeof(slotout));
    const char *s=getenv("RVL_SLOT_ORDER");
    if(!s)return 0;
    const int mode=rvl_preview_output_mode();
    if(mode<0 || !preview.indexed || preview.selfscan)return AVERROR(EINVAL);
    slotout.low=mode==0;
    while(*s){
        int64_t n=0;
        if(slotout.count>=MAX_SLOTS || decimal(&s,0,&n)<0 || n<0 || n>=MAX_SLOTS ||
           (slotout.count && n<=slotout.slot[slotout.count-1]))return AVERROR(EINVAL);
        slotout.slot[slotout.count++]=(unsigned)n;
        if(!*s)break;
        if(*s++!=',' || !*s)return AVERROR(EINVAL);
    }
    if(!slotout.count || slotout.count!=preview.count)return AVERROR(EINVAL);
    const unsigned greatest=slotout.slot[slotout.count-1];
    const char *input=getenv("RVL_INPUT");
    if(!input)input="/media/input.mp4";
    struct stat st[2], srcst;
    if(stat(input,&srcst)<0 || !S_ISREG(srcst.st_mode))return AVERROR(EINVAL);
    if(slot_fd(1,slot_bytes[0],greatest,&st[0])<0 ||
       (slotout.low && (slot_fd(4,slot_bytes[1],greatest,&st[1])<0 ||
          (st[0].st_dev==st[1].st_dev && st[0].st_ino==st[1].st_ino) ||
          (uint64_t)st[0].st_size/slot_bytes[0]!=(uint64_t)st[1].st_size/slot_bytes[1])))
        return AVERROR(EINVAL);
    if((st[0].st_dev==srcst.st_dev && st[0].st_ino==srcst.st_ino) ||
       (slotout.low && (st[1].st_dev==srcst.st_dev && st[1].st_ino==srcst.st_ino)))
        return AVERROR(EINVAL);
    slotout.active=1;
    return 0;
}
static int slot_complete(void)
{
    if(!slotout.active || !slotout.last)return 1;
    return slotout.wrote[0]==slot_bytes[0] &&
        (!slotout.low || slotout.wrote[1]==slot_bytes[1]);
}

int rvl_open(void)
{
    if (q.open) return AVERROR(EBUSY);
    const char *trace=getenv("RVL_PREFETCH_TRACE");
    if (trace && strcmp(trace,"0") && strcmp(trace,"1")) return AVERROR(EINVAL);
    q.trace=trace && !strcmp(trace,"1");
    q.phase_start=sample_time();
    q.consumer_wait_ns=q.consumer_write_ns=q.producer_backpressure_ns=0;
    q.produced=q.consumed=q.empty_wait_calls=q.full_wait_calls=q.out_syscalls=0;
    int n=src_open();
    if (n!=0) return n;
    n=preview_init();
    if(n==0)n=slot_init();
    if(n<0){ (void)src_close(); return n; }
    q.reported_thread_mode=src_actual_thread_mode();
    q.preview_left=d.preview_left;
    q.stopped=q.done=q.result=q.output_error=0;
    q.head=q.count=0;
    n=pthread_create(&q.producer,NULL,run_decoder,NULL);
    if (n!=0) { (void)src_close(); return AVERROR(n); }
    q.open=1;
    return 0;
}

int rvl_actual_thread_mode(void)
{
    return q.open ? q.reported_thread_mode : AVERROR(EINVAL);
}

/* Private worker preset; not a user environment override in alpha.9. */
int rvl_preview_output_mode(void)
{
    const char *s=getenv("RVL_PREVIEW_OUTPUT");
    if(!s || !strcmp(s,"dual"))return 0;
    if(!strcmp(s,"1080"))return 1;
    return -1;
}

int rvl_preview_chroma(void)
{
    return q.open ? q.preview_left : AVERROR(EINVAL);
}

int rvl_next(void)
{
    if (!q.open) return AVERROR(EINVAL);
    if (q.output_error) return q.output_error;
    if(!slot_complete())return q.output_error=AVERROR(EIO);
    av_frame_free(&q.current.frame);
    pthread_mutex_lock(&q.lock);
    while (!q.count && !q.done) {
        uint64_t begin=sample_time();
        pthread_cond_wait(&q.changed,&q.lock);
        if (q.trace) { q.consumer_wait_ns+=interval(begin); ++q.empty_wait_calls; }
    }
    int value=q.result;
    if (q.count) {
        q.current=q.queued[q.head];
        q.queued[q.head]=(struct Prefetched){0};
        q.head=(q.head+1)%PREFETCH_SLOTS;
        --q.count;
        ++q.consumed;
        pthread_cond_broadcast(&q.changed);
        value=1;
    }
    pthread_mutex_unlock(&q.lock);
    if(slotout.active){
        if(value==1){
            if(slotout.next>=slotout.count)return q.output_error=AVERROR(EOVERFLOW);
            slotout.last=1;
            slotout.next++;
            slotout.wrote[0]=slotout.wrote[1]=0;
        }else if(value==0 && slotout.next!=slotout.count){
            return q.output_error=AVERROR(EIO);
        }
    }
    return value;
}

int rvl_close(void)
{
    if (!q.open) return 0;
    pthread_mutex_lock(&q.lock);
    q.stopped=1;
    pthread_cond_broadcast(&q.changed);
    pthread_mutex_unlock(&q.lock);
    /* Do not free frames if impossible join failure abandons a live thread. */
    if (pthread_join(q.producer,NULL)!=0) abort();
    av_frame_free(&q.current.frame);
    for (unsigned i=0;i<PREFETCH_SLOTS;i++) av_frame_free(&q.queued[i].frame);
    q.open=0;
    const unsigned decoded_frames=d.count;
    const int trace_phase=d.trace_phases;
    int n=src_close();
    int result=q.output_error ? q.output_error : (q.result ? q.result : n);
    if(!result && slotout.active && (slotout.next!=slotout.count || !slot_complete()))
        result=AVERROR(EIO);
    if (trace_phase || q.trace)
        fprintf(stderr,"RVL_PREVIEW_INDEX anchors_verified=%u seek_calls=%u decoded_frames=%u indexed=%u\n",
            anchors_verified,seek_calls,decoded_frames,preview.indexed);
    if(trace_phase && preview.selfscan)
        fprintf(stderr,"RVL_PREVIEW_SELFSCAN packets=%u\n",preview.scanned_packets);
    if (q.trace)
        fprintf(stderr,"RVL_PREFETCH_PHASES total_ns=%" PRIu64 " consumer_wait_ns=%" PRIu64
                " consumer_write_ns=%" PRIu64 " producer_backpressure_ns=%" PRIu64
                " produced=%u consumed=%u empty_wait=%u full_wait=%u out_syscalls=%u exit=%d\n",
                interval(q.phase_start),q.consumer_wait_ns,q.consumer_write_ns,q.producer_backpressure_ns,
                q.produced,q.consumed,q.empty_wait_calls,q.full_wait_calls,q.out_syscalls,result);
    return result;
}

size_t rvl_width(void) { return q.current.frame ? (size_t)q.current.frame->width : 0; }
size_t rvl_height(void) { return q.current.frame ? (size_t)q.current.frame->height : 0; }
size_t rvl_stride(uint32_t p) { return q.current.frame && p<3 ? (size_t)q.current.frame->linesize[p] : 0; }
size_t rvl_extent(uint32_t p) { return q.current.frame && p<3 ? q.current.extent[p] : 0; }
const uint8_t *rvl_plane(uint32_t p) { return q.current.frame && p<3 ? q.current.frame->data[p] : NULL; }

/* Main-thread output only. Do not touch decoder error or trace counters
 * while the producer owns them. Original core contract: 1 and 4 only. */
int rvl_write_fd(uint32_t fd,const uint8_t *bytes,size_t length)
{
    if (!q.open) return AVERROR(EINVAL);
    if (q.output_error) return q.output_error;
    if ((fd!=STDOUT_FILENO && fd!=4) || (!bytes && length))
        return q.output_error=AVERROR(EINVAL);
    if (length>UINTPTR_MAX-(uintptr_t)bytes)
        return q.output_error=AVERROR(EOVERFLOW);
    if(slotout.active){
        const unsigned lane=fd==STDOUT_FILENO?0:1;
        if(!slotout.last || !slotout.next || (lane && !slotout.low) ||
           slotout.wrote[lane]>slot_bytes[lane] || length>slot_bytes[lane]-slotout.wrote[lane])return q.output_error=AVERROR(EOVERFLOW);
        const uint64_t pos=slot_bytes[lane]*slotout.slot[slotout.next-1]+slotout.wrote[lane];
        const uint64_t begin=sample_time();
        const int rc=rvl_pwrite_exact_at((int)fd,bytes,length,pos);
        if(q.trace){q.consumer_write_ns+=interval(begin);++q.out_syscalls;}
        if(rc<0)return q.output_error=rc;
        slotout.wrote[lane]+=length;
        return 0;
    }
    while (length) {
        size_t request=length>(size_t)SSIZE_MAX?(size_t)SSIZE_MAX:length;
        uint64_t begin=sample_time();
        ssize_t n=write((int)fd,bytes,request);
        if (q.trace) { q.consumer_write_ns+=interval(begin); ++q.out_syscalls; }
        if (n<0 && errno==EINTR) continue;
        if (n<=0) return q.output_error=AVERROR(n==0?EIO:errno);
        bytes+=(size_t)n;
        length-=(size_t)n;
    }
    return 0;
}

int rvl_write_rows_fd(uint32_t fd,const uint8_t *p,size_t stride,size_t cols,size_t rows)
{
    if (!q.open) return AVERROR(EINVAL);
    if (q.output_error) return q.output_error;
    if (fd!=STDOUT_FILENO && fd!=4) return q.output_error=AVERROR(EINVAL);
    if (!rows || !cols) return 0;
    if (!p || stride<cols) return q.output_error=AVERROR(EINVAL);
    if (cols>(size_t)SSIZE_MAX || rows-1>(SIZE_MAX-cols)/stride ||
        (rows-1)*stride+cols>UINTPTR_MAX-(uintptr_t)p)
        return q.output_error=AVERROR(EOVERFLOW);
    if (stride==cols) return rvl_write_fd(fd,p,rows*cols);
    if(slotout.active){
        for(size_t row=0;row<rows;row++){
            const int rc=rvl_write_fd(fd,p+row*stride,cols);
            if(rc<0)return rc;
        }
        return 0;
    }
    for (size_t row=0;row<rows;) {
        struct iovec spans[16];
        int count=0;
        for (;count<16 && (size_t)count<rows-row &&
               (size_t)count<(size_t)SSIZE_MAX/cols;count++) {
            spans[count].iov_base=(void *)(p+(row+(size_t)count)*stride);
            spans[count].iov_len=cols;
        }
        row+=(size_t)count;
        for (int first=0;first<count;) {
            uint64_t begin=sample_time();
            ssize_t n=writev((int)fd,&spans[first],count-first);
            if (q.trace) { q.consumer_write_ns+=interval(begin); ++q.out_syscalls; }
            if (n<0 && errno==EINTR) continue;
            if (n<=0) return q.output_error=AVERROR(n==0?EIO:errno);
            size_t left=(size_t)n;
            while (first<count && left>=spans[first].iov_len) {
                left-=spans[first].iov_len;
                first++;
            }
            if (first<count && left) {
                spans[first].iov_base=(uint8_t *)spans[first].iov_base+left;
                spans[first].iov_len-=left;
            }
        }
    }
    return 0;
}

int rvl_write(const uint8_t *p,size_t n) { return rvl_write_fd(STDOUT_FILENO,p,n); }
int rvl_write_rows(const uint8_t *p,size_t stride,size_t cols,size_t rows)
{ return rvl_write_rows_fd(STDOUT_FILENO,p,stride,cols,rows); }
