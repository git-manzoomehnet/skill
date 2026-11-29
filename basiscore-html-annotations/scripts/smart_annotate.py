"""Review-gated annotation; original bytes preserved except inserted markers/attributes."""
import argparse,json,re
from pathlib import Path
from html.parser import HTMLParser
from bs4 import BeautifulSoup
from detect_semantics import detect
from validate_annotations import validate

class Offsets(HTMLParser):
    def __init__(self,html):
        super().__init__(convert_charrefs=False); self.html=html; self.lines=[0]+[m.end() for m in re.finditer('\n',html)]; self.nodes=[]; self.stack=[]; self.feed(html); self.close()
    def pos(self):
        l,c=self.getpos(); return self.lines[l-1]+c
    def handle_starttag(self,tag,attrs):
        start=self.pos(); n={'tag':tag,'start':start,'open':start+len(self.get_starttag_text()),'end':None}; self.nodes.append(n)
        if tag in {'area','base','br','col','embed','hr','img','input','link','meta','param','source','track','wbr'}: n['end']=n['open']
        else: self.stack.append(n)
    def handle_startendtag(self,tag,attrs):
        self.handle_starttag(tag,attrs)
        if self.stack and self.stack[-1]['start']==self.pos(): self.stack.pop()['end']=self.nodes[-1]['open']
    def handle_endtag(self,tag):
        if self.stack and self.stack[-1]['tag']==tag:
            self.stack.pop()['end']=self.html.index('>',self.pos())+1

def annotate(html,filename,*,approved=(),target=None,**context):
    semantic=detect(html,filename,**context); manifest={'version':'0.3.0-dev.15','sources':{},'regions':{},'handoffs':{},'generationAllowed':False}; pending=[]; edits=[]; occupied=[]
    soup=BeautifulSoup(html,'html.parser'); nodes=soup.find_all(True); raw=Offsets(html).nodes; candidates=soup.find_all(['section','article','aside','nav','div']); approved=set(approved)
    if re.search(r'<!--\s*BC:|\bdata-bc-',html,re.I): raise ValueError('Existing annotations require manual merge')
    if [n.name for n in nodes]!=[n['tag'] for n in raw]: raise ValueError('Parser mismatch; manual review required')
    offsets={id(n):r for n,r in zip(nodes,raw)}
    for region in semantic['regions']:
        i=region['index']; node=candidates[i]; root=offsets[id(node)]; source=region['sourcePlan']; reason=None
        children=node.find_all(True,recursive=False)
        # Only explicit approved homogeneous direct card groups; no field guesses.
        if i not in approved: reason='region approval required'
        elif target!='server': reason='explicit server target required; client bridge not implemented'
        elif not source: reason='semantic ambiguity'
        elif region['purpose'] not in ('list','related','media'): reason='tree/view prototypes require manual mapping'
        elif len(children)<2 or len({(n.name,tuple(n.get('class',[]))) for n in children})!=1: reason='homogeneous direct prototypes required'
        elif any(n.name in ('script','style','template','input','button','form') for n in children): reason='unsafe prototype'
        elif root['end'] is None or any(offsets[id(n)]['end'] is None for n in children): reason='unclosed markup'
        elif any(root['start']<b and a<root['end'] for a,b in occupied): reason='overlapping region'
        if reason: pending.append({'index':i,'reason':reason,'proposal':region}); continue
        rid=f'auto.region{i}'; sid=f'auto.source{i}'; occupied.append((root['start'],root['end']))
        manifest['sources'][sid]={'target':'server','core':'dbsource','status':'unresolved','output':None,'fields':source.get('documentedFields') or [],'security':None,'contract':{'candidateEndpoint':source['candidateEndpoint'],'parameterCandidates':source['parameterCandidates'],'missing':source['missing']}}
        manifest['regions'][rid]={'target':'server','command':'print','source':sid,'status':'unresolved','previewCount':len(children),'mode':'repeat'}
        edits.extend([(root['start'],f'<!-- BC:START id="{rid}" target="server" command="print" source="{sid}" -->'),(root['open']-1,f' data-bc-region="{rid}"'),(root['end'],f'<!-- BC:END id="{rid}" -->')])
        for j,n in enumerate(children):
            r=offsets[id(n)]; pos=r['open']-1
            if html[pos-1]=='/': pos-=1
            edits.append((pos,' data-bc-role="'+('face' if j==0 else 'mock')+'"'))
    output=html
    for pos,value in sorted(edits,key=lambda x:x[0],reverse=True): output=output[:pos]+value+output[pos:]
    report=validate(output,manifest)
    if not report['ok']: raise ValueError(str(report['errors']))
    return output,manifest,{'semantic':semantic,'pending':pending,'validation':report,'generationAllowed':False,'fieldMappingPending':list(manifest['regions'])}

if __name__=='__main__':
    p=argparse.ArgumentParser(); p.add_argument('html',type=Path); p.add_argument('--out',type=Path,required=True); p.add_argument('--approve',type=int,action='append',default=[]); p.add_argument('--target',choices=['server','client']); p.add_argument('--lid'); a=p.parse_args(); h,m,r=annotate(a.html.read_bytes().decode('utf-8'),a.html.name,approved=a.approve,target=a.target,lid=a.lid); a.out.mkdir(parents=True,exist_ok=True); (a.out/'preview.html').write_bytes(h.encode()); (a.out/'manifest.json').write_text(json.dumps(m,ensure_ascii=False,indent=2)); (a.out/'audit.json').write_text(json.dumps(r,ensure_ascii=False,indent=2))
