"""Check evidence-bound pair review. Self-reported judgments, never release authorization."""
import argparse,hashlib,json,math,re
from pathlib import Path

def require(ok,msg):
    if not ok: raise ValueError(msg)
def digest(path):
    with Path(path).open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def validate_manifest(path,expected,verify_media=True):
    path=Path(path);require(isinstance(expected,str) and re.fullmatch('[0-9a-f]{64}',expected) and digest(path)==expected,'untrusted manifest')
    m=json.loads(path.read_text());require(m.get('schema')==1 and isinstance(m.get('session'),str),'manifest schema')
    media=m['media'];pairs=m['pairs'];require(isinstance(media,dict) and isinstance(pairs,list) and pairs,'empty comparison')
    for token,v in media.items():
        require(re.fullmatch('[0-9a-f]{12}',token) and v['file']=='media/'+token+'.mp4','invalid media path')
        require(type(v['frames']) is int and v['frames']>0 and type(v['duration']) in (int,float) and v['duration']>0 and math.isfinite(v['duration']),'invalid media profile')
        require(re.fullmatch('[0-9a-f]{64}',v['sha256']),'invalid media digest')
        require(v['audio_sha256'] is None or re.fullmatch('[0-9a-f]{64}',v['audio_sha256']),'invalid audio digest')
        if verify_media:
            p=(path.parent/v['file']).resolve();require(p.is_relative_to(path.parent.resolve()) and p.is_file() and digest(p)==v['sha256'],'media digest mismatch')
    seen=set()
    for p in pairs:
        t=p['tokens'];require(isinstance(p['id'],str) and p['id'] not in seen,'duplicate pair');seen.add(p['id'])
        require(isinstance(t,list) and len(t)==2 and len(set(t))==2 and all(x in media for x in t),'invalid pair tokens')
        a,b=[media[x] for x in t];require(a['duration']==b['duration']==p['duration'] and a['frames']==b['frames'] and a['audio_sha256']==b['audio_sha256'] and type(p['audio']) is bool and p['audio']==(a['audio_sha256'] is not None),'incomparable media')
        require(isinstance(p['axes'],list) and p['axes'] and len(set(p['axes']))==len(p['axes']) and all(isinstance(x,str) and x for x in p['axes']),'invalid axes')
    return m

def assess(m,expected,response):
    require(response.get('schema')==1 and response.get('manifest_sha256')==expected and response.get('session')==m['session'],'response binding mismatch')
    require(response.get('origin') in ('human_self_report','synthetic_test','model_review'),'invalid origin')
    require(isinstance(response.get('reviewer_id'),str) and 1<=len(response['reviewer_id'].strip())<=80,'reviewer id missing')
    require(isinstance(response.get('device'),str) and 1<=len(response['device'].strip())<=100,'device missing')
    r=response.get('pairs');require(isinstance(r,list),'missing pair responses');ids=[x['id'] for x in r];require(len(ids)==len(set(ids)) and set(ids)=={p['id'] for p in m['pairs']},'missing or duplicate pair response')
    choices={'A','B','tie','uncertain'};by_id={p['id']:p for p in m['pairs']};results=[];flags=[]
    for x in r:
        p=by_id[x['id']];order=x['order'];require(isinstance(order,list) and len(order)==2 and set(order)==set(p['tokens']),'wrong presentation order')
        require(type(x.get('watched_both')) is bool and type(x.get('heard_both')) is bool,'missing exposure declaration')
        axes=x['axes'];overall=x['overall'];require(isinstance(axes,dict) and set(axes)==set(p['axes']) and all(v in choices for v in axes.values()) and overall in choices,'invalid judgments')
        if overall!='uncertain' or any(v!='uncertain' for v in axes.values()):
            require(x['watched_both'] and (not p['audio'] or x['heard_both']),'exposure incomplete')
        chosen=overall in ('A','B') or any(v in ('A','B') for v in axes.values())
        note=x.get('note');require(isinstance(note,str) and len(note)<=1000,'invalid note')
        t=x.get('time_seconds');require(t is None or (type(t) in (int,float) and math.isfinite(t) and 0<=t<p['duration']),'invalid evidence timestamp')
        require(not chosen or (t is not None and bool(note.strip())),'preference needs evidence time and reason')
        same=m['media'][order[0]]['sha256']==m['media'][order[1]]['sha256']
        if same and chosen:flags.append({'pair':p['id'],'reason':'preference_on_byte_identical_control; repeat or inspect viewing conditions'})
        if overall=='uncertain':flags.append({'pair':p['id'],'reason':'abstained'})
        decode=lambda v:order[0] if v=='A' else order[1] if v=='B' else v
        results.append({'pair':p['id'],'overall':decode(overall),'axes':{k:decode(v) for k,v in axes.items()},'time_seconds':t,'note':note,'byte_identical':same})
    return {'status':'review_required','delivery_verified':False,'review_origin':response['origin'],'identity_verified':False,'human_self_report_count':int(response['origin']=='human_self_report'),'independent_human_count':None,'flags':flags,'results':results,'scope':'structured self-report only; no automatic aesthetic or release acceptance'}

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('manifest',type=Path);p.add_argument('response',type=Path);p.add_argument('--expected',required=True);a=p.parse_args();m=validate_manifest(a.manifest,a.expected);print(json.dumps(assess(m,a.expected,json.loads(a.response.read_text())),ensure_ascii=False,indent=2))
