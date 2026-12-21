// Private vectorization comparison. Independent C control, not Rattle or FFmpeg.
#include <stdint.h>
#include <stddef.h>
#include <stdlib.h>
extern int rvl_h264_open(void);
extern int rvl_h264_next(void);
extern void rvl_h264_close(void);
extern const uint8_t *rvl_h264_plane(uint32_t i);
extern size_t rvl_h264_stride(uint32_t i);
extern int rvl_h264_write(uint32_t fd,const uint8_t *p,size_t size);
static void luma(const uint8_t *restrict y,size_t ys,uint8_t *restrict z){
    for(size_t j=0;j<1080;j++){
        const uint8_t *a=y+2*j*ys,*b=a+ys;
        for(size_t x=0;x<1920;x++)
            z[j*1920+x]=(uint8_t)(((unsigned)a[2*x]+a[2*x+1]+b[2*x]+b[2*x+1]+2U)>>2);
    }
}
static inline unsigned first(const uint8_t *a){return (9362U*a[0]+7022U*a[1])>>7;}
static inline unsigned row(const uint8_t *a,size_t i){return (unsigned)a[i-1]+4U*a[i]+3U*a[i+1];}
static void chroma(const uint8_t *restrict u,const uint8_t *restrict v,size_t us,size_t vs,uint8_t *restrict z){
    for(size_t y=0;y<540;y++){
        const uint8_t *a=u+2*y*us,*b=a+us,*c=v+2*y*vs,*d=c+vs;
        uint8_t *q=z+1920*y;
        if(y==539){
            q[0]=(uint8_t)((first(a)+first(b)+128U)>>8);q[1]=(uint8_t)((first(c)+first(d)+128U)>>8);
            for(size_t x=1;x<960;x++){
                q[2*x]=(uint8_t)((row(a,2*x)+row(b,2*x)+8U)>>4);
                q[2*x+1]=(uint8_t)((row(c,2*x)+row(d,2*x)+8U)>>4);
            }
        }else{
            q[0]=(uint8_t)(((first(a)>>5)+(first(b)>>5)+4U)>>3);q[1]=(uint8_t)(((first(c)>>5)+(first(d)>>5)+4U)>>3);
            for(size_t x=1;x<960;x++){
                q[2*x]=(uint8_t)(((row(a,2*x)>>1)+(row(b,2*x)>>1)+4U)>>3);
                q[2*x+1]=(uint8_t)(((row(c,2*x)>>1)+(row(d,2*x)>>1)+4U)>>3);
            }
        }
    }
}
int main(void){
    enum{n=3110400};
    int rc=5;
    if(rvl_h264_open()!=0){rvl_h264_close();return 2;}
    uint8_t *p=malloc(n);if(!p)goto end;
    int a;
    while((a=rvl_h264_next())>0){
        const uint8_t *y=rvl_h264_plane(0),*u=rvl_h264_plane(1),*v=rvl_h264_plane(2);
        if(!y||!u||!v)goto end;
        luma(y,rvl_h264_stride(0),p);chroma(u,v,rvl_h264_stride(1),rvl_h264_stride(2),p+2073600);
        if(rvl_h264_write(1,p,n)<0)goto end;
    }
    if(!a)rc=0;
end:
    free(p);rvl_h264_close();return rc;
}
