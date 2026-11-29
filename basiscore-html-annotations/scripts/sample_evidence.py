"""Review-only extraction of actual producer declarations and exact duplicate members."""
from html.parser import HTMLParser
import json, argparse
class Parser(HTMLParser):
    def __init__(self):
        super().__init__(); self.sources=[]; self.stack=[]
    def handle_starttag(self,tag,attrs):
        a=dict(attrs)
        if tag=='basis':
            source=None
            if a.get('core')=='dbsource':
                source={'basis':a,'members':[]}; self.sources.append(source)
            self.stack.append(source)
        elif tag=='member' and self.stack and self.stack[-1] is not None:
            self.stack[-1]['members'].append(a)
    def handle_endtag(self,tag):
        if tag=='basis' and self.stack: self.stack.pop()
    def handle_startendtag(self,tag,attrs):
        self.handle_starttag(tag,attrs); self.handle_endtag(tag)
def inspect(html):
    p=Parser(); p.feed(html); groups={}; outputs={}; conflicts=[]
    for s in p.sources:
        a=s['basis']; key=tuple(sorted((k,v) for k,v in a.items() if k!='name'))
        g=groups.setdefault(key,{'basis':dict(key),'members':[]})
        for m in s['members']:
            ref=a.get('name','')+'.'+m.get('name',''); signature=(key,tuple(sorted((k,v) for k,v in m.items() if k!='name')))
            if ref in outputs and outputs[ref]!=signature: conflicts.append(ref)
            outputs[ref]=signature
            g['members'].append({'output':ref,'attributes':m})
    return {'sources':p.sources,'candidateGroups':list(groups.values()),'conflictingOutputs':sorted(set(conflicts)),'generationAllowed':False,'scopeVerified':False}
if __name__=='__main__':
    ap=argparse.ArgumentParser(); ap.add_argument('input'); args=ap.parse_args(); print(json.dumps(inspect(open(args.input,encoding='utf-8').read()),ensure_ascii=False,indent=2))
