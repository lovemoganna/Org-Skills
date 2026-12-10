"""Typed storyboard review gate. Metadata is not proof of aesthetic/media quality."""
import argparse,json,hashlib
from pathlib import Path
from collections import Counter
KINDS={'promo','explainer','documentary','instructional','brand_series'}
ACTIONS={'state_change','interaction','evidence_reveal','tracking','typography','comparison','still','decorative','page_swap'}
SUBSTANTIVE=ACTIONS-{'still','decorative','page_swap'}
SHOTS={'wide','medium','close','macro','graphic','documentary'}
TRANSITIONS={'continuous','object_match','cut','dissolve','fade','page_swap'}
CONCEPTS={'continuous_world','kinetic_type','problem_solution','before_after','ui_journey','product_macro','object_metaphor','living_numbers','single_feature','claim_method_result','rhythmic_collage','evidence_montage','other'}

def require(ok,message):
    if not ok:raise ValueError(message)

def fingerprint(p):
    return {'concept':p['concept'],'actions':[b['action'] for b in p['beats']], 'shots':[b['shot'] for b in p['beats']], 'transitions':[b['transition'] for b in p['beats']], 'opening':p['opening'],'ending':p['ending']}
def inspect(p,promise,prior=None):
    errors=[];warnings=[];fp=None
    try:
        require(p['version']==1 and promise['version']==1,'version mismatch')
        require(p['kind'] in KINDS and p['kind']==promise['kind'],'kind mismatch')
        require(p['mode'] in {'motion_led','static_allowed','semantic_explainer'} and p['mode']==promise['mode'],'mode mismatch')
        require(type(p['frames']) is int and p['frames']>0 and p['frames']==promise['frames'],'frame promise mismatch')
        require(p['concept'] in CONCEPTS and isinstance(p['opening'],str) and p['opening'].strip() and isinstance(p['ending'],str) and p['ending'].strip(),'missing concept or endpoints')
        require(isinstance(p['style'],dict) and all(isinstance(p['style'].get(k),str) and p['style'][k].strip() for k in ('palette_reason','type_reason','motion_signature')),'missing style rationale')
        beats=p['beats'];require(isinstance(beats,list) and beats,'missing beats');pos=0;sub=0;subjects=Counter()
        for b in beats:
            a,z=b['start'],b['end'];require(type(a) is int and type(z) is int and a==pos and a<z<=p['frames'],'invalid coverage');pos=z
            require(b['action'] in ACTIONS and b['shot'] in SHOTS and b['transition'] in TRANSITIONS,'unknown visual vocabulary')
            require(all(isinstance(b.get(k),str) and b[k].strip() for k in ('subject','intent','movement_reason')),'missing beat rationale')
            if b['action'] in SUBSTANTIVE:sub+=z-a
            subjects[b['subject']]+=z-a
        require(pos==p['frames'],'incomplete coverage')
        fp=fingerprint(p);threshold=promise.get('min_substantive_share',0)
        require(type(threshold) in (int,float) and 0<=threshold<=1,'invalid threshold')
        if p['mode']=='motion_led':
            require(threshold>0,'motion-led requires positive locked threshold')
            if sub/p['frames']<threshold:errors.append('substantive motion plan below promise')
            if all(b['action'] in {'page_swap','decorative','still'} for b in beats):errors.append('no substantive motion planned')
        if p['kind']=='promo' and len(beats)>=3 and all(b['transition'] in {'page_swap','fade','dissolve'} for b in beats[1:]):warnings.append('repeated page/fade transitions: inspect actual shots')
        if p['concept']=='continuous_world' and (len(subjects)>1 or any(b['transition'] not in {'continuous','object_match'} for b in beats[1:])):warnings.append('continuity promise requires review: subject or transition changes')
        if prior is not None:
            old=fingerprint(prior);same=[k for k in fp if fp[k]==old[k]]
            if len(same)>=5:warnings.append('similar structural fingerprint; compare actual previous film or justify series continuity')
        return {'status':'blocked' if errors else 'review_required','errors':errors,'warnings':warnings,'fingerprint':fp,'substantive_planned_frame_share':sub/p['frames'],'delivery_verified':False}
    except (KeyError,TypeError,ValueError,AssertionError) as e:return {'status':'blocked','errors':[str(e) or 'invalid input'],'warnings':warnings,'fingerprint':fp,'delivery_verified':False}
if __name__=='__main__':
    q=argparse.ArgumentParser();q.add_argument('promise',type=Path);q.add_argument('direction',type=Path);q.add_argument('--prior',type=Path);a=q.parse_args();read=lambda p:json.loads(p.read_text());r=inspect(read(a.direction),read(a.promise),read(a.prior) if a.prior else None);r['input_sha256']={str(x):hashlib.sha256(x.read_bytes()).hexdigest() for x in [a.promise,a.direction]+([a.prior] if a.prior else [])};print(json.dumps(r,ensure_ascii=False,indent=2));raise SystemExit(2 if r['status']=='blocked' else 0)
