/* Private lab only: reuse the pinned strict bridge probe/demux and IDR check.
 * Emitted anchors must be verified again by the original worker on seek. */
#define RVL_HOSTED_MOV_ONLY 1
#include "bridge/avdecode.c"
int main(void)
{
    (void)&begin_anchor;
    if(rvl_open()!=0)return 2;
    AVStream *st=d.format->streams[d.stream];
    int64_t bytes=avio_size(d.format->pb);
    if(st->start_time || st->time_base.den<=0 || st->time_base.num<=0 ||
       bytes<=0 || bytes>INT64_C(1073741824)){rvl_close();return 2;}
    printf("%d/%d\n",st->time_base.num,st->time_base.den);
    int64_t pts=-1,dts=AV_NOPTS_VALUE,prev_pos=-1;
    unsigned seen=0,keys=0;
    int status=0;
    for(;;){
        av_packet_unref(d.packet);
        int rc=av_read_frame(d.format,d.packet);
        if(rc==AVERROR_EOF)break;
        const AVPacket *p=d.packet;
        if(rc<0 || ++seen>4096 || p->stream_index!=d.stream ||
           p->size<=0 || p->size>16*1024*1024 || p->pos<0 || p->pos>bytes-p->size ||
           (p->flags&(AV_PKT_FLAG_CORRUPT|AV_PKT_FLAG_DISCARD))){status=3;break;}
        if(!(p->flags&AV_PKT_FLAG_KEY))continue;
        if(p->pts<=pts || p->dts==AV_NOPTS_VALUE || p->dts>p->pts || p->dts<=dts ||
           p->pos<=prev_pos || (!keys&&p->pts!=0) || !packet_is_idr(p)){status=3;break;}
        pts=p->pts;dts=p->dts;prev_pos=p->pos;++keys;
        if(printf("%"PRId64":%"PRId64":%"PRId64":%d\n",pts,dts,p->pos,p->size)<0){
            status=4;break;
        }
    }
    if(!keys||fflush(stdout))status=4;
    if(rvl_close()!=0&&!status)status=3;
    return status;
}
