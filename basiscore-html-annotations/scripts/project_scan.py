"""Read-only project inventory for the skill's semantic analysis. No inferred CMS IDs."""
import argparse,hashlib,json,re
from collections import defaultdict
from pathlib import Path
from bs4 import BeautifulSoup
from detect_semantics import detect
from dev35_server import module_candidates

def scan(directory):
    pages={}; shared=defaultdict(list)
    for f in sorted(directory.rglob('*.html')):
        body=f.read_text(encoding='utf-8');s=BeautifulSoup(body,'html.parser');name=str(f.relative_to(directory)); lang=s.html.get('lang') if s.html else None
        blocks=[]
        for e in s.select('header,footer,main>section,main>div,body>section,body>div,[role=dialog],nav'):
            classes=e.get('class',[]);h=e.find(['h1','h2','h3']);label=h.get_text(' ',strip=True)[:120] if h else ''
            item={'tag':e.name,'id':e.get('id'),'classes':classes,'heading':label,'images':len(e.select('img')),'links':len(e.select('a'))}
            blocks.append(item)
            # Exact normalized HTML grouping only; variants must be checked against CSS/JS, not merged automatically.
            if e.name in ('header','footer','nav') or e.parent==s.body or e.get('role')=='dialog':
                digest=hashlib.sha256(str(e).encode()).hexdigest();shared[digest].append({'page':name,**item})
        pages[name]={'language':lang,'direction':s.html.get('dir') if s.html else None,'blocks':blocks,'serverModuleCandidates':module_candidates(s),'semanticProposals':[{k:v for k,v in x.items() if k!='sourcePlan'} for x in detect(body,f.name)['regions']], 'imageAudit':{'count':len(s.select('img')),'missingAlt':sum(not x.has_attr('alt') for x in s.select('img')),'missingDimensions':sum(not x.has_attr('width') or not x.has_attr('height') for x in s.select('img'))}}
    return {'pages':pages,'exactCommonCandidates':[x for x in shared.values() if len({y['page'] for y in x})>1],'note':'Review near-identical variants and positioning before CALL. Proposals are not complete annotations.'}
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('front',type=Path);p.add_argument('output',type=Path);a=p.parse_args();a.output.write_text(json.dumps(scan(a.front),ensure_ascii=False,indent=2),encoding='utf8')
