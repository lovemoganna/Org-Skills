"""Original reusable offline scene renderer: Pillow and FFmpeg; no external assets."""
import json, math, argparse, subprocess
from pathlib import Path
from functools import lru_cache
from PIL import Image, ImageDraw, ImageFont
W,H=960,540
THEMES={'monokai':('#181a20','#292d35','#f7f6ed','#9da1ae','#a6e22e','#66d9ef','#ae81ff'),'editorial':('#f8f5ed','#e8e4dc','#20272b','#606570','#205b55','#306b9b','#a34b35'),'midnight':('#081421','#122739','#e9f2fc','#8ca8bf','#70e1c3','#69afff','#d9a7ff')}
KINDS={'type':(2,3),'branch':(3,3),'hub':(3,5),'cycle':(3,5),'verdict':(2,4),'timeline':(2,5),'bars':(2,6),'code':(2,6),'parallax':(2,3),'image':(1,2)}
def ease(x):
    x=max(0,min(1,x)); return x*x*(3-2*x)
def camera_box(width,height,aspect,zoom,focus):
    if not all(math.isfinite(v) for v in (width,height,aspect,zoom,*focus)) or min(width,height,aspect)<=0 or not 1<=zoom<=1.6 or len(focus)!=2 or any(not 0<=v<=1 for v in focus): raise ValueError('invalid camera geometry')
    cw=min(width,height*aspect)/zoom; ch=cw/aspect
    x=min(max(focus[0]*width-cw/2,0),width-cw); y=min(max(focus[1]*height-ch/2,0),height-ch)
    return (x,y,x+cw,y+ch)

def local_asset(root,asset):
    p=Path(asset)
    if p.is_absolute() or '..' in p.parts: raise ValueError('asset must be local and relative')
    root=Path(root).resolve(); result=(root/p).resolve()
    if root not in result.parents or not result.is_file(): raise ValueError('asset missing or outside root')
    return result

def validate(s):
    if s['theme'] not in THEMES or s['fps'] not in (12,24,30) or not s['scenes']: raise ValueError('invalid spec')
    if type(s.get('scale',1)) is not int or s.get('scale',1) not in (1,2): raise ValueError('scale must be 1 or 2')
    for q in s['scenes']:
        lo,hi=KINDS[q['kind']]; n=len(q['items']); beats=q['beats']
        if not lo<=n<=hi or len(beats)!=n or type(q['frames'])!=int or q['frames']<s['fps'] or any(not 0<=b<q['frames']/s['fps'] for b in beats): raise ValueError('invalid scene timing/items')
        if not 0<len(q['title'])<=28 or len(q['caption'])>52 or any(not isinstance(x,str) or not 0<len(x)<=16 for x in q['items']): raise ValueError('invalid text')
        if q['kind']=='image':
            if not isinstance(q.get('asset'),str) or not q.get('source') or len(q['source'])>60: raise ValueError('image asset and provenance required')
            shots=q.get('camera',[])
            if len(shots)!=2: raise ValueError('two camera keyframes required')
            for shot in shots: camera_box(100,100,1.5,shot['zoom'],shot['focus'])
        if q['kind']=='code' and (len(q.get('code',[]))!=n or any(not isinstance(x,str) or not 0<len(x)<=58 for x in q['code'])): raise ValueError('invalid code lines')
        if q['kind']=='bars' and (len(q['values'])!=n or any(not isinstance(v,(int,float)) or not math.isfinite(v) or v<0 for v in q['values']) or max(q['values'])<=0 or not q.get('source') or not q.get('unit')): raise ValueError('bars require values, source and units')
    return s
class ScaledDraw:
    def __init__(self,im,scale): self.d=ImageDraw.Draw(im);self.s=scale
    def coords(self,xy): return tuple(round(v*self.s) for v in xy)
    def text(self,xy,*args,**kw):return self.d.text(self.coords(xy),*args,**kw)
    def line(self,xy,*args,width=1,**kw):return self.d.line(self.coords(xy),*args,width=width*self.s,**kw)
    def rectangle(self,xy,*args,width=1,**kw):return self.d.rectangle(self.coords(xy),*args,width=width*self.s,**kw)
    def rounded_rectangle(self,xy,*args,radius=0,width=1,**kw):return self.d.rounded_rectangle(self.coords(xy),*args,radius=radius*self.s,width=width*self.s,**kw)
    def ellipse(self,xy,*args,width=1,**kw):return self.d.ellipse(self.coords(xy),*args,width=width*self.s,**kw)
    def polygon(self,xy,*args,**kw):return self.d.polygon([self.coords(p) for p in xy],*args,**kw)

