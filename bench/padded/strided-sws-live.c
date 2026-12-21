// Independent control: same padded-file reader; FFmpeg libswscale + C packing.
#include <libavutil/frame.h>
#include <libavutil/buffer.h>
#include <libswscale/swscale.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <math.h>
#include <string.h>
extern int rvl_h264_open(void);
extern int rvl_h264_next(void);
extern void rvl_h264_close(void);
extern const uint8_t *rvl_h264_plane(uint32_t i);
extern size_t rvl_h264_stride(uint32_t i);
extern int rvl_h264_write(uint32_t fd,const uint8_t *p,size_t size);
static void no_free(void *opaque,uint8_t *p){(void)opaque;(void)p;}
static void layout(AVFrame *f,int w,int h){
    f->format=AV_PIX_FMT_YUV420P;f->width=w;f->height=h;f->chroma_location=AVCHROMA_LOC_CENTER;
    f->color_range=AVCOL_RANGE_MPEG;
}
static uint8_t gamma08[256];
static int write_nv(const AVFrame *f,int fd,uint8_t *dst){
    int w=f->width,h=f->height;
    for(int y=0;y<h;y++){
        const uint8_t *s=f->data[0]+(size_t)y*(size_t)f->linesize[0];
        for(int i=0;i<w;i++)dst[(size_t)y*(size_t)w+i]=gamma08[s[i]];
    }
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
    if(argc!=2 || (strcmp(argv[1],"1")&&strcmp(argv[1],"4")))return 2;
    int rc=5;
    if(rvl_h264_open()!=0){rvl_h264_close();return 2;}
    AVFrame *s=av_frame_alloc(),*h=av_frame_alloc(),*q=av_frame_alloc();
    SwsContext *c=sws_alloc_context(),*d=sws_alloc_context();
    uint8_t *out=malloc(3110400);
    if(!s||!h||!q||!c||!d||!out)goto end;
    layout(s,3840,2160);layout(h,1920,1080);layout(q,960,540);
    c->flags=d->flags=SWS_AREA;c->threads=d->threads=atoi(argv[1]);
    if(av_frame_get_buffer(h,64)<0||av_frame_get_buffer(q,64)<0)goto end;
    for(int k=0;k<256;k++)gamma08[k]=(uint8_t)floor(255.0*pow(k/255.0,0.8)+0.5);
    int got;
    while((got=rvl_h264_next())>0){
        for(unsigned j=0;j<3;j++){
            s->data[j]=(uint8_t *)rvl_h264_plane(j);s->linesize[j]=(int)rvl_h264_stride(j);
        }
        s->buf[0]=av_buffer_create(s->data[0],4096*2160+2*2048*1080,no_free,NULL,AV_BUFFER_FLAG_READONLY);
        if(!s->buf[0])goto end;
        if(sws_scale_frame(c,h,s)<0||sws_scale_frame(d,q,h)<0||write_nv(h,1,out)<0||write_nv(q,4,out)<0)goto end;
        av_buffer_unref(&s->buf[0]);
    }
    if(got==0)rc=0;
end:
    free(out);av_frame_free(&s);av_frame_free(&h);av_frame_free(&q);sws_free_context(&c);sws_free_context(&d);
    rvl_h264_close();return rc;
}
