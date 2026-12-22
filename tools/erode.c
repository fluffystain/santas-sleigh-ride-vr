// Procedural alpine range: ridged noise + droplet erosion. usage: erode out.f32 N drops
#include <stdio.h>
#include <stdlib.h>
#include <math.h>
static float H2(int x,int y,int s){unsigned h=x*374761393u+y*668265263u+s*2147483647u;h=(h^(h>>13))*1274126177u;return ((h^(h>>16))&0xffffff)/16777215.f*2-1;}
static float N(float x,float y,int s){int i=floorf(x),j=floorf(y);float a=x-i,b=y-j;float u=a*a*a*(a*(a*6-15)+10),v=b*b*b*(b*(b*6-15)+10);
 #define G(p,q) (H2(p,q,s)*(x-(p))+H2(p,q,s+77)*(y-(q)))
 return ((G(i,j)*(1-u)+G(i+1,j)*u)*(1-v)+(G(i,j+1)*(1-u)+G(i+1,j+1)*u)*v)*1.4f;}
int main(int c,char**v){int n=atoi(v[2]);long D=atol(v[3]);float*h=malloc(4L*n*n);float C=n/2.f;
 for(int y=0;y<n;y++)for(int x=0;x<n;x++){float X=x*7.5f/n,Y=y*7.5f/n;X+=.35f*N(X*1.3f,Y*1.3f,5);Y+=.35f*N(X*1.3f+9,Y*1.3f,6);float a=1,f=1,s=0,w=1;
  for(int o=0;o<8;o++){float r=1-fabsf(N(X*f,Y*f,o*13+1));r*=r;r*=w;w=fminf(1,fmaxf(0,r*1.7f));s+=r*a;a*=.48f;f*=2.05f;}
  float d=hypotf(x-C,y-C)/C;float e=fmaxf(0,fminf(1,(d-.30f)/.30f));e=e*e*(3-2*e);h[y*n+x]=s*.55f*e*(.75f+.45f*N(X*.7f+3,Y*.7f,91));}
 srand(5);float*S=h;int R=2;
 for(long k=0;k<D;k++){float x=(rand()/(float)RAND_MAX)*(n-6)+2,y=(rand()/(float)RAND_MAX)*(n-6)+2,dx=0,dy=0,vv=1,w=1,s=0;
  for(int t=0;t<56;t++){int i=x,j=y;float u=x-i,q=y-j;float*p=S+j*n+i;float a=p[0],b=p[1],cc=p[n],d=p[n+1];float gx=(b-a)*(1-q)+(d-cc)*q,gy=(cc-a)*(1-u)+(d-b)*u,h0=a*(1-u)*(1-q)+b*u*(1-q)+cc*(1-u)*q+d*u*q;
   dx=dx*.08f-gx*.92f;dy=dy*.08f-gy*.92f;float l=hypotf(dx,dy);if(l<1e-9f)break;dx/=l;dy/=l;float nx=x+dx,ny=y+dy;if(nx<3||ny<3||nx>n-4||ny>n-4)break;int I=nx,J=ny;float U=nx-I,Q=ny-J;p=S+J*n+I;float h1=p[0]*(1-U)*(1-Q)+p[1]*U*(1-Q)+p[n]*(1-U)*Q+p[n+1]*U*Q,dh=h1-h0;
   float cap=fmaxf(-dh,.0004f)*vv*w*7;if(s>cap||dh>0){float dep=dh>0?fminf(dh,s):(s-cap)*.28f;s-=dep;S[j*n+i]+=dep*(1-u)*(1-q);S[j*n+i+1]+=dep*u*(1-q);S[(j+1)*n+i]+=dep*(1-u)*q;S[(j+1)*n+i+1]+=dep*u*q;}
   else{float er=fminf((cap-s)*.3f,-dh);float W=0;for(int b2=-R;b2<=R;b2++)for(int a2=-R;a2<=R;a2++)W+=fmaxf(0,R+.5f-hypotf(a2,b2));for(int b2=-R;b2<=R;b2++)for(int a2=-R;a2<=R;a2++){int xx=i+a2,yy=j+b2;if(xx>=0&&yy>=0&&xx<n&&yy<n)S[yy*n+xx]-=er*fmaxf(0,R+.5f-hypotf(a2,b2))/W;}s+=er;}
   vv=sqrtf(fmaxf(0,vv*vv-dh*4));w*=.985f;x=nx;y=ny;}}
 FILE*f=fopen(v[1],"wb");fwrite(h,4,(long)n*n,f);fclose(f);}
