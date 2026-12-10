"""Bounded CFR footage source and frame-addressed silent layer. No browser video seek."""
import hashlib,json,subprocess
from fractions import Fraction
from pathlib import Path
from PIL import Image,ImageDraw

def require(ok,msg):
    if not ok: raise ValueError(msg)
def digest(path):
    with Path(path).open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def positive(v):return type(v) is int and v>0

class FrameSource:
    def __init__(self,path,contract,max_bytes=256*1024*1024):
        path=Path(path);require(digest(path)==contract['sha256'],'source hash mismatch')
        w,h,fps,n=(contract[k] for k in ('width','height','fps','frames'))
        require(all(positive(v) for v in (w,h,fps,n)),'invalid source profile')
        require(w*h*n*3<=max_bytes,'decoded source exceeds memory budget')
        d=json.loads(subprocess.check_output(['ffprobe','-v','error','-select_streams','v','-show_streams','-show_frames','-show_entries','stream=width,height,r_frame_rate,nb_frames,sample_aspect_ratio:frame=best_effort_timestamp_time','-of','json',str(path)],timeout=60))
        s=d['streams'];require(len(s)==1,'one video stream required');v=s[0]
        require((v['width'],v['height'],Fraction(v['r_frame_rate']),int(v['nb_frames']))==(w,h,Fraction(fps),n),'source profile mismatch')
        require(v.get('sample_aspect_ratio','1:1') in ('1:1','N/A'),'non-square pixels unsupported')
        times=[float(f['best_effort_timestamp_time']) for f in d['frames']]
        require(len(times)==n and all(abs(t-i/fps)<.0001 for i,t in enumerate(times)),'source must have zero-based CFR timestamps')
        raw=subprocess.check_output(['ffmpeg','-v','error','-xerror','-noautorotate','-i',str(path),'-map','0:v:0','-an','-sn','-dn','-fps_mode','passthrough','-pix_fmt','rgb24','-f','rawvideo','-'],timeout=60)
        require(len(raw)==w*h*n*3 and digest(path)==contract['sha256'],'decoded source length or hash mismatch')
        self.raw=raw;self.w=w;self.h=h;self.fps=fps;self.n=n
    def frame(self,i):
        require(type(i) is int and 0<=i<self.n,'source frame out of range')
        k=self.w*self.h*3;return Image.frombytes('RGB',(self.w,self.h),self.raw[i*k:(i+1)*k])

def frame_index(layer,f,source_fps,output_fps,source_frames):
    a,b,lo,hi,num,den=(layer[k] for k in ('start','end','in','out','rate_num','rate_den'))
    require(all(type(x) is int for x in (a,b,lo,hi,num,den,f)) and 0<=a<b and 0<=lo<hi<=source_frames and num>0 and den>0 and positive(source_fps) and positive(output_fps) and type(layer['hold']) is bool,'invalid clip timing')
    if not a<=f<b:return None
    i=lo+(f-a)*source_fps*num//(output_fps*den)
    return i if i<hi else hi-1 if layer['hold'] else None

def composite(dst,src,layer,f,output_fps):
    i=frame_index(layer,f,src.fps,output_fps,src.n)
    if i is None:return None
    crop=layer['crop'];rect=layer['rect'];radius=layer.get('radius',0)
    require(len(crop)==len(rect)==4 and all(type(x) is int for x in [*crop,*rect,radius]),'invalid geometry')
    x,y,x1,y1=crop;dx,dy,dw,dh=rect
    require(0<=x<x1<=src.w and 0<=y<y1<=src.h and 0<=dx and 0<=dy and dw>0 and dh>0 and dx+dw<=dst.width and dy+dh<=dst.height and 0<=radius<=min(dw,dh)//2,'geometry outside canvas or source')
    im=src.frame(i).crop(crop).resize((dw,dh),Image.Resampling.LANCZOS)
    mask=Image.new('L',(dw,dh));ImageDraw.Draw(mask).rounded_rectangle((0,0,dw-1,dh-1),radius=radius,fill=255)
    dst.paste(im,(dx,dy),mask);return i
