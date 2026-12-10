"""R11 fixed two-shot documentary study, R8 frame range adapter."""
import json,sys,subprocess
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
import PIL
from footage import FrameSource,require,digest
from composition import compose,dependencies,validate_index

def main():
    plan=Path(sys.argv[1]).resolve();base=plan.parent;p=json.loads(plan.read_text());seg=p['segments'][int(sys.argv[2])];out=sys.argv[3];prof=p['profile'];w,h,fps,n=[prof[k] for k in ('width','height','fps','frames')]
    cfg=json.loads((base/'sources.json').read_text());index=json.loads((base/'index.json').read_text());validate_index(index,n)
    require(set(seg['inputs'])==dependencies(index,seg['start'],seg['end_exclusive']),'shot dependency closure mismatch')
    shots=[]
    for s in index:
        if s['file'] in seg['inputs']:
            shot=json.loads((base/s['file']).read_text());require((shot['start'],shot['end'])==(s['start'],s['end']),'shot index mismatch');shots.append(shot)
    names={s['source'] for s in shots};require(names<=set(cfg['sources']),'unknown source')
    for key in ('sources.json','index.json','composition.py','footage.py','environment.json'):
        require(key in p['global_inputs'],'missing shared dependency '+key)
    for key in names:
        c=cfg['sources'][key];require(p['global_inputs'].get(c['path'])==c['sha256'],'source must be hash-bound globally')
    require(sum(cfg['sources'][k]['width']*cfg['sources'][k]['height']*cfg['sources'][k]['frames']*3 for k in names)<=256*1024*1024,'aggregate decoded-source budget exceeded')
    src={k:FrameSource(base/cfg['sources'][k]['path'],cfg['sources'][k]) for k in names}
    env=json.loads((base/'environment.json').read_text());font=Path(subprocess.check_output(['fc-match','-f','%{file}','Noto Sans CJK SC'],text=True));require(digest(font)==env['font_sha256'] and PIL.__version__==env['pillow'],'environment mismatch')
    fonts={k:ImageFont.truetype(str(font),k) for k in (23,28,42,64)}
    args=['ffmpeg','-v','error','-nostdin','-n','-f','rawvideo','-pixel_format','rgb24','-video_size',f'{w}x{h}','-framerate',str(fps),'-i','pipe:0','-c:v','libx264','-preset','ultrafast','-crf','18','-threads','2','-pix_fmt','yuv420p','-movflags','+faststart',out]
    proc=subprocess.Popen(args,stdin=subprocess.PIPE)
    try:
        for f in range(seg['start'],seg['end_exclusive']):
            # wide full-bleed documentary image; independent screen-space caption strip
            im,_,_=compose(f,shots,src,(w,h),fps)
            d=ImageDraw.Draw(im)
            # Small lower-third, on an independent translucent backing. Keep the source visible.
            credit=cfg['credit'];title=cfg['titles'][0] if f<index[1]['start'] else cfg['titles'][1] if f<index[0]['end'] else cfg['titles'][2]
            panel=Image.new('RGB',(w,112),'#0c1319');im.paste(Image.blend(im.crop((0,h-112,w,h)),panel,.80),(0,h-112));d=ImageDraw.Draw(im)
            d.text((64,h-95),credit,font=fonts[23],fill='#afc2ca')
            d.text((64,h-59),title,font=fonts[28],fill='#f2eee4')
            d.text((w-64,h-59),'档案影像 / 编辑取景',font=fonts[23],anchor='ra',fill='#b0c1c1')
            proc.stdin.write(im.tobytes())
        proc.stdin.close();require(proc.wait()==0,'encode failed')
    finally:
        if proc.poll() is None:proc.kill();proc.wait()
if __name__=='__main__':main()
