// Tiled architecture and caustic light. Reflect and refract at the moving surface.
D float seams(float x,float scale,float aa){
    float d=rpt(x/scale)*scale;
    return band(d,.0023f,aa)*sat(.0024f/aa)+.014f*sm(.003f,.02f,aa);
}
D float net(float x,float y,float t){
    float u=6.6f*x+1.34f*sin(y*6.13f+t)+.77f*sin(x*8.34f+y*2.8f-t*.7f);
    float w=6.6f*y+1.21f*sin(x*4.54f+t*.76f)+.68f*sin(8.84f*y-1.3f*x-t*.8f);
    float f=sin(u)+sin(w)+.66f*sin(.79f*u-1.09f*w+t*.44f);
    return 1.f/(1+24*f*f);
}
D float flick(float t,V p){
    if(t<119.99f)return 1;
    float drop=relay(t,120.25f,120.53f)+relay(t,120.66f,120.83f)+relay(t,122.16f,122.29f)+relay(t,125.57f,125.69f)+relay(t,130.31f,130.45f)+relay(t,133.29f,133.43f)+relay(t,136.29f,136.54f)+relay(t,142.56f,142.82f)+relay(t,145.49f,145.61f);
    return 1.f-.878f*drop-.0f*p.x;
}
D V enamel(const Node*o,const Face*f,const Lamp*ls,const Q*map,Hit h,V ro,V rd,float t,float dx,V ep){
    int m=h.mat;
    if(!m)return v(.004f,.012f,.018f);
    V p=ro+rd*h.d,n=h.n;
    float angle=fabsf(dot(n,rd)),a=dx*h.d/(.25f+.75f*angle);
    float u=fabsf(n.x)>.7f?p.y:p.x,w=fabsf(n.z)>.7f?p.y:p.z;
    if(m==15)return v(4.8f,5.79f,6.2f)*(1.1f+.65f*noise(.61f*u,.47f*w));
    if(m==14){
        V c= p.x<-24&&p.y>-22||p.y<-50 ?v(1,.64f,.38f):v(.74f,.96f,1);
        return c*(4.3f*flick(t,p));
    }
    V L;
    if(m<=3)L=readMap(f,map,int(o[h.id].c.w)+h.side,p);
    else{
        L=gray(.077f);
        const Lamp*ll=vicinity(ls,p);
        for(int i=0;i<6;++i){
            V d=rgb(ll[i].p)-p;
            float rs=dot(d,d);
            L=L+rgb(ll[i].e)*((.067f+sat(dot(n,norm(d))))*3.77f/(rs+6));
        }
        L=low(L,gray(.67f));
    }
    float rip=net(u,w,t);
    L=L*v(.856f,.93f,.961f)*(.981f+.14f*sm(3.1f,.11f,p.z)*rip);
    if(m==3)return L*(.75f+.076f*fb(u*1.55f,w*1.55f));
    float tile=m==2?.198f:.161f;
    float id=rand2(floorf(u/tile),floorf(w/tile));
    float lines=sat(seams(u,tile,a)+seams(w,tile,a));
    float pat=fb(u*2.11f,w*.77f);
    float dirty=sm(.59f,.81f,pat+.085f*noise(23*u,17*w));
    float wear=.942f+.137f*(id-.5f)+.058f*noise(100*u,98*w)-.18f*dirty;
    V c=m==2?v(.785f,.75f,.64f):v(.768f,.805f,.787f);
    if(m==1&&fabsf(n.z)<.55f && (band(p.z-1.2075f,.0805f,.0015f)>.5f||band(p.z-1.449f,.013f,.002f)>.5f))
        c=v(.034f,.166f,.235f);
    if(m==1&&fabsf(n.z)<.55f && p.z<.161f)c=v(.032f,.128f,.189f);
    if(m==2&&n.z>.91f){
        float edge=p.y<-16.23f&&fabsf(p.x)<1.42f?1.4f-fabsf(p.x):p.y>11.85f&&fabsf(p.x-9)<1.8f?1.8f-fabsf(p.x-9):5.f;
        if(edge<.161f)c=v(.124f,.298f,.392f);
        if(edge>.177f&&edge<.292f)c=v(.33f,.36f,.343f)*(1.f-.896f*band(rpt(p.y*32),.193f,a*32));
        if(p.z<-1&&rpt(p.x/3.51f)<.044f)c=v(.035f,.116f,.189f);
    }
    if(m==18)c=v(.38f,.61f,.634f)*(.83f+.28f*id);
    if(m==16)c=gray(.3f);
    if(m==19)c=v(.86f,.109f,.025f);
    if(m==8)c=gray(.146f);
    if(m<4||m==18)c=c*wear*(1-.58f*lines);
    if(p.z<.46f)c=c*(1-.36f*dirty);
    V result=c*L;
    V ref=rd-n*(2.f*dot(n,rd));
    if(m==8){
        float stripe=powf(sat(.5f+.5f*ref.z),8);
        result=result+v(.66f,.81f,.86f)*(.069f+.69f*stripe+.79f*sm(.71f,.82f,ref.z)-.59f*sm(.89f,.91f,ref.z));
    }
    if(m<=3&&ref.z>.021f&&p.z>=0){
        const Lamp*ll=vicinity(ls,p);
        V shine=gray(0);
        for(int j=0;j<5;j++){
            V dl=rgb(ll[j].p)-p;
            V d=dl-ref*(dl.z/ref.z);
            float r=.062f*len(dl)+.02f+.06f*id;
            float bright=sm(.5f*ll[j].p.w+r,.5f*ll[j].p.w-r,fabsf(d.x))*sm(.5f*ll[j].e.w+r,.5f*ll[j].e.w-r,fabsf(d.y));
            shine=shine+v(.916f,.99f,1)*bright;
        }
        result=result+shine*(.068f+.42f*powf(1-angle,3))*(1-lines)*(.2f+.95f*sat(L.y*2))*(.7f+.49f*id);
    }
    if(ep.z>0 && n.z>.5f){
        V d=p-ep;result=result*(1-.76f*expf(-.95f*(d.x*d.x+d.y*d.y)));
    }
    return result*flick(t,p);
}
D V wetHit(const Node*o,const Face*f,const Lamp*l,const Q*map,const Node*e,Hit h,V ro,V rd,float t,float dx,V ep){
    Hit g=trace<false>(e,ro,rd,h.d);
    if(g.id>=0)return low(phantom(g,ro+rd*g.d,rd,l,t),gray(.017f));
    return enamel(o,f,l,map,h,ro,rd,t,dx,ep);
}
D V bathFilm(const Node*o,const Face*f,const Lamp*l,const Q*map,const Node*e,V ro,V rd,float t,float dx,V ep,const Q*rings,float &depth){
    Hit h=trace<false>(o,ro,rd,110);
    float z=ro.z/fmaxf(.00001f,-rd.z);
    V col;
    depth=h.d;
    if(z>0&&z<h.d){
        Hit g=trace<false>(e,ro,rd,z);
        if(g.id>=0){depth=g.d;return low(phantom(g,ro+rd*g.d,rd,l,t),gray(.014f));}
        depth=z;
        V p=ro+rd*z;
        float u=p.x,w=p.y;
        float x=.011f*sin(4.53f*u+1.4f*w+t*1.67f)+.013f*sin(9*u-7*w-1.56f*t);
        float y=.014f*sin(4*w+2.6f*u-2.19f*t)+.014f*cos(8*w-5*u+1.33f*t);
        x+=.047f*(fb(u*3+w*1.67f,t*.55f+w*5)-.5f);
        y+=.071f*(fb(u*4-t*.71f,w*9)-.5f);
        for(int k=0;k<9;k++){
            Q R=rings[k];if(R.w==0)break;
            float r=hypotf(p.x-R.x,p.y-R.y);
            float d=r-1.47f*R.z;
            float a=R.w*expf(-6.2f*d*d-.93f*R.z)*sin(27*d)/(.093f+r);
            x+=(p.x-R.x)*a;y+=(p.y-R.y)*a;
        }
        V n=norm(v(x,y,1));
        float ci=sat(-dot(n,rd));
        V refl=rd+n*(2*ci);
        refl.z=fabsf(refl.z);
        V refr=.75f*rd+n*(.75f*ci-sqrtf(.4375f+.5625f*ci*ci));
        Hit mirror=trace<false>(o,p,refl,90);
        V top=wetHit(o,f,l,map,e,mirror,p,refl,t,dx,ep);
        top=mix(top,v(.183f,.277f,.331f),.32f*(1-expf(-.035f*mirror.d)));
        Hit bed=trace<false>(o,p,refr,16);
        V deep=enamel(o,f,l,map,bed,p,refr,t,dx,ep);
        V b=p+refr*bed.d;
        float q=net(b.x,b.y,t)+net(b.x*.84f,b.y*.84f,2.2f-t)*.51f;
        V trans=v(expf(-1.55f*bed.d),expf(-.479f*bed.d),expf(-.371f*bed.d));
        deep=deep*trans*(.64f+q*.41f)+v(.004f,.109f,.141f)*(1-expf(-.57f*bed.d))*(.43f+sat(deep.y));
        float F=.032f+.928f*powf(1-ci,4.2f);
        col=mix(deep,top,F);
    }else col=wetHit(o,f,l,map,e,h,ro,rd,t,dx,ep);
    float mist=1-expf(-.012f*depth);
    float sh=sm(114,118,t)*sm(124,122,t);
    float dim=1-.59f*sh-.31f*sm(79,82,t)*sm(100,98,t)-.27f*sm(127,129,t)*sm(148,146,t);
    return mix(col,v(.145f,.203f,.23f)*flick(t,ro),mist)*dim;
}
