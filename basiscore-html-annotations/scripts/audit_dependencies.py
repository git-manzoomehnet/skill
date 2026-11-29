"""Static, page-local dependency audit. Never rewrites or reorders code."""
import argparse,json,re
from pathlib import Path
from html.parser import HTMLParser
from collections import defaultdict
REF=re.compile(r'\[##([\w-]+\.[\w-]+)(?:\.[^#|]+)?(?:\|[^#]*)?##\]')
SQL=re.compile(r'\[([\w-]+\.[\w-]+)\]')
class Parser(HTMLParser):
    def __init__(self):
        super().__init__(); self.stack=[]; self.producers=[]; self.uses=[]; self.includes=[]; self.opaque=[]
    def handle_starttag(self,tag,attrs):
        a=dict(attrs); line=self.getpos()[0]; target=self.stack[-1][1] if self.stack else 'server'
        if tag=='basis':
            target='client' if (a.get('run') or '').lower()=='atclient' else 'server'
            self.stack.append((a,target,line))
            if a.get('core')=='call': self.includes.append({'file':a.get('file'),'line':line,'target':target})
            if a.get('datamembername'): self.uses.append((target,a['datamembername'],line,None,'datamembername'))
            if a.get('core') in ('api','callback','inlinesource'): self.opaque.append({'core':a.get('core'),'line':line})
        if tag=='member' and self.stack and self.stack[-1][0].get('core')=='dbsource':
            b,target,bl=self.stack[-1]; name=b.get('name'); member=a.get('name')
            if name and member:
                ref=name+'.'+member; key=(target,ref); sig=(tuple(sorted(b.items())),tuple(sorted(a.items())))
                self.producers.append((key,line,sig))
                for val in b.values(): self.refs(val,target,bl,key)
                for k,val in a.items():
                    self.refs(val,target,line,key)
                    if k=='postsql':
                        for r in SQL.findall(val or ''):
                            if r!=ref: self.uses.append((target,r,line,key,'postsql'))
                return
        if not (tag=='basis' and a.get('core')=='dbsource'):
            for val in a.values(): self.refs(val,target,line,None)
    def refs(self,val,target,line,owner):
        for r in REF.findall(val or ''):
            if not r.startswith('cms.'): self.uses.append((target,r,line,owner,'binding'))
    def handle_data(self,data):
        self.refs(data,self.stack[-1][1] if self.stack else 'server',self.getpos()[0],None)
    def handle_endtag(self,tag):
        if tag=='basis' and self.stack: self.stack.pop()
    def handle_startendtag(self,tag,attrs): self.handle_starttag(tag,attrs); self.handle_endtag(tag)
def audit(html):
    p=Parser();p.feed(html); by=defaultdict(list); edges=defaultdict(set); issues=[]
    for key,line,sig in p.producers: by[key].append((line,sig))
    for key,items in by.items():
        if len(items)>1: issues.append({'kind':'duplicate_output' if len({s for _,s in items})==1 else 'conflicting_output','source':list(key),'lines':[l for l,_ in items]})
    for target,ref,line,owner,kind in p.uses:
        key=(target,ref)
        if key not in by:
            issues.append({'kind':'cross_target' if any(k[1]==ref for k in by) else 'unresolved','source':list(key),'line':line})
        elif target=='server' and min(l for l,_ in by[key])>line: issues.append({'kind':'forward_reference','source':list(key),'line':line})
        if owner and key in by: edges[owner].add(key)
    active=set(); done=set(); cycles=set()
    def visit(k,path):
        if k in active: cycles.add(tuple(path[path.index(k):]+[k]));return
        if k in done:return
        active.add(k)
        for n in sorted(edges[k]):visit(n,path+[k])
        active.remove(k);done.add(k)
    for k in sorted(by):visit(k,[])
    return {'outputs':[{'target':k[0],'name':k[1],'lines':[l for l,_ in v]} for k,v in by.items()], 'consumers':[{'target':t,'source':r,'line':l,'owner':o,'kind':k} for t,r,l,o,k in p.uses], 'issues':issues,'cycles':sorted(cycles),'includes':p.includes,'opaqueProducers':p.opaque,'generationAllowed':False,'scopeVerified':False}
if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('html');a.add_argument('--out',required=True);v=a.parse_args();Path(v.out).write_text(json.dumps(audit(Path(v.html).read_text()),ensure_ascii=False,indent=2))
