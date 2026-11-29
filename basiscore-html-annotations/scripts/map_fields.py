"""Review-gated leaf/attribute mapping; no runtime generation."""
import argparse,json,copy
from pathlib import Path
from bs4 import BeautifulSoup
from smart_annotate import Offsets
from validate_annotations import validate

def map_fields(html, manifest, approved=()):
    if not validate(html,manifest)['ok']: raise ValueError('Invalid input annotations')
    soup=BeautifulSoup(html,'html.parser'); nodes=soup.find_all(True); raw=Offsets(html).nodes
    if [n.name for n in nodes]!=[r['tag'] for r in raw]: raise ValueError('Parser mismatch')
    proposals=[]; pending=[]; edits=[]; m=copy.deepcopy(manifest); approved=set(approved)
    for i,n in enumerate(nodes):
        face=n if n.get('data-bc-role')=='face' else n.find_parent(attrs={'data-bc-role':'face'})
        if face is None or n.find_parent(attrs={'data-bc-role':'mock'}): continue
        root=n if n.has_attr('data-bc-region') else n.find_parent(attrs={'data-bc-region':True})
        if root is None: continue
        rid=root['data-bc-region']; region=m['regions'].get(rid,{})
        if region.get('command') not in ('print','list'): continue
        src=m['sources'].get(region.get('source'),{}); endpoint=src.get('contract',{}).get('candidateEndpoint'); fields=src.get('fields',[])
        media=endpoint=='media/else-list'; listing=endpoint=='basiscore/list'
        if not (media or listing): continue
        cls=' '.join(n.get('class',[])).lower(); pairs=[]
        if n.name in ('h1','h2','h3','h4','h5','h6') and not n.find(True): pairs.append(('data-bc-field','Name' if media else 'title'))
        if n.name=='img' and n.has_attr('src'):
            pairs.append(('data-bc-attr-src',('SmallIMG' if 'thumb' in cls else 'largeIMG') if media else 'image'))
            if n.has_attr('alt'): pairs.append(('data-bc-attr-alt','Name' if media else 'title'))
        if n.name=='a' and n.has_attr('href') and not media: pairs.append(('data-bc-attr-href','link'))
        if media and n.name=='p' and 'description' in cls and not n.find(True): pairs.append(('data-bc-field','Description'))
        for attr,field in pairs:
            if field not in fields or n.has_attr(attr): continue
            key=f'{i}:{attr}'; p={'id':key,'region':rid,'tag':n.name,'attribute':attr,'field':field}; proposals.append(p)
            if key not in approved: pending.append(p); continue
            pos=raw[i]['open']-1
            if html[pos-1]=='/': pos-=1
            edits.append((pos,f' {attr}="{field}"'))
    if approved-{p['id'] for p in proposals}: raise ValueError('Unknown or stale approval')
    out=html
    for pos,value in sorted(edits,key=lambda x:x[0],reverse=True): out=out[:pos]+value+out[pos:]
    m['generationAllowed']=False; report=validate(out,m)
    if not report['ok']: raise ValueError(str(report['errors']))
    return out,m,{'proposals':proposals,'pending':pending,'validation':report,'generationAllowed':False,'manualReview':['conditional faces and filters','view schema properties','tree child slots','media download URLs']}

if __name__=='__main__':
    p=argparse.ArgumentParser(); p.add_argument('html',type=Path); p.add_argument('manifest',type=Path); p.add_argument('--out',type=Path,required=True); p.add_argument('--approve',action='append',default=[]); a=p.parse_args(); h,m,r=map_fields(a.html.read_bytes().decode(),json.loads(a.manifest.read_text()),a.approve); a.out.mkdir(parents=True,exist_ok=True); (a.out/'preview.html').write_bytes(h.encode()); (a.out/'manifest.json').write_text(json.dumps(m,ensure_ascii=False,indent=2)); (a.out/'audit.json').write_text(json.dumps(r,ensure_ascii=False,indent=2))
