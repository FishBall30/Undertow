// Negative / 1991. The whole image is synthesized in 3-D.
// runtime compiled without CUDA SDK headers
#define D __device__ __forceinline__
#define K extern "C" __global__
#define ID (blockIdx.x*blockDim.x+threadIdx.x)
#define PI 3.14159265f
#define H 2.78f
typedef unsigned int U;
typedef unsigned char byte;
typedef float3 V;
typedef float4 Q;
D V v(float x,float y,float z){return make_float3(x,y,z);}
D V gray(float x){return v(x,x,x);}
D V rgb(Q a){return v(a.x,a.y,a.z);}
D Q q(V a,float w=0){return make_float4(a.x,a.y,a.z,w);}
D V operator+(V a,V b){return v(a.x+b.x,a.y+b.y,a.z+b.z);}
D V operator-(V a,V b){return v(a.x-b.x,a.y-b.y,a.z-b.z);}
D V operator-(V a){return gray(0)-a;}
D V operator*(V a,V b){return v(a.x*b.x,a.y*b.y,a.z*b.z);}
D V operator*(V a,float b){return v(a.x*b,a.y*b,a.z*b);}
D V operator*(float b,V a){return a*b;}
D V operator/(V a,float b){return a*(1.f/b);}
D float dot(V a,V b){return a.x*b.x+a.y*b.y+a.z*b.z;}
D V cross(V a,V b){return v(a.y*b.z-a.z*b.y,a.z*b.x-a.x*b.z,a.x*b.y-a.y*b.x);}
D float len(V a){return sqrtf(dot(a,a));}
D V norm(V a){return a*rsqrtf(fmaxf(.00000001f,dot(a,a)));}
D V low(V a,V b){return v(fminf(a.x,b.x),fminf(a.y,b.y),fminf(a.z,b.z));}
D V high(V a,V b){return v(fmaxf(a.x,b.x),fmaxf(a.y,b.y),fmaxf(a.z,b.z));}
D V inv(V a){return v(1.f/(a.x+1e-18f),1.f/(a.y+1e-18f),1.f/(a.z+1e-18f));}
D float mn(V a){return fminf(fminf(a.x,a.y),a.z);}
D float mx(V a){return fmaxf(fmaxf(a.x,a.y),a.z);}
D float sat(float x){return fminf(1.f,fmaxf(0.f,x));}
D float fract(float x){return x-floorf(x);}
D float mix(float a,float b,float x){return a+(b-a)*x;}
D V mix(V a,V b,float x){return a+(b-a)*x;}
D float sm(float a,float b,float x){x=sat((x-a)/(b-a));return x*x*(3.f-2.f*x);}
D float luma(V a){return dot(a,v(.299f,.587f,.114f));}
D U hash(U u){u ^=u>>16;u*=0x7feb352du;u^=u>>15;u*=0x846ca68bu;u^=u>>16;return u;}
D float randf(U x){return (float)(hash(x)>>8)*5.96046448e-8f;}
D float rand2(int x,int y){return randf(U(x)*1597334677u+U(y)*3812015801u);}
D float rnd(U &s){s+=0x9e3779b9u;return randf(s);}
D float noise(float x,float y){
    int i=floorf(x),j=floorf(y);x-=i;y-=j;
    x=x*x*(3-2*x);y=y*y*(3-2*y);
    return mix(mix(rand2(i,j),rand2(i+1,j),x),mix(rand2(i,j+1),rand2(i+1,j+1),x),y);
}
D float fb(float x,float y){
    return .5f*noise(x,y)+.28f*noise(x*2.08f+19,y*2.08f)+.14f*noise(x*4.3f,y*4.3f)+.08f*noise(x*9.3f,y*9.3f);
}
struct Node{Q a,b,c,x,y,z;};
struct Face{Q p,n,u,w;};
struct Lamp{Q p,e;};
struct Hit{float d; int id,mat,side;V n,local;};
D V local(Node t,V a){return v(dot(rgb(t.x),a),dot(rgb(t.y),a),dot(rgb(t.z),a));}
D V globalv(Node t,V a){return rgb(t.x)*a.x+rgb(t.y)*a.y+rgb(t.z)*a.z;}
D V size(Node t){return v(t.x.w,t.y.w,t.z.w);}
D V axis(Node t,int i){return i==0?rgb(t.x):i==1?rgb(t.y):rgb(t.z);}
D int maxax(V a){return a.x>=a.y&&a.x>=a.z?0:(a.y>a.z?1:2);}
D float val(V a,int i){return i==0?a.x:i==1?a.y:a.z;}
template<bool shadow> __device__ Hit trace(const Node *o,V ro,V rd,float far){
    Hit hit;hit.d=far;hit.mat=0;hit.id=-1;
    V ri=inv(rd);
    int end=(int)o[0].a.w;
    for(int i=0;i<end;){
        Q a=o[i].a,b=o[i].b;
        V t0=(rgb(a)-ro)*ri,t1=(rgb(b)-ro)*ri;
        V near=low(t0,t1);
        float dt=mx(near);
        if(dt>=hit.d||mn(high(t0,t1))<fmaxf(.00012f,dt)){i=int(a.w);continue;}
        if(b.w==0){++i;continue;}
        int m=int(b.w);
        Node r=o[i];V p=ro-rgb(r.c),d=rd;
        int side=0;V n=gray(0);
        if(m<=3){
            int k=maxax(near);
            dt+=.0002f/fmaxf(.0001f,fabsf(val(rd,k)));
            side=2*k+(val(rd,k)>0);
            n=axis(r,k)*(side%2?-1.f:1.f);
        }else{
            p=local(r,p);d=local(r,rd);
            V h=size(r);
            if(m==7||m==8||m>=20){
                // finite tubes, with spherical ends for the articulated figure
                float aa=fmaxf(1e-9f,d.x*d.x+d.y*d.y),bb=p.x*d.x+p.y*d.y,cc=p.x*p.x+p.y*p.y-h.x*h.x;
                float det=bb*bb-aa*cc;
                if(det<0){++i;continue;}
                dt=(-bb-sqrtf(det))/aa;
                V s=p+d*dt;
                float sh=m>=20?fmaxf(0,h.z-h.x):h.z;
                if(fabsf(s.z)>sh && m>=20){
                    float z=copysignf(sh,s.z);
                    V dif=p-v(0,0,z);
                    float b1=dot(dif,d);
                    det=b1*b1-dot(dif,dif)+h.x*h.x;
                    if(det<0){++i;continue;}
                    dt=-b1-sqrtf(det);
                    n=globalv(r,norm(dif+d*dt));
                }else if(fabsf(s.z)>sh){
                    float z=copysignf(sh,s.z);
                    dt=(z-p.z)/(d.z+1e-18f);
                    s=p+d*dt;
                    if(s.x*s.x+s.y*s.y>h.x*h.x){++i;continue;}
                    n=rgb(r.z)*copysignf(1.f,z);
                }else n=globalv(r,norm(v(s.x,s.y,0)));
            }else{
                V iv=inv(d);
                t0=(-h-p)*iv;t1=(h-p)*iv;
                near=low(t0,t1);dt=mx(near);
                if(mn(high(t0,t1))<dt){++i;continue;}
                int k=maxax(near);side=2*k+(val(d,k)>0);
                n=axis(r,k)*(side%2?-1.f:1.f);
            }
        }
        if(dt<hit.d&&dt>.0001f){
            hit.d=dt;hit.id=i;hit.mat=m;hit.side=side;hit.n=n;hit.local=p+d*dt;
            if(shadow)return hit;
        }
        ++i;
    }
    return hit;
}
D V readMap(const Face *faces,const Q *tex,int face,V point){
    Face f=faces[face];
    V dp=point-rgb(f.p),u=rgb(f.u),w=rgb(f.w);
    if(f.p.w<0)return gray(.045f);
    int width=f.u.w,h=f.w.w;
    float x=fminf(width-1.0001f,fmaxf(0,dot(dp,u)/dot(u,u)));
    float y=fminf(h-1.0001f,fmaxf(0,dot(dp,w)/dot(w,w)));
    int i=x,j=y;
    tex+=int(f.p.w)+i+j*width;
    return mix(mix(rgb(tex[0]),rgb(tex[1]),x-i),mix(rgb(tex[width]),rgb(tex[width+1]),x-i),y-j);
}
D const Lamp* vicinity(const Lamp*l,V p){return l+20*( (int)floorf(p.x/2.4f)+28+64*((int)floorf(p.y/2.4f)+32));}
D V direct(const Node *o,const Lamp *lamps,V p,V n,int steps,int lights,U &s){
    V sum=gray(0);
    const Lamp*l=vicinity(lamps,p);
    for(int i=0;i<lights;++i){
        V d=rgb(l[i].p)-p;
        float r=dot(d,d);
        if(r>(l[i].p.w>2?990:265)||d.z<.001f||dot(n,d)<-.68f)continue;
        bool bath=l[i].p.w>0;
        int count=bath&&l[i].p.w>2.f?steps*2:(r>37?max(1,steps/4):r>17?max(1,steps/2):steps);
        float a=rnd(s),b=rnd(s),light=0;
        for(int j=0;j<count;++j){
            V dl=d+v((fract(a+j*.7548777f)-.5f)*(bath?l[i].p.w:.534f),(fract(b+j*.56984029f)-.5f)*(bath?l[i].e.w:1.132f),0);
            float m=dot(n,dl);
            if(m<=0)continue;
            float rs=dot(dl,dl),rlen=rsqrtf(rs);
            if(trace<true>(o,p,dl*rlen,rs*rlen-.005f).id<0)light+=m*dl.z/(rs*rs+.003f);
        }
        sum=sum+rgb(l[i].e)*(light*6.85f/count);
    }
    return sum;
}
D void surface(Face f,int k,V &p,V &n){
    int w=f.u.w,h=f.w.w;
    int idx=k-int(f.p.w);
    float u=idx%w,y=idx/w;
    p=rgb(f.p)+rgb(f.u)*fminf(w-1.027f,fmaxf(.027f,u))+rgb(f.w)*fminf(h-1.027f,fmaxf(.027f,y));
    n=rgb(f.n);
    p=p+n*.001f;
}
K void irradiance(int first,int last,const int *ids,const Face*faces,const Node*o,const Lamp*l,Q *out,int steps,int bath){
    int k=ID+first;if(k>=last)return;
    Face f=faces[ids[k]];V p,n;
    surface(f,k,p,n);
    U s=hash(k+1432u);
    V c=n.z<-.99f?gray(0):direct(o,l,p,n,steps,20,s);
    if(bath && n.z>-.9f && p.z<11.19f){
        // Windowed daylight: many samples of an extended source through the actual apertures.
        float sun=0;
        for(int i=0;i<steps;i++){
            V d=norm(v(.461f+.053f*(rnd(s)-.5f),.24f+.053f*(rnd(s)-.5f),1));
            Hit h=trace<false>(o,p,d,31);
            if(h.mat==15||h.mat==16)sun+=sat(dot(n,d));
        }
        c=c+v(1.98f,1.81f,1.51f)*(sun/steps);
    }
    out[k]=q(c);
}
K void bounce(int first,int last,const int*ids,const Face*faces,const Node*o,const Q *prev,const Q *base,Q *out,int steps,int pass,int bath){
    int k=ID+first;if(k>=last)return;
    Face f=faces[ids[k]];V p,n;
    surface(f,k,p,n);
    U s=hash(k+pass*21923);
    V u=norm(cross(n,fabsf(n.z)>.9f?v(0,1,0):v(0,0,1))),w=cross(n,u);
    float a=rnd(s),b=rnd(s);
    V c=gray(0);float ao=0;
    for(int i=0;i<steps;i++){
        float r=fract(a+(float)i/steps),phi=(b+i*.61803399f)*6.2831853f;
        V dir=n*sqrtf(1-r)+(u*cosf(phi)+w*sinf(phi))*sqrtf(r);
        Hit h=trace<false>(o,p,dir,42.f);
        if(h.id<0)continue;
        ao+=sat(1.f-2.7f*h.d);
        if(h.mat<=3){
            V alb=h.mat==1?v(.66f,.536f,.276f):h.mat==2?v(.305f,.237f,.141f):v(.74f,.723f,.65f);
            V pt=p+dir*h.d;
            V col=readMap(faces,prev,int(o[h.id].c.w)+h.side,pt);
            if(bath)alb=pt.z<0?v(.19f,.49f,.56f):v(.63f,.707f,.724f);
            else if(h.mat==1&&pt.z<.095f)alb=alb*.23f;
            c=c+low(col,gray(2.65f))*alb;
        }
    }
    float occ=1.f-.82f*ao/steps;
    out[k]=q((rgb(base[k])+c*(.92f/steps)+v(.0038f,.0036f,.0029f))*occ,occ);
}
K void smoothBake(int first,int last,const int* ids,const Face*faces,const Node*o,const Q*src,Q*dest){
    int k=ID+first;if(k>=last)return;
    Face f=faces[ids[k]];int i=k-int(f.p.w),w=f.u.w,h=f.w.w;
    int x=i%w,y=i/w;
    V a=gray(0);float sum=0,center=luma(rgb(src[k]));
    for(int u=-2;u<=2;u++)for(int v0=-2;v0<=2;v0++){
        if(x+u<0||x+u>=w||y+v0<0||y+v0>=h)continue;
        V b=rgb(src[k+u+w*v0]);
        float diff=fabsf(luma(b)-center)/(.039f+center);
        float weight=expf(-.51f*(u*u+v0*v0)-.61f*diff*diff);
        a=a+b*weight;sum+=weight;
    }
    dest[k]=q(a/sum);
}
// SURFACES
D float rpt(float x){return fabsf(fract(x+.5f)-.5f);}
D float band(float x,float w,float aa){return sm(w+aa,w-aa,fabsf(x));}
D float dirt(float x,float y){return fb(1.4f*x,1.4f*y)*.47f+.34f*fb(5.5f*x,5.5f*y)+.19f*fb(24*x,24*y);}
D V paper(V p,V n,V light,float dx){
    float top=p.y<-5.75f?9.15f:H;float u=(n.x!=0?p.y:p.x),z=p.z;
    float detail=sat(.011f/dx);
    float a=noise(2.4f*u,2.4f*z),b=noise(18.4f*u,18.4f*z);
    float w=dirt(.9f*u,.83f*z);
    float fiber=noise(u*397,z*143),fiber2=noise(u*151,z*360);
    float strip=floorf((u+.093f)/.536f),offset=randf((int)strip);
    float s=rpt((u+.093f)/.536f)*.536f;
    float seam=band(s,.00095f,dx)*detail;
    float crease=expf(-210*s);
    // worn ink on embossed, double-chevron wallpaper
    float x=u+.00165f*(b-.5f)+.0028f*(a-.5f);
    float y=z+.001f*b+.023f*floorf(offset*1.09f)+.002f*(fiber-.5f);
    float col=rpt((x+.093f)/.089333333f);
    float phase=fract(y/.102f+col*.74f);
    float aa=fminf(.35f,dx*10.5f);
    float motif=(band(phase-.46f,.081f,aa)+.63f*band(phase-.625f,.031f,aa))*sm(.0f,.062f,col)*sm(.51f,.411f,col);
    motif+=.85f*band(col,.021f,aa*.57f)*band(phase-.245f,.17f,aa);
    float ink=mix(.175f,motif,sat(.023f/dx));
    float age=sat((.48f-w)*2.7f);
    float lum=(.915f+.16f*w+.066f*(offset-.5f)+.072f*(b-.5f)+.094f*(fiber+fiber2-1)*detail);
    lum*=1.f-.25f*seam-.056f*crease;
    V mat=mix(v(.72f,.616f,.224f),v(.497f,.376f,.135f),ink*(.66f+.36f*b));
    float drip=fb(39*u,1.9f*z);
    float mildew=sm(.616f,.73f,.6f*drip+.4f*fb(u*12,z*11))*sm(.51f,.08f,z);
    float water=sm(.61f,.69f,noise(u*1.38f+.06f*b,z*1.39f)*.58f+noise(u*6,z*6)*.25f+.17f*b)*sm(.65f,.1f,z);
    lum*=1-.31f*water-.43f*mildew-.27f*age*age-.25f*expf(-8*z)-.1f*expf(-22*(top-z));
    mat=mat*lum;
    // painted rubber cove, metal ceiling track and a shadow line
    float ff=sm(.108f+dx,.108f-dx,z);
    V trim=v(.18f,.132f,.059f)*(.76f+.42f*w+.12f*fiber+1.02f*band(z-.102f,.0027f,dx)-.54f*band(z-.093f,.003f,dx));
    mat=mix(mat,trim,ff);
    mat=mat*(1.f-.49f*band(z-.111f,.0021f,dx)-.55f*sm(.032f,.0f,z));
    if(z>top-.045f)mat=mix(mat,v(.22f,.20f,.153f),sm(top-.032f-dx,top-.032f+dx,z))* (1.f-.48f*band(z-top+.031f,.002f,dx));
    return mat*light;
}
D V carpet(V p,V light,float dx,V dir){
    float x=p.x,y=p.y;
    float a=fb(x*.847f,y*.847f),b=fb(x*4.5f,y*4.5f),c=fb(x*19.4f,y*19.4f);
    float patches=dirt(x,y),thread=noise(381*x,392*y);
    float fibre=noise(235*x+1.6f*thread,178*y);
    float pit=fb(11*x+12,11*y+7);
    float wet=sm(.586f,.69f,.51f*a+.26f*b+.17f*c+.06f*pit);
    float stain=sm(.66f,.684f,.63f*b+.22f*c+.15f*patches);
    float pile=(thread-.5f)*.68f+(fibre-.5f)*.77f;
    float dust=sm(.7f,.89f,noise(x*60,y*54));
    float curl=sin(5.3f*x+2.8f*y+3.2f*a+.57f*b);
    float ridge=expf(-76*curl*curl)*sm(.45f,.68f,patches);
    float lum=.97f+.67f*ridge*curl*9.f+.27f*(a-.5f)+.37f*(b-.5f)+.41f*(c-.5f)+.43f*(patches-.5f)+.32f*(pit-.5f);
    lum+=pile*sat(.0047f/dx);
    float seam=fminf(rpt(x/1.22f),rpt(y/1.22f));
    lum*=1.f-.104f*band(seam,.0012f,dx)-.35f*stain-.48f*wet-.13f*dust;
    V mat=v(.297f,.239f,.139f)*lum;
    float sheen=powf(sat(1.f+dir.z),3.6f)*sm(.497f,.64f,patches+.08f*(thread-.5f));
    return mat*light+light*sheen*(.26f+.29f*wet)+light*(.043f*powf(1.f+dir.z,4.f)*(.5f+c));
}
D V ceiling(V p,V L,const Q*tiles,float dx){
    float x=p.x/.61f+.5f,y=p.y/.61f;
    int i=floorf(x),j=floorf(y);
    x=fract(x);y=fract(y);
    Q tile=tiles[(j+128)*192+i+96];
    if(tile.w==0){
        Q lowtile=tiles[(j+127)*192+i+96];
        if(lowtile.w>0){tile=lowtile;y+=1.f;}
    }
    float a=noise(p.x*137.f,p.y*149.f),b=fb(p.x*3.5f,p.y*3.5f);
    float k=noise(p.x*37.f,p.y*48.f);
    float pitch=.61f;
    float ey=tile.w>0?2:1;
    float u=fminf(x,1-x)*pitch,w=fminf(y,ey-y)*pitch;
    float edge=fminf(u,w);
    float shade=.965f+.153f*(rand2(i,j)-.5f)+.127f*(b-.5f)-.225f*sm(.74f,.91f,a)*sat(.005f/dx)+.132f*(k-.5f);
    float water=sm(.661f,.684f,.58f*b+.37f*noise(p.x*1.52f,p.y*1.52f)+.05f*a);
    V mat=mix(v(.78f,.756f,.688f),v(.489f,.355f,.173f),water)*shade;
    mat=mat*(1.f-.21f*expf(-67.f*edge));
    V base=L*mat;
    float rim=band(edge,.0124f,dx);
    base=mix(base,L*v(.427f,.411f,.364f),rim);
    base=base*(1.f-.74f*band(edge-.013f,.0027f,dx));
    if(tile.w<0){
        float reg=sm(.038f-dx,.038f+dx,edge);
        float bars=band(rpt(29.f*y),.112f,dx*30);
        base=mix(base,L*gray(.123f+.58f*bars+.25f*band(x-.5f,.012f,dx)),reg);
    }else if(tile.w>0){
        V lamp=rgb(tile);
        float tubes=.7f+.3f*cosf((x-.5f)*18.85f);
        float pat=.97f+.117f*(a-.5f)-.16f*band(rpt(29.f*y),.054f,dx*30);
        V on=lamp*v(1.f,1.029f,1.23f)*((9.5f+6.1f*tubes)*pat*sm(.018f,.15f,w));
        V off=L*v(.40f,.37f,.30f)*(.68f+.56f*tubes)*pat;
        V frame=L*gray(.61f)+lamp*.33f;
        frame=frame*(1-.8f*band(edge-.035f,.004f,dx));
        frame=mix(frame,on+off,sm(.039f-dx,.039f+dx,edge));
        base=mix(base,frame,sm(.009f-dx,.009f+dx,edge));
    }
    return base;
}
D float failure(float t){return 1.f-.84f*(sm(40,40.06f,t)*sm(40.26f,40.19f,t)+sm(47.11f,47.145f,t)*sm(47.29f,47.25f,t));}
D float relay(float t,float a,float b){
    return sm(a,a+.032f,t)*sm(b,b-.042f,t);
}
D float flicker(V p,float t){
 float z=failure(t);
 if(t>12&&t<22.8f){
    float stage=sm(9.34f,6.32f,p.y);
    float cut=12.55f+.0628f*(6.32f-p.y);
    z*=1-(.967f-.045f*sm(13.02f,14.75f,t))*sm(cut-.16f,cut+.16f,t)*sm(18.23f,18.13f,t)*stage;
    if(t>18.11f){
      float u=t+.080f*sin(.65f*p.y+.22f*p.x);
      float dip=relay(u,18.27f,18.39f)+relay(u,18.64f,18.83f)+relay(u,19.16f,19.44f)
               +relay(u,19.87f,20.03f)+relay(u,20.55f,20.89f)+relay(u,21.54f,21.74f)+relay(u,22.17f,22.33f);
      float weak=.27f*noise(12.5f*t,p.y*.28f+.1f*p.x);
      z*=1.f-sm(18.1f,18.17f,t)*sm(22.79f,22.34f,t)*sm(-10,-5,p.y)*mix(weak,.925f,dip);
    }
 }
 if(t>54.61f){
    float fail=54.71f+.058f*(p.y-33.f);
    z*=1-.937f*sm(fail-.102f,fail+.13f,t)*sm(43.81f,39.34f,p.y);
    // A failing ballast briefly strikes twice in the corridor behind the figure.
    z+=sm(43.f,39.8f,p.y)*(.24f*relay(t,55.77f,55.99f)+.43f*relay(t,57.33f,57.75f));
    z*=1-.58f*sm(57.76f,57.97f,t);
 }
 return z*(.984f+.024f*sinpif(99.76f*t+noise(.8f*p.x,.8f*p.y)));
}
// Project the moving subjects into the diffuse field of the nearest fixtures.
D float cast(V p,V light,V point,float r0,float spread){
    V u=point-p,d=light-p;
    float z=dot(u,d)/dot(d,d);
    if(z<.016f||z>.965f)return 0;
    float r=len(u-d*z);
    return sm(r0+spread*z,fmaxf(.0f,r0-.51f*spread*z),r)*r0/(r0+.38f*spread*z);
}
D float obscured(const Lamp*ls,V p,V n,V head,V ep){
    float w=0,sum=.061f;
    const Lamp*l=vicinity(ls,p);
    for(int j=0;j<4;j++){
        V lp=rgb(l[j].p),dp=lp-p;
        float invr=1.f/(dot(dp,dp)+.08f);
        float weight=invr*invr*dp.z*fmaxf(0,dot(dp,n))*l[j].e.x;
        if(weight<=0)continue;
        float op=cast(p,lp,head,.161f,.469f);
        op=fmaxf(op,cast(p,lp,head-v(0,0,.342f),.248f,.48f));
        op=fmaxf(op,cast(p,lp,head-v(0,0,.701f),.191f,.52f));
        if(ep.z>0){
            op=fmaxf(op,cast(p,lp,ep+v(0,.27f,.873f),.175f,.39f));
            op=fmaxf(op,cast(p,lp,ep+v(0,0,.39f),.203f,.41f));
            op=fmaxf(op,cast(p,lp,ep+v(0,-.1f,-.153f),.154f,.43f));
        }
        sum+=weight;w+=op*weight;
    }
    return 1.f-.81f*w/sum;
}
D V surfaceColor(const Node *o,const Face *f,const Lamp *ls,const Q *tiles,const Q *map,Hit h,V origin,V rd,float dx,float t,U &seed,V ep){
    V p=origin+rd*h.d,n=h.n;
    if(!h.mat)return gray(.002f);
    int m=h.mat;
    Node obj=o[h.id];
    V point=p+n*.0013f;
    float cosine=fmaxf(.072f,fabsf(dot(rd,n)));
    dx=dx*(.43f+.57f/cosine);
    V col,light;
    if(m<4){
        light=readMap(f,map,int(obj.c.w)+h.side,p);
        if(m==1)col=paper(p,n,light,dx);
        if(m==2)col=carpet(p,light,dx,rd);
        if(m==3)col=ceiling(p,light,tiles,dx);
    }else{
        V objp=h.local;
        V alb=v(.048f,.044f,.037f);
        float spec=.06f;
        if(m==6){alb=v(.079f,.103f,.089f)*(.79f+.38f*noise(objp.x*348,(objp.y+objp.z)*359));}
        if(m==8||m==5){alb=gray(.21f);spec=1.5f;}
        if(m==9){alb=v(.397f,.376f,.316f);spec=.26f;}
        if(m==10){
            alb=v(.783f,.803f,.771f);
            if(fabsf(objp.x)<.078f&&fabsf(objp.y)<.111f&&rpt(objp.y*137)<.132f&&noise(objp.x*37,objp.y*125)<.56f)alb=alb*.43f;
        }
        if(m==11){alb=v(.363f,.247f,.135f)*(.86f+.2f*noise(214*objp.x,10*objp.z));}
        if(m==12){alb=v(.59f,.547f,.425f);}
        if(m==13){
            alb=v(.62f,.58f,.437f);
            float u=fabsf(objp.x),w=fabsf(objp.z)-.029f;
            float rad=sqrtf(u*u+w*w);
            alb=alb*(1.f-.58f*band(rad-.021f,.0011f,dx)-.89f*band(u-.007f,.0018f,dx)*band(w,.005f,dx));
            if((w-.013f)*(w-.013f)+u*u<.000014f)alb=alb*.05f;
            if(fabsf(objp.z)<.0028f&&u<.0028f)alb=alb*.25f;
        }
        V D0=direct(o,ls,point,n,2,7,seed);
        V amb=readMap(f,map,4,p)*v(.176f,.137f,.094f)+v(.034f,.028f,.016f);
        light=D0+amb*(n.z>.75f?1.7f:1.f);
        col=light*alb;
        V refl=rd-n*(2*dot(rd,n));
        const Lamp*l=vicinity(ls,p);
        for(int j=0;j<4;++j)col=col+rgb(l[j].e)*spec*powf(sat(dot(refl,norm(rgb(l[j].p)-p))),54.f)*.33f;
    }
    // Contact occlusion at the cuts through the plaster and ceiling tiles.
    if(m>3 && m<13){
        float gap=H-p.z;
        if(fabsf(p.x-7.63f)<.97f && p.y<34.83f && p.y>33.52f)gap=fminf(gap,p.y-33.53f);
        if(fabsf(p.x-5.38f)<.78f && p.y>36.39f && p.y<37.641f)gap=fminf(gap,37.64f-p.y);
        gap=fmaxf(0.f,gap);
        col=col*(1.f-.48f*expf(-32.f*gap)-.13f*expf(-9.f*gap));
    }
    // the moving occlusion on the carpet is projected from the figure's waist
    if(m==2 && ep.z>0){
        V a=p-ep;
        float r2=a.x*a.x+a.y*a.y;
        col=col*(1-.56f*expf(-1.18f*r2)-.18f*expf(-7.f*r2));
    }
    if(m<3 && (h.d<5.f || (ep.z>0&&len(p-ep)<4.f))){
        col=col*obscured(ls,p,n,origin-rd*.163f+v(0,0,.069f),ep);
    }
    if(m==14)return v(.64f,1.46f,1.92f)*(t>31.f&&t<36&&origin.y>-10.5f?.025f+.975f*sm(33.18f,32.48f,t):t>=36.f&&t<55.f&&origin.y>0?.007f:1.f)*(2.5f+1.34f*noise(p.x*5,p.z*3));
    if(m==15)return v(.151f,.269f,.322f)*(.26f+1.22f*sm(-26.63f,-29.56f,p.y))*(1-.49f*band(rpt(p.z*6.4f),.019f,dx));
    if(p.y<-5.8f){
        float a=sm(-5.8f,-11.f,p.y);
        float pool=sm(.3f,.72f,noise(.112f*p.x,.094f*p.y));
        float dim=.117f+.39f*pool+.11f*sm(-57,-24,p.y);
        if(m==1)dim*=.66f+.25f*sm(0,8,p.z);
        if(m==2){
            float u=rpt(p.x/7.32f+.5f),w=rpt((p.y+29.89f)/7.32f);
            dim*=1-.69f*expf(-14.f*(u*u+w*w));
        }
        if(m==3 && luma(col)>.85f)dim=.65f;
        col=col*mix(1.f,dim,a);
    }
    // Dim the fluorescent glass itself more than the ambient light from side rooms.
    if(t>12.6f && t<18.2f && m==3)
        col=col*(1.f-.97f*sm(12.7f,13.35f,t)*sm(18.17f,18.08f,t)*sm(9.34f,6.32f,p.y)*sm(.6f,1.23f,luma(col)));
    if(m==2||m==9){
        float e=expf(-.58f*fabsf(p.y+26.7f)-.77f*p.x*p.x);
        col=col+v(.086f,.228f,.32f)*e*(.95f+.37f*noise(22*p.x,22*p.y));
    }
    return col*flicker(p,t);
}