class Renderer:
    def __init__(self,spec,font,asset_root=None):
        self.s=validate(spec); self.font=font; self.scale=spec.get("scale",1); self.asset_root=Path(asset_root or '.');self.images={}
        for q in spec['scenes']:
            if q['kind']=='image':
                path=local_asset(self.asset_root,q['asset'])
                with Image.open(path) as im:
                    if im.width*im.height>30_000_000: raise ValueError('image too large')
                    self.images[q['asset']]=im.convert('RGB')
    @lru_cache(maxsize=50)
    def ft(self,n): return ImageFont.truetype(self.font,n*self.scale)
    def frame(self,q,k,index):
        bg,panel,fg,muted,a,b,c=THEMES[self.s['theme']]; im=Image.new('RGB',(W*self.scale,H*self.scale),bg); d=ScaledDraw(im,self.scale); t=k/self.s['fps']; items=q['items']; n=len(items); cs=[a,b,c,a,b,c]
        def text(x,y,s,z,col=fg,anchor='lm',mw=850):
            while z>12 and self.ft(z).getlength(s)>mw*self.scale: z-=2
            d.text((x,y),s,font=self.ft(z),fill=col,anchor=anchor)
        def v(i): return ease((t-q['beats'][i])/.55)
        def box(x,y,w,h,label,col,i):
            r=v(i)
            if not r:return
            y+=14*(1-r); d.rounded_rectangle((x,y,x+w,y+h),radius=10,fill=panel,outline=col,width=2); text(x+w/2,y+h/2,label,24,col,'mm',w-15)
        def line(x,y,xx,yy,col,r):
            if r:d.line((x,y,x+(xx-x)*r,y+(yy-y)*r),fill=col,width=3)
        text(44,28,'ORG-SKILLS / MOTION STUDY',14,muted); text(916,28,f'{index+1:02d} / {len(self.s["scenes"]):02d}',14,muted,'rm'); d.line((44,52,916,52),fill=panel,width=2); text(44,84,q['title'],33)
        kind=q['kind']
        if kind=='type':
            for i,label in enumerate(items):
                r=v(i)
                if r: text(78+28*(1-r),185+i*87,label,55 if i==n-1 else 43,cs[i]); d.rectangle((78,221+i*87,78+720*r,224+i*87),fill=cs[i])
        elif kind=='branch':
            box(360,150,240,64,items[0],a,0); line(480,214,480,256,a,v(1)); line(480,256,230,256,b,v(1)); line(480,256,730,256,c,v(2)); line(230,256,230,295,b,v(1)); line(730,256,730,295,c,v(2)); box(94,295,272,80,items[1],b,1); box(594,295,272,80,items[2],c,2)
        elif kind in ('hub','cycle'):
            cx,cy=480,286; pts=[(cx+286*math.cos(-math.pi/2+2*math.pi*i/n),cy+112*math.sin(-math.pi/2+2*math.pi*i/n)) for i in range(n)]
            if kind=='hub':
                d.ellipse((419,225,541,347),fill=panel,outline=a,width=3); text(cx,cy,q.get('center','协作'),26,a,'mm')
                for i,(x,y) in enumerate(pts):
                    length=math.hypot(x-cx,y-cy); line(cx+62*(x-cx)/length,cy+62*(y-cy)/length,x,y,cs[i],v(i))
            else:
                for i,(x,y) in enumerate(pts):line(x,y,*pts[(i+1)%n],cs[i],v((i+1)%n))
                text(cx,cy,q.get('center','闭环'),28,fg,'mm')
            for i,(x,y) in enumerate(pts):box(x-85,y-28,170,56,items[i],cs[i],i)
        elif kind=='verdict':
            for i,label in enumerate(items):box(78,150+i*68,804,58,label,cs[i],i)
        elif kind=='timeline':
            line(110,285,850,285,muted,ease(t));
            for i,label in enumerate(items):
                x=110+i*740/(n-1); r=v(i)
                if r:d.ellipse((x-8,277,x+8,293),fill=cs[i]); text(x,242 if i%2==0 else 330,label,22,cs[i],'mm',150)
        elif kind=='bars':
            mx=max(q['values']); text(825,130,q['unit'],15,muted,'rm'); text(75,420,q['source'],15,muted)
            for i,(label,val) in enumerate(zip(items,q['values'])):
                y=150+i*41; r=v(i); text(75,y+12,label,19,mw=190)
                if r:
                    end=260+540*val/mx*r; d.rectangle((260,y,end,y+25),fill=cs[i]); text(end+8,y+12,str(val),17)
        elif kind=='code':
            d.rounded_rectangle((68,132,892,423),radius=12,fill=panel,outline=muted)
            for i in range(3):d.ellipse((86+i*16,145,95+i*16,154),fill=cs[i])
            text(865,150,'CODE / STEP TRACE',12,muted,'rm')
            active=max((i for i in range(n) if t>=q['beats'][i]),default=-1)
            for i,code in enumerate(q['code']):
                y=190+i*36
                if i==active:d.rounded_rectangle((82,y-15,878,y+15),radius=4,fill=bg,outline=a)
                text(96,y,str(i+1),16,muted)
                color=a if i==active else fg if i<active else muted
                text(128,y,code,21,color,mw=530)
                if i<=active:text(860,y,items[i],17,cs[i],'rm',175)
        elif kind=='parallax':
            u=ease(t/(q['frames']/self.s['fps'])); shift=90*u
            layer=Image.new('RGB',(832*self.scale,287*self.scale),panel); ld=ScaledDraw(layer,self.scale)
            for j,(depth,col,base) in enumerate(((.18,muted,148),(.45,b,213),(1,c,282))):
                points=[(-150,287)] + [(i*105-120-shift*depth,base-32*math.sin(i*1.41+j)) for i in range(12)] + [(1150,287)]
                ld.polygon(points,fill=col)
            im.paste(layer,(64*self.scale,132*self.scale))
            d.rounded_rectangle((83,150,380,195),radius=7,fill=bg)
            text(96,172,'远景 / 中景 / 近景',19,fg)
            for i,label in enumerate(items):
                if v(i):text(92,220+i*43,label,25,fg)
        elif kind=='image':
            source=self.images[q['asset']]; first,last=q['camera']; u=ease(t/max(.001,(q['frames']-1)/self.s['fps']))
            zoom=first['zoom']+(last['zoom']-first['zoom'])*u
            focus=[a0+(b0-a0)*u for a0,b0 in zip(first['focus'],last['focus'])]
            crop=camera_box(source.width,source.height,832/275,zoom,focus)
            shot=source.resize((832*self.scale,275*self.scale),Image.Resampling.LANCZOS,box=crop)
            im.paste(shot,(64*self.scale,132*self.scale))
            d.rounded_rectangle((75,143,350,178),radius=5,fill=bg)
            text(87,160,items[0],18,fg,mw=245)
            if n==2 and v(1):
                d.rounded_rectangle((575,361,885,397),radius=5,fill=bg)
                text(873,379,items[1],18,fg,'rm',286)
            text(64,428,q['source'],13,muted,mw=832)
        d.line((44,450,916,450),fill=panel,width=2); text(44,476,q['caption'],19,mw=872); d.rectangle((44,515,916,518),fill=panel); d.rectangle((44,515,44+872*k/max(1,q['frames']-1),518),fill=a)
        return im

