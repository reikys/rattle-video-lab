/* Independent full-plane reference: round after each individual pass. */
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
static void down(const unsigned char *s,unsigned char *o,size_t w,size_t h) {
 for (size_t y=0;y<h/2;y++)
  for (size_t x=0;x<w/2;x++) {
   size_t i=2*y*w+2*x;
   o[y*(w/2)+x]=(unsigned char)((s[i]+s[i+1]+s[i+w]+s[i+w+1]+2)/4);
  }
}
static int emit(FILE *h, FILE *q, unsigned char *s, unsigned char *half, unsigned char *quarter,size_t w,size_t n) {
 size_t m=w*n/4,k=m/4;
 down(s,half,w,n); down(half,quarter,w/2,n/2);
 return fwrite(half,1,m,h)==m && fwrite(quarter,1,k,q)==k;
}
int main(int argc,char **argv){
 if (argc!=4) return 2;
 FILE *f=fopen(argv[1],"rb"),*h=fopen(argv[2],"wb"),*q=fopen(argv[3],"wb");
 const size_t y=3840u*2160u,c=y/4,n=y+2*c;
 unsigned char *s=malloc(n), *a=malloc(y/4), *b=malloc(y/16);
 if (!f||!h||!q||!s||!a||!b) return 3;
 size_t k; while ((k=fread(s,1,n,f))) {
   if (k!=n) return 4;
   if (!emit(h,q,s,a,b,3840,2160)||!emit(h,q,s+y,a,b,1920,1080)||!emit(h,q,s+y+c,a,b,1920,1080)) return 5;
 }
 if(ferror(f))return 6;
 int result=fclose(f)|fclose(h)|fclose(q);free(s);free(a);free(b);
 return result ? 7 : 0;
}