// Camera / physical shutter
struct Eye{Q p,d,r,u;};
D V phantom(Hit h,V p,V rd,const Lamp*l,float t){
    V n=h.n;
    float noiseval=noise(112.f*p.z,163.f*(p.x+p.y));
    V c=v(.0026f,.0022f,.0019f)*(.56f+.78f*noiseval);
    float fres=powf(1.f-sat(-dot(n,rd)),4.f);
    const Lamp* ls=vicinity(l,p);
    for(int j=0;j<6;j++){
        V a=rgb(ls[j].p)-p;
        float d2=dot(a,a);
        float nd=sat(dot(n,norm(a)));
        float spec=sat(dot(norm(a)-rd,n)/len(norm(a)-rd));
        float wet=powf(spec,26.f)*(.123f+.271f*fres);
        c=c+rgb(ls[j].e)*((nd*.006f+wet)*(h.mat==20?.67f:1.42f)/(1.f+.58f*d2))*(.45f+.91f*noiseval);
    }
    return c*flicker(p,t);
}
// Suspended droplets in advecting world-space layers. Occluded by first hit.
D float motes(V o,V d,float dist,float t){
    if(fabsf(d.y)<.12f)return 0;
    float a=0.f;
    o=o+v(.024f*t,.018f*t,.061f*t);
    int base=int(floorf(o.y*1.92f));
    for(int k=0;k<9;++k){
        int j=base+(d.y<0?-k:k+1);
        float r=(j*.5208333f-o.y)/d.y;
        if(r>dist||r>5.7f)break;
        V p=o+d*r;
        float u=p.x+.061f*sin(.92f*t+3.4f*j),w=p.z;
        U id=hash(U(j)*149791u+U(int(floorf(u)))*514313u+U(int(floorf(w)))*65111u);
        float x=fract(u)-.03f-.94f*randf(id),z=fract(w)-.03f-.94f*randf(id+43);
        float rad=.0026f+.0041f*randf(id+9)+.003f*sm(1,.31f,r);
        float q=(x*x+z*z)/(rad*rad);
        a+=sat(1.f-q)*sm(.13f,1.f,r)*sm(5.7f,1.8f,r)*(.06f+.175f*randf(id+71));
    }
    return a*sm(.12f,.55f,fabsf(d.y));
}
// BATH_SHADER
K void film(int W,int Y,int ns,const Node*o,const Face*f,const Lamp*l,const Q*tiles,const Q*map,const Node*e,const Q*ee,const Eye*cams,Q*target,int frame,const Q *rings,int bath){
    int k=ID; if(k>=W*Y)return;
    int x=k%W,y=k/W;
    U s=hash(k+frame*12371827u);
    float off=rnd(s);
    float xx=rnd(s),yy=rnd(s),edge=0;
    V total=gray(0);
    for(int j=0;j<ns;j++){
        float a=(j+off)/ns;
        Eye cam=cams[int(a*63.999f)];
        float u=2.f*(x+fract(xx+.75488f*j))/W-1.f;
        float w=(Y-2.f*(y+fract(yy+.56984f*j)))/W;
        float dist=u*u+w*w;edge=dist;
        float rad=cam.d.w*(.911f+.101f*dist+.026f*dist*dist);
        V rd=norm(rgb(cam.d)+(rgb(cam.r)*u+rgb(cam.u)*w)*rad),ro=rgb(cam.p);
        const Node* fig=e+(ee[0].w>0.f&&a>.5f?4096:0);
        if(bath){
            float d;
            V col=bathFilm(o,f,l,map,fig,ro,rd,cam.u.w,1.36f*rad/W,rgb(ee[0]),rings,d);
            if(j==ns/2)col=col+v(.92f,.97f,1)*(motes(ro,rd,d,cam.u.w)*ns*.38f);
            total=total+col*cam.p.w;
            continue;
        }
        Hit h=trace<false>(o,ro,rd,75);
        Hit g=trace<false>(fig,ro,rd,h.d);
        V col;
        float t=cam.u.w,d=h.d;if(t>150.f)t-=120.f;
        if(g.id>=0){
            d=g.d;
            col=phantom(g,ro+rd*d,rd,l,t);
        }else col=surfaceColor(o,f,l,tiles,map,h,ro,rd,1.19f*h.d/W,t,s,rgb(ee[0]));
        float hall=sm(-3,-9,ro.y);
        float atm=1.f-expf(-(.0065f+.011f*hall)*fminf(d,54.f));
        col=mix(col,v(.092f,.078f,.048f)*(1.f-.52f*hall)*failure(t),atm);
        if(j==ns/2)col=col+v(1.f,.9f,.69f)*(motes(ro,rd,d,t)*ns*failure(t));
        if(cam.u.w>151&&cam.u.w<155.6f)col=col*(1-.91f*relay(cam.u.w,152.87f,153.23f)-.75f*relay(cam.u.w,154.6f,154.78f));
        total=total+col*cam.p.w;
    }
    target[k]=q(total*((1-.145f*edge-.089f*edge*edge)/ns));
}
D V pixel(const Q*im,int x,int y,int W,int Y){return rgb(im[min(Y-1,max(0,y))*W+min(W-1,max(0,x))]);}
D V lerpPixel(const Q*im,float x,float y,int W,int Y){
    int i=floorf(x),j=floorf(y);
    return mix(mix(pixel(im,i,j,W,Y),pixel(im,i+1,j,W,Y),x-i),mix(pixel(im,i,j+1,W,Y),pixel(im,i+1,j+1,W,Y),x-i),y-j);
}
K void resize(int W,int Y,const Q*src,Q*dst){
    int k=ID;if(k>=W*Y)return;
    int i=(k/W*2)*2*W+k%W*2;
    dst[k]=q((rgb(src[i])+rgb(src[i+1])+rgb(src[i+2*W])+rgb(src[i+2*W+1]))*.25f);
}
K void blur(int W,int Y,const Q*src,Q*dst,int vdir){
    int k=ID;if(k>=W*Y)return;
    int x=k%W,y=k/W;
    V c=gray(0);float w=0;
    for(int i=-6;i<=6;++i){
        float a=expf(-.107f*i*i);
        c=c+pixel(src,x+(vdir?0:i),y+(vdir?i:0),W,Y)*a;
        w+=a;
    }
    dst[k]=q(c/w);
}
D float curve(float a){
    a=fmaxf(0,a-.0073f);
    return powf(sat(a*(2.05f*a+.115f)/(a*(2.02f*a+.831f)+.144f)),.51f);
}
D V halo(const Q*im,float x,float y,int W,int Y,int n){
    return lerpPixel(im,(x+.5f)/n-.5f,(y+.5f)/n-.5f,W/n,Y/n);
}
K void develop(int W,int Y,const Q*src,const Q*small,const Q*mid,const Q*big,Q*dst,const Q*last,int frame){
    int k=ID;if(k>=W*Y)return;
    int x=k%W,y=k/W;
    float u=float(x)/W-.5f,w=float(y)/Y-.5f,r2=u*u+w*w;
    float fringe=9.4f*r2;
    V c=rgb(src[k]);
    c.x=lerpPixel(src,x+u*fringe,y+w*fringe,W,Y).x;
    c.z=lerpPixel(src,x-u*fringe*1.6f,y-w*fringe*1.6f,W,Y).z;
    V a=halo(small,x,y,W,Y,4),b=halo(mid,x,y,W,Y,16),d=halo(big,x,y,W,Y,32);
    float t=(frame<0 ? -frame-1:frame)/30.f;
    if(t>=151)t-=120;
    float real=(frame<0?-frame-1:frame)/30.f;
    float hunt=real<151?(.51f*relay(real,7.6f,8.19f)+.78f*sm(37.19f,37.75f,t)*sm(38.32f,37.87f,t)
       +.88f*sm(44.07f,44.62f,t)*sm(46.1f,45.35f,t)+.63f*sm(60.72f,61.06f,t)*sm(61.68f,61.14f,t)
       +.85f*sm(106.43f,106.83f,t)*sm(107.31f,106.95f,t)+.93f*sm(116.67f,117.22f,t)*sm(118.15f,117.6f,t)
       +.71f*sm(121.4f,121.74f,t)*sm(122.32f,121.93f,t)+.93f*sm(148.37f,148.78f,t)):
       (sm(33.68f,34.f,t)*sm(34.62f,34.11f,t)+.84f*sm(54.22f,54.29f,t)*sm(55.14f,54.48f,t)+sm(32.f,31.1f,t));
    c=mix(c,mix(a,b,.26f),hunt*.97f);
    c=c*.919f+a*.061f+b*.034f+d*.017f;
    // CCD highlights desaturate, flare gains a slight yellow-green tint
    c=c*v(.919f,1.022f,1.002f)*.61f;
    c=mix(c,gray(luma(c)),sm(.63f,2.64f,luma(c))*.69f);
    c=v(curve(c.x),curve(c.y),curve(c.z));
    float lum=luma(c);
    c=mix(gray(lum),c,.974f);
    c=c*v(1.021f,1.018f,.984f)+v(.006f,.011f,.014f);
    if(frame>0)c=mix(c,rgb(last[k]),.087f);
    dst[k]=q(c);
}
D float field(const Q*src,float x,int j,int W,int Y){
    int i=floorf(x);
    return luma(mix(pixel(src,i,j,W,Y),pixel(src,i+1,j,W,Y),x-i));
}
D byte convert(float x){return (byte)(sat(x)*255.f+.5f);}
// Date generator, seven-line glyphs, drop shadow and horizontal luma bleed.
D float datecode(float x,float y){
    int i=int(floorf(x/13)),a=int(floorf((x-i*13)/2)),b=int(floorf(y/2));
    if(i<0||i>=10||a<0||a>4||b<0||b>6)return 0;
    const int mark[10]={1,9,9,6,10,0,8,10,1,4};
    const int bits[11][7]={{14,17,17,17,17,17,14},{4,12,4,4,4,4,14},{},{},{2,6,10,18,31,2,2},{},{7,8,16,30,17,17,14},{},{14,17,17,14,17,17,14},{14,17,17,15,1,2,28},{0,0,0,14,0,0,0}};
    return (bits[mark[i]][b]>>(4-a))&1;
}
K void tape(int W,int Y,const Q*src,byte*output,int frame,float t){
    int k=ID;if(k>=W*Y)return;
    int x=k%W,y=k/W;
    float u=float(x)/W,w=float(y)/Y;
    float l=float(y)*480.f/Y;
    float scale=W/960.f;
    U s=hash(k+frame*491731u);
    float linen=rand2(frame,int(l));
    float T=t;if(t>=151)t-=120;
    float err=(t>40.19f&&t<40.41f?.78f:0)+(t>47.18f&&t<47.38f?.91f:0)+(t>54.22f&&t<54.63f?1.63f:0)+(t>55.31f&&t<58.f?.42f+.84f*sm(56.9f,57.98f,t):0);
    if(T>=151&&T<155.5f)err+=.65f*relay(T,152.83f,153.16f);
    if(T<151)err=1.15f*relay(T,44.22f,45.19f)+.49f*relay(T,120.42f,120.81f)+.53f*relay(T,122.07f,122.33f)+.66f*relay(T,130.37f,130.59f)+.91f*relay(T,143.13f,143.43f)+1.17f*relay(T,148.55f,149.19f)+1.43f*relay(T,150.55f,151.f);
    float jump=sm(.96f,.994f,w)*(randf(frame*78)*3.f+sinpif(w*63)*2.8f);
    float tear=err*sm(.072f,.0f,fabsf(w-randf(frame/2+58)))*18*(linen*.43f+.57f);
    float jx=scale*(.72f*(noise(frame*.31f,l*.037f)-.5f)+.29f*(linen-.5f)+.58f*(randf(frame+191)-.5f)+jump+tear);
    jx+=err*scale*(sm(.26f,.0f,fabsf(w-fract(.66f*t)))*sin(32.f*w+11*t)*13.f+18.f*(noise(l*.066f,frame*.19f)-.5f));
    float xx=x+jx;
    float m=field(src,xx,y,W,Y),a=field(src,xx-1.15f*scale,y,W,Y),b=field(src,xx+1.15f*scale,y,W,Y);
    float L=m*.54f+.23f*(a+b);
    L=L*.753f+.1235f*(field(src,xx,y-1,W,Y)+field(src,xx,y+1,W,Y));
    L+=.095f*(L-field(src,xx-3.35f*scale,y,W,Y))-.043f*(L-field(src,xx-6.4f*scale,y,W,Y));
    // Limited-bandwidth colour channel, slightly late wrt luminance
    V C=gray(0);float sum=0;
    int row=int(y+(noise(l*.3f,t*33)-.5f)*3);
    for(int j=-5;j<=5;++j){
        float wgt=expf(-.109f*j*j);
        C=C+pixel(src,int(xx+(j*1.92f-1.44f)*scale),row,W,Y)*wgt;sum+=wgt;
    }
    C=C/sum;
    float grain=(rnd(s)+rnd(s)+rnd(s)-1.5f)*(.024f+.016f*(1-L)+err*.049f);
    float dots=rand2(int(x*.67f),int(l)+frame*972)-.5f;
    float cn=noise(.095f*x,l*.46f+frame*107)-.5f;
    L+=grain+.023f*dots+.012f*(linen-.5f)+.005f*sinf(6.283185f*l)+.006f*sinf(24*w+frame*.21f);
    V c=gray(L)+(C-gray(luma(C)))*.924f+v(.037f*cn,-.012f*cn,-.027f*cn);
    if(linen>.99938f-.016f*err && fract(u*.87f+rand2(int(l),frame+2))<.155f) c=c+gray(rnd(s)*.45f);
    if(w>.987f&&randf(frame+int(l)*3)>.67f)c=mix(c,gray(rnd(s)),.27f);
    if(t<4.27f&&w>.875f&&w<.95f&&u<.31f){
        float dx=xx*640.f/W-42.f,dy=l-428;
        c=c*(1.f-.62f*datecode(dx-1.33f,dy-1.36f));
        c=mix(c,v(.92f,.904f,.81f),.55f*datecode(dx,dy)+.152f*(datecode(dx-.79f,dy)+datecode(dx+.79f,dy)));
    }
    float border=sm(.0f,.0038f,u)*sm(1.f,.997f,u)*sm(.0f,.006f,w)*sm(1,.992f,w);
    c=c*border;
    if(T>=44.7f&&T<45.04f)c=mix(c,gray(.77f+.2f*linen+.04f*rnd(s)),sm(44.7f,44.79f,T));
    if(T>=148.53f&&T<151){
        float dt=T-148.53f;
        float scatter=.06f+.49f*noise(u*5+dt*1.2f,w*5+dt*1.8f)+.37f*noise(u*16-dt,w*21+dt*9);
        float spray=0;
        for(int k=0;k<4;++k){
            float q=10.f+6*k;
            float a=u*q+k*2+.77f*sin(5*dt+2*w+1.45f*k);
            float b=w*q*.75f+dt*q*(.52f+.13f*k);
            float rad=rand2(floorf(a),floorf(b))*.44f;
            float d=hypotf(fract(a)-.5f,fract(b)-.5f);
            spray+=sm(.066f,.0f,fabsf(d-rad))*(.29f+.71f*fract(b))*rad;
        }
        V water=v(.17f,.61f,.68f)*(scatter+spray+.049f*rnd(s))*(.47f+.67f*(1-w))*sm(150.94f,148.61f,T);
        c=mix(c,water,sm(148.54f,148.84f,T));
    }
    if(T>=178.f){
        float snow=.048f+.58f*rand2(int(x*.54f),int(l)+711*frame)+.213f*linen;
        c=gray(snow*.56f);
        if(t>=58.92f)c=v(.015f,.017f,.019f);
    }
    output[3*k]=convert(c.x);output[3*k+1]=convert(c.y);output[3*k+2]=convert(c.z);
}
