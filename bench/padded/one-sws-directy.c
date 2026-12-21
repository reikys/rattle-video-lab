// Independent control: same padded-file reader; FFmpeg libswscale + C packing.
#include <libavutil/frame.h>
#include <libavutil/buffer.h>
#include <libavutil/mem.h>
#include <libswscale/swscale.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
extern int rvl_h264_open(void);
extern int rvl_h264_next(void);
extern void rvl_h264_close(void);
extern const uint8_t *rvl_h264_plane(uint32_t i);
extern size_t rvl_h264_stride(uint32_t i);
extern int rvl_h264_write(uint32_t fd,const uint8_t *p,size_t size);
static void no_free(void *opaque,uint8_t *p){(void)opaque;(void)p;}
static void layout(AVFrame *f,int w,int h){
    f->format=AV_PIX_FMT_YUV420P;f->width=w;f->height=h;f->chroma_location=AVCHROMA_LOC_LEFT;
    f->color_range=AVCOL_RANGE_MPEG;
}
static int write_nv(const AVFrame *f,int fd,uint8_t *dst){
    int w=f->width,h=f->height;
    if(f->data[0]!=dst||f->linesize[0]!=w)return -1;
    uint8_t *z=dst+(size_t)w*(size_t)h;
    for(int y=0;y<h/2;y++){
        const uint8_t *u=f->data[1]+(size_t)y*(size_t)f->linesize[1];
        const uint8_t *v=f->data[2]+(size_t)y*(size_t)f->linesize[2];
        for(int i=0;i<w/2;i++){z[2*i]=u[i];z[2*i+1]=v[i];}
        z+=w;
    }
    return rvl_h264_write((uint32_t)fd,dst,(size_t)w*(size_t)h*3/2);
}
int main(int argc,char **argv){
    if(argc!=2 || (strcmp(argv[1],"1")&&strcmp(argv[1],"2")&&strcmp(argv[1],"4")))return 2;
    int rc=5;
    if(rvl_h264_open()!=0){rvl_h264_close();return 2;}
    AVFrame *s=av_frame_alloc(),*h=av_frame_alloc();
    SwsContext *c=sws_alloc_context();
    uint8_t *out=av_malloc(3110400+64),*u=av_malloc(960*540+64),*v=av_malloc(960*540+64);
    if(!s||!h||!c||!out||!u||!v)goto end;
    layout(s,3840,2160);layout(h,1920,1080);
    c->flags=SWS_AREA;c->threads=atoi(argv[1]);
    h->data[0]=out;h->data[1]=u;h->data[2]=v;
    h->linesize[0]=1920;h->linesize[1]=960;h->linesize[2]=960;
    h->buf[0]=av_buffer_create(out,3110400+64,no_free,NULL,0);
    h->buf[1]=av_buffer_create(u,960*540+64,no_free,NULL,0);
    h->buf[2]=av_buffer_create(v,960*540+64,no_free,NULL,0);
    if(!h->buf[0]||!h->buf[1]||!h->buf[2])goto end;
    int got;
    while((got=rvl_h264_next())>0){
        for(unsigned j=0;j<3;j++){
            s->data[j]=(uint8_t *)rvl_h264_plane(j);s->linesize[j]=(int)rvl_h264_stride(j);
        }
        s->buf[0]=av_buffer_create(s->data[0],4096*2160+2*2048*1080,no_free,NULL,AV_BUFFER_FLAG_READONLY);
        if(!s->buf[0])goto end;
        if(sws_scale_frame(c,h,s)<0||write_nv(h,1,out)<0)goto end;
        av_buffer_unref(&s->buf[0]);
    }
    if(got==0)rc=0;
end:
    av_frame_free(&s);av_frame_free(&h);sws_free_context(&c);av_free(out);av_free(u);av_free(v);
    rvl_h264_close();return rc;
}
