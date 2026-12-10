"""Deterministic two-source dissolve with animated source crop; silent CFR only."""
from fractions import Fraction
from PIL import Image
from footage import frame_index, require

def smooth(n,d):
    require(type(n) is int and type(d) is int and d>0,'invalid phase')
    u=Fraction(max(0,min(n,d)),d); return u*u*(3-2*u)

def crop_at(shot,f,src,out_size):
    a,b=shot['start'],shot['end']; u=smooth(f-a,max(1,b-a-1)); c0,c1=shot['crop_from'],shot['crop_to']; w,h=out_size
    for c in (c0,c1):
        require(len(c)==4 and all(type(x) is int for x in c),'invalid crop')
        x,y,cw,ch=c;require(0<=x and 0<=y and cw>0 and ch>0 and x+cw<=src.w and y+ch<=src.h and cw*h==ch*w,'crop outside source or aspect mismatch')
    # preserve the target aspect exactly; integer crop size measured in reduced aspect units
    import math
    g=math.gcd(w,h);rw,rh=w//g,h//g
    require(c0[2]%rw==0 and c1[2]%rw==0,'unaligned crop size')
    x,y=[round((1-u)*c0[i]+u*c1[i]) for i in (0,1)];k=round(((1-u)*c0[2]+u*c1[2])/rw);cw,ch=k*rw,k*rh
    # quantized dimensions may round outward; constrain the origin after rounding
    x=min(x,src.w-cw);y=min(y,src.h-ch)
    require(0<=x and 0<=y and x+cw<=src.w and y+ch<=src.h,'interpolated crop outside source')
    return (x,y,x+cw,y+ch)

def dependencies(index,a,b):
    require(type(a) is int and type(b) is int and 0<=a<b,'invalid segment')
    return {s['file'] for s in index if s['start']<b and s['end']>a}

def validate_index(index,frames):
    require(isinstance(index,list) and len(index)==2,'two shot study only')
    a,b=index;require(a['file']!=b['file'],'duplicate shot file')
    require(all(type(s[k]) is int for s in index for k in ('start','end')) and a['start']==0 and 0<b['start']<a['end']<b['end']==frames,'invalid overlap or coverage')
    require(a['end']-b['start']>=2,'dissolve requires at least two frames')

def compose(f,shots,sources,size,fps):
    active=sorted([s for s in shots if s['start']<=f<s['end']],key=lambda s:s['start']); require(1<=len(active)<=2,'uncovered frame or too many shots')
    pics=[];inds=[]
    for s in active:
        src=sources[s['source']];i=frame_index(s,f,src.fps,fps,src.n);require(i is not None,'source exhausted in active shot')
        pics.append(src.frame(i).crop(crop_at(s,f,src,size)).resize(size,Image.Resampling.LANCZOS));inds.append(i)
    if len(active)==1:return pics[0],inds,Fraction(0)
    a,b=active;offset=f-b['start'];count=a['end']-b['start'];u=smooth(offset,count-1)
    mode=a.get('transition','dissolve');require(mode in ('dissolve','through_black'),'unsupported transition')
    if mode=='dissolve':return Image.blend(pics[0],pics[1],float(u)),inds,u
    require(count>=4,'through-black requires four or more frames')
    # Never combine unrelated evidence images at the same instant. Fade each independently.
    pivot=(count-1)//2;black=Image.new('RGB',size)
    if offset<=pivot:return Image.blend(pics[0],black,float(smooth(offset,pivot))),inds,u
    return Image.blend(black,pics[1],float(smooth(offset-pivot-1,count-pivot-2))),inds,u
