/* Reuse the pinned strict bridge probe/demux and IDR check.
 * Emitted anchors must be verified again by the original worker on seek. */
#define RVL_HOSTED_MOV_ONLY 1
#include "index-bridge/avdecode.c"
#include "cfr-audit.h"
#include "sps-progressive.h"

/* Conservative admission for reusing a decoder across seek intervals.
 * Any parameter-set NAL or FFmpeg packet extradata update retains the
 * established one-decoder-per-IDR scheduler, without rejecting the clip. */
static int static_packet_config(const AVPacket *p,const AVCodecParameters *c)
{
    const uint8_t *e=c->extradata;
    if(c->codec_tag!=MKTAG('a','v','c','1') || !e || c->extradata_size<7 ||
       e[0]!=1 || (e[4]&252)!=252 || !p->data || p->size<=0 ||
       av_packet_get_side_data(p,AV_PKT_DATA_NEW_EXTRADATA,NULL) ||
       av_packet_get_side_data(p,AV_PKT_DATA_PARAM_CHANGE,NULL))
        return 0;
    const unsigned width=1+(e[4]&3);
    if(width==3)return 0;
    size_t at=0,end=(size_t)p->size;
    while(at<end){
        if(end-at<width)return 0;
        uint32_t bytes=0;
        for(unsigned i=0;i<width;i++)bytes=(bytes<<8)|p->data[at++];
        if(!bytes || bytes>end-at || (p->data[at]&128))return 0;
        switch(p->data[at]&31){
        case 1: case 5: case 6: case 9: case 12: break;
        default:return 0;
        }
        at+=bytes;
    }
    return 1;
}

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
    uint8_t initial[4096];
    const int config_len=st->codecpar->extradata_size;
    const unsigned initial_tag=st->codecpar->codec_tag;
    struct rvl_cfr_audit audit={0};
    int status=0,stable=config_len>=7 && config_len<=(int)sizeof(initial) && st->codecpar->extradata;
    if(stable)memcpy(initial,st->codecpar->extradata,(size_t)config_len);
    const char *requested=getenv("RVL_INDEX_CFR24");
    unsigned pps_id=0;
    const int sps_frame_only=requested&&!strcmp(requested,"1")&&stable&&rvl_avcc_progressive_single_sps(initial,(size_t)config_len,&pps_id);
    for(;;){
        av_packet_unref(d.packet);
        int rc=av_read_frame(d.format,d.packet);
        if(rc==AVERROR_EOF)break;
        const AVPacket *p=d.packet;
        if(rc<0 || ++seen>4096 || p->stream_index!=d.stream ||
           p->size<=0 || p->size>16*1024*1024 || p->pos<0 || p->pos>bytes-p->size ||
           (p->flags&(AV_PKT_FLAG_CORRUPT|AV_PKT_FLAG_DISCARD))){status=3;break;}
        stable=stable && st->codecpar->codec_tag==initial_tag &&
          st->codecpar->extradata_size==config_len && st->codecpar->extradata &&
          !memcmp(st->codecpar->extradata,initial,(size_t)config_len) &&
          static_packet_config(p,st->codecpar);
        if(stable&&sps_frame_only){
            const unsigned width=1+(st->codecpar->extradata[4]&3u);
            (void)rvl_cfr_note(&audit,p->data,(size_t)p->size,width,pps_id,p->pts,p->dts);
        }
        if(!(p->flags&AV_PKT_FLAG_KEY))continue;
        if(p->pts<=pts || p->dts==AV_NOPTS_VALUE || p->dts>p->pts || p->dts<=dts ||
           p->pos<=prev_pos || (!keys&&p->pts!=0) || !packet_is_idr(p)){status=3;break;}
        pts=p->pts;dts=p->dts;prev_pos=p->pos;++keys;
        if(printf("%"PRId64":%"PRId64":%"PRId64":%d\n",pts,dts,p->pos,p->size)<0){
            status=4;break;
        }
    }
    if(!status && keys && stable && fputs("static-config=1\n",stdout)==EOF)status=4;
    if(!status && keys && stable && sps_frame_only && st->time_base.num==1 && st->time_base.den==12288 &&
       st->codecpar->field_order==AV_FIELD_PROGRESSIVE && st->nb_frames>0 &&
       st->nb_frames<=RVL_CFR_MAX_PICTURES && rvl_cfr_completed(&audit,(unsigned)st->nb_frames)){
        if(fputs("cfr24-shape=1\n",stdout)==EOF)status=4;
    }
    if(!keys||fflush(stdout))status=4;
    if(rvl_close()!=0&&!status)status=3;
    return status;
}
