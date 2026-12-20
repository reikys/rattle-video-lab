#include <stdio.h>
#include <stdint.h>
#include <stdlib.h>

enum { P0=3840*2160*3/2, P1=1920*1080*3/2, P2=960*540*3/2 };
static void reduce(const uint8_t *in,uint8_t *out,size_t w,size_t h){
    for(size_t y=0;y<h;y+=2)
        for(size_t x=0;x<w;x+=2){
            unsigned sum=(unsigned)in[y*w+x]+in[y*w+x+1]
                +in[(y+1)*w+x]+in[(y+1)*w+x+1];
            out[(y/2)*(w/2)+x/2]=(uint8_t)((sum+2)/4);
        }
}
static void frame(const uint8_t *in,uint8_t *out,size_t w,size_t h){
    size_t y=w*h;
    reduce(in,out,w,h);
    reduce(in+y,out+y/4,w/2,h/2);
    reduce(in+y+y/4,out+y/4+y/16,w/2,h/2);
}
int main(int argc,char **argv){
    if(argc!=4)return 2;
    FILE *f=fopen(argv[1],"rb"), *a=fopen(argv[2],"wbx"), *b=fopen(argv[3],"wbx");
    uint8_t *src=malloc(P0),*mid=malloc(P1),*dst=malloc(P2);
    if(!f || !a || !b || !src || !mid || !dst)return 3;
    size_t n; unsigned count=0;
    while((n=fread(src,1,P0,f))>0){
        if(n!=P0)return 4;
        frame(src,mid,3840,2160); frame(mid,dst,1920,1080);
        if(fwrite(mid,1,P1,a)!=P1 || fwrite(dst,1,P2,b)!=P2)return 5;
        count++;
    }
    if(ferror(f) || !count)return 6;
    if(fclose(f) || fclose(a) || fclose(b))return 7;
    free(src);free(mid);free(dst);
    return 0;
}
