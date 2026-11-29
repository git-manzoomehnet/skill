"""Conservative DBSource draft builder. Never inserts code into a page."""
import json,re,argparse
from pathlib import Path
from xml.etree.ElementTree import Element,SubElement,tostring
from plan_data_source import REGISTRY,plan

def build(requests):
    registry=json.loads(REGISTRY.read_text()); groups={}; blocked=[]; bindings={}; seen=set()
    for item in requests:
        key=item['id']
        if key in seen: raise ValueError('Duplicate source ID: '+key)
        seen.add(key)
        p=plan(**item['plan']); spec=registry['endpoints'].get(p['candidateEndpoint'],{}); reasons=list(p['missing'])
        # Runtime confirmation is never silently waived; drafts only.
        reasons=[r for r in reasons if r!='runtime syntax confirmation']
        params=spec.get('parameters',{}); basis=dict(params.get('basis',{}).get('fixed',{})); member=dict(params.get('member',{}).get('fixed',{}))
        candidates={k:v for k,v in p['parameterCandidates'].items() if v is not None}
        extra=item.get('options',{})
        for k,v in extra.items():
            if k in p['parameterCandidates'] or k not in params.get('basis',{}).get('optional',[])+params.get('member',{}).get('optional',[]): reasons.append('unsupported option: '+k)
            else: candidates[k]=v
        for side,dest in [('basis',basis),('member',member)]:
            rules=params.get(side,{})
            for k in rules.get('required',[])+rules.get('optional',[]):
                if k=='name': continue
                v=candidates.get(k)
                if v is None or v=='':
                    if k in rules.get('required',[]): reasons.append('missing '+side+'.'+k)
                    continue
                if type(v) not in (str,int) or (k in ('usedforid','parentid','catid','ownerid','brandid') and not re.fullmatch(r'[1-9]\d*(?:,[1-9]\d*)*' if k=='usedforid' and p['purpose']=='media' else r'[1-9]\d*',str(v))): reasons.append('invalid '+k); continue
                if k in ('perpage','pageno') and not re.fullmatch(r'[1-9]\d*',str(v)): reasons.append('invalid '+k); continue
                dest[k]=str(v)
        if not item.get('scope'): reasons.append('explicit scope required')
        if reasons:
            blocked.append({'id':key,'reasons':sorted(set(reasons))}); continue
        groupkey=(item['scope'],tuple(sorted(basis.items())))
        if groupkey not in groups: groups[groupkey]=(f'db{len(groups)+1}',basis,{})
        name,basis,members=groups[groupkey]; mk=tuple(sorted(member.items()))
        if mk not in members: members[mk]=(f'm{len(members)+1}',member)
        bindings[key]=name+'.'+members[mk][0]
    drafts=[]
    for (scope,_),(name,basis,members) in groups.items():
        root=Element('basis',dict(basis,name=name))
        for mn,attrs in members.values(): SubElement(root,'member',dict(attrs,name=mn))
        drafts.append({'scope':scope,'code':tostring(root,encoding='unicode'),'status':'draft_unverified'})
    return {'drafts':drafts,'blocked':blocked,'bindings':bindings,'generationAllowed':False}

if __name__=='__main__':
    ap=argparse.ArgumentParser(); ap.add_argument('input'); ap.add_argument('output'); args=ap.parse_args(); Path(args.output).write_text(json.dumps(build(json.loads(Path(args.input).read_text())),ensure_ascii=False,indent=2))
