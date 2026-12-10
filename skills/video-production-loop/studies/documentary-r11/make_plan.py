import json,sys,subprocess
from pathlib import Path
import PIL
from render_runner import digest,toolchain,hash_obj
from composition import dependencies
P=Path(__file__).resolve().parent

def write(n,v): (P/n).write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n')
def prepare():
    font=Path(subprocess.check_output(['fc-match','-f','%{file}','Noto Sans CJK SC'],text=True));write('environment.json',dict(pillow=PIL.__version__,font_sha256=digest(font)))
    index=[dict(file='shot-a.json',start=0,end=126),dict(file='shot-b.json',start=114,end=240)];write('index.json',index)
    for name,start,end,first,last in [('a',0,126,[0,0,960,540],[48,27,864,486]),('b',114,240,[48,27,864,486],[0,0,960,540])]:
        write('shot-'+name+'.json',dict(source=name,start=start,end=end,**{'in':0,'out':72},rate_num=1,rate_den=1,hold=False,crop_from=first,crop_to=last,transition='through_black' if name=='a' else 'dissolve'))
    src={k:dict(path=k+'.mp4',sha256=digest(P/(k+'.mp4')),width=960,height=540,fps=12,frames=72) for k in ('a','b')}
    write('sources.json',dict(sources=src,credit='NASA Johnson  /  ISS CREW EARTH OBSERVATIONS · 2016',titles=['从轨道观察地球','档案镜头切换','地球影像｜国际空间站']))
    plan('plan.json')
def plan(name,override=None):
    index=json.loads((P/'index.json').read_text());p=dict(schema=1,adapter='adapter.py',global_inputs={k:digest(P/k) for k in ('adapter.py','composition.py','footage.py','index.json','sources.json','environment.json','a.mp4','b.mp4')},toolchain=toolchain(),profile=dict(width=1920,height=1080,fps=24,frames=240),segments=[dict(start=a,end_exclusive=b,inputs={k:digest(P/k) for k in dependencies(index,a,b)}) for a,b in [(0,114),(114,126),(126,240)]])
    write(name,p);(P/(name+'.sha')).write_text(hash_obj(p))
if __name__=='__main__':
    if len(sys.argv)>1:plan(sys.argv[1])
    else:prepare()