def render(s,font,out,audio=None,asset_root=None):
    r=Renderer(s,font,asset_root); fps=s['fps']; scale=s.get('scale',1); dur=sum(q['frames'] for q in s['scenes'])/fps
    if out.exists(): raise FileExistsError(out)
    cmd=['ffmpeg','-v','error','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W*scale}x{H*scale}','-r',str(fps),'-i','-']
    if audio:
        ad=float(subprocess.check_output(['ffprobe','-v','error','-show_entries','format=duration','-of','csv=p=0',str(audio)]))
        if abs(ad-dur)>1/fps+.001:raise ValueError('audio duration mismatch')
        cmd+=['-i',str(audio),'-map','0:v','-map','1:a','-c:a','aac','-b:a','192k']
    cmd+=['-c:v','libx264','-preset','ultrafast','-threads','4','-crf','22','-pix_fmt','yuv420p','-movflags','+faststart','-y',str(out)]
    p=subprocess.Popen(cmd,stdin=subprocess.PIPE)
    try:
        for i,q in enumerate(s['scenes']):
            for k in range(q['frames']):p.stdin.write(r.frame(q,k,i).tobytes())
        p.stdin.close()
        if p.wait():raise RuntimeError('render failed')
    except BaseException:p.kill();p.wait();raise
    subprocess.run(['ffmpeg','-v','error','-xerror','-i',str(out),'-f','null','-'],check=True)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('spec',type=Path);p.add_argument('output',type=Path);p.add_argument('--font',required=True);p.add_argument('--audio',type=Path);a=p.parse_args();render(json.loads(a.spec.read_text(encoding='utf8')),a.font,a.output,a.audio,a.spec.parent)
