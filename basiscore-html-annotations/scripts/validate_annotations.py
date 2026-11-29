#!/usr/bin/env python3
"""Static checker for *proposed* BasisCore HTML annotation standard v0.2.0.
Does NOT execute BasisCore client or compile BasisCore server pages.
"""
from __future__ import annotations
import argparse
from html.parser import HTMLParser
import json
import re
from pathlib import Path

TOKEN = re.compile(r'<!--\s*BC:(START|END)\s+([^\r\n]*?)\s*-->',re.I)
PAIR = re.compile(r'([a-zA-Z][a-zA-Z0-9_-]*)\s*=\s*(["\'])(.*?)\2')
ID_RE=re.compile(r'^[A-Za-z][A-Za-z0-9_.-]*$')
REGISTRY_PATH=Path(__file__).resolve().parents[1]/'references'/'command-registry.json'
def load_registry():
 registry=json.loads(REGISTRY_PATH.read_text(encoding='utf8'))['commands']
 if not registry or any(not isinstance(v,dict) or type(v.get('allowsChildren')) is not bool for v in registry.values()):
  raise ValueError('Invalid command registry: allowsChildren must be boolean')
 return registry
REPEAT={'print','list','repeater'}
SOURCE_CONSUMERS={'print','list','tree','view','chart','repeater','callback'}
CLIENT_ONLY={'chart','callback','input','select','form','schema','schemalist','schemauploader','cookie'}

class ChunkParser(HTMLParser):
 def __init__(self):
  super().__init__(convert_charrefs=True);self.stack=[];self.nodes=[];self.errors=[];self.comments=[]
 def handle_comment(self,data):
  self.comments.append((data,tuple(self.stack)))
 def handle_starttag(self,tag,attrs):
  attr=dict(attrs)
  self.nodes.append((tag,attr, tuple(x[0] for x in self.stack)))
  if tag not in {'area','base','br','col','embed','hr','img','input','link','meta','param','source','track','wbr'}:self.stack.append((tag,attr))
 def handle_startendtag(self,tag,attrs):self.nodes.append((tag,dict(attrs),tuple(x[0] for x in self.stack)))
 def handle_endtag(self,tag):
  if self.stack and self.stack[-1][0]==tag:self.stack.pop()
  elif tag in {'area','base','br','col','embed','hr','img','input','link','meta','param','source','track','wbr'}:return
  else:self.errors.append('Unmatched closing '+tag)

def validate(html:str,manifest:dict)->dict:
 registry=load_registry();KNOWN=set(registry)
 errors=[];warnings=[];info={};sources=manifest.get('sources',{});regions=manifest.get('regions',{})
 if manifest.get('version') not in {'0.2.0','0.3.0-dev.1','0.3.0-dev.2','0.3.0-dev.3','0.3.0-dev.4','0.3.0-dev.5','0.3.0-dev.6','0.3.0-dev.7','0.3.0-dev.8','0.3.0-dev.9','0.3.0-dev.10','0.3.0-dev.11','0.3.0-dev.12','0.3.0-dev.13','0.3.0-dev.14','0.3.0-dev.15','0.3.0-dev.25','0.3.0-dev.26','0.3.0-dev.27','0.3.0-dev.28','0.3.0-dev.29','0.3.0-dev.30','0.3.0-dev.31'}:errors.append('Unsupported manifest version')
 if not re.search(r'<!doctype\s+html\s*>',html,re.I):warnings.append('Preview has no <!doctype html>')
 marks=list(TOKEN.finditer(html));stack=[];spans={};seen=set();parents={};children={}
 for m in marks:
  typ=m.group(1).upper();a={x.group(1):x.group(3) for x in PAIR.finditer(m.group(2))};id=a.get('id')
  if not id or not ID_RE.match(id):errors.append('Missing/invalid marker id at offset '+str(m.start()));continue
  if typ=='START':
   if id in seen:errors.append('Duplicate region ID: '+id)
   seen.add(id);parent=stack[-1][0] if stack else None;parents[id]=parent
   if a.get('parent')!=parent:errors.append(f'{id}: marker parent must match enclosing region {parent}')
   if stack:
    parent_cmd=stack[-1][1].get('command')
    if not registry.get(parent_cmd,{}).get('allowsChildren',False):errors.append(f'{id}: parent command {parent_cmd} ({parent}) does not allow nested regions')
   if stack and registry.get(parent_cmd,{}).get('childTargets') and stack[-1][1].get('target') not in registry[parent_cmd]['childTargets']:errors.append(f'{id}: parent command {parent_cmd} target does not allow nested regions')
   stack.append((id,a,m.end(),m.start()))
  else:
   if not stack:errors.append('END without START: '+id);continue
   if id!=stack[-1][0]:errors.append('Mismatched marker end: '+id+' expected '+stack[-1][0]);continue
   _,attrs,start,outer_start=stack.pop()
   spans[id]=(attrs,html[start:m.start()]);children.setdefault(id,[])
   if stack:children.setdefault(stack[-1][0],[]).append((outer_start,m.end()))
   # Mask descendants for local field/role ownership while retaining HTML shell.
   chunk=html[start:m.start()]
   for lo,hi in sorted(children[id],reverse=True):chunk=chunk[:lo-start]+chunk[hi-start:]
   spans[id]=(attrs,chunk)
 for id,*_ in stack:errors.append('Unclosed BC:START '+id)
 # Check that each marker pair encloses a complete DOM subtree, and children are inside parent root.
 dom=ChunkParser();dom.feed(html);contexts={}
 for comment,context in dom.comments:
  match=TOKEN.fullmatch('<!--'+comment+'-->')
  if not match:continue
  attrs={x.group(1):x.group(3) for x in PAIR.finditer(match.group(2))};rid=attrs.get('id')
  if match.group(1).upper()=='START':
   contexts[rid]=context
   parent=parents.get(rid)
   if parent and not any((at.get('data-bc-region')==parent or (regions.get(parent,{}).get('command')=='call' and regions.get(parent,{}).get('callParts',0)>1 and at.get('data-bc-call-part')==parent)) for _,at in context):errors.append(f'{rid}: child outside parent HTML root')
  elif rid in contexts and contexts[rid]!=context:errors.append(f'{rid}: markers cross HTML element boundaries')
 for r in regions:
  if r not in spans:errors.append('Manifest region missing from HTML: '+r)
 for rid,(a,chunk) in spans.items():
  r=regions.get(rid)
  if not r:errors.append('HTML region missing in manifest: '+rid);continue
  if r.get('parent')!=parents[rid]:errors.append(f'{rid}: manifest parent differs from HTML')
  if parents[rid] and manifest.get('version')=='0.2.0':errors.append(f'{rid}: nested regions require new manifest version')
  if r.get('command')=='call' and manifest.get('version') in {'0.3.0-dev.1','0.3.0-dev.2','0.3.0-dev.3','0.3.0-dev.4','0.3.0-dev.5','0.3.0-dev.6','0.3.0-dev.7','0.3.0-dev.8','0.3.0-dev.9','0.3.0-dev.10','0.3.0-dev.11','0.3.0-dev.12','0.3.0-dev.13','0.3.0-dev.14','0.3.0-dev.15'} and not r.get('fragment'):errors.append(f'{rid}: missing planned fragment')
  target=a.get('target');cmd=a.get('command');src=a.get('source')
  if target not in {'client','server'}:errors.append(f'{rid}: target must be client or server')
  if cmd not in KNOWN:errors.append(f'{rid}: unknown command {cmd}')
  if target!=r.get('target'):errors.append(f'{rid}: target differs from manifest')
  if cmd!=r.get('command'):errors.append(f'{rid}: command differs from manifest')
  if src!=r.get('source'):errors.append(f'{rid}: source differs from manifest')
  if cmd in SOURCE_CONSUMERS and not src:errors.append(f'{rid}: missing required source')
  if cmd in CLIENT_ONLY and target=='server':errors.append(f'{rid}: command {cmd} lacks established server support')
  if src:
   if src not in sources:errors.append(f'{rid}: unknown source {src}')
   else:
    s=sources[src];s_target=s.get('target')
    if target=='server' and s_target!='server':errors.append(f'{rid}: server region cannot consume {s_target} source')
    if target=='client' and s_target=='server':
     bridges=manifest.get('handoffs',{}).get('serverToClient',[])
     if not any(b.get('source')==src and b.get('region')==rid for b in bridges):errors.append(f'{rid}: client/server boundary needs declared bridge')
    if s.get('status')!='integrated':warnings.append(f'{rid}: source {src} NOT integrated')
  p=ChunkParser()
  try:p.feed(chunk)
  except Exception as e:errors.append(f'{rid}: HTML parse error {e}')
  roots=[x for x in p.nodes if x[1].get('data-bc-region')==rid]
  if len(roots)!=1:errors.append(f'{rid}: expected exactly one data-bc-region root; got {len(roots)}')
  if r.get('callParts') is not None:
   parts=r['callParts']; tops=[x for x in p.nodes if not x[2]]
   if cmd!='call' or not isinstance(parts,int) or parts<2 or len(tops)!=parts or not tops or tops[0][1].get('data-bc-region')!=rid or any(x[1].get('data-bc-call-part')!=rid for x in tops[1:]):errors.append(f'{rid}: invalid multi-root CALL range')
  if r.get('printParts') is not None:
   tops=[x for x in p.nodes if not x[2]]
   if cmd!='print' or len(tops)!=r['printParts'] or len(tops)<2 or tops[0][1].get('data-bc-region')!=rid or any(x[1].get('data-bc-print-part')!=rid and x[1].get('data-bc-preview-only')!=rid for x in tops[1:]):errors.append(f'{rid}: invalid multi-root PRINT range')
  roles=[x for x in p.nodes if x[1].get('data-bc-role')];labels=[x[1]['data-bc-role'] for x in roles]
  if (cmd in REPEAT and not (cmd=='repeater' and target=='server')) or (cmd=='print' and r.get('mode')=='single'):
   faces=[x for x in roles if x[1]['data-bc-role']=='face']
   multi=r.get('faces') is not None
   if not multi:
    if len(faces)!=1:errors.append(f'{rid}: expected one face, got {len(faces)}')
    if any('data-bc-face-id' in x[1] or 'data-bc-filter' in x[1] for x in faces):errors.append(f'{rid}: explicit faces manifest required')
    if len(faces)==1 and any(x[0]!=faces[0][0] for x in roles if x[1]['data-bc-role']=='mock'):errors.append(f'{rid}: mock tag mismatch')
   else:
    declared=r['faces']; actual=[{'id':x[1].get('data-bc-face-id'),'filter':x[1].get('data-bc-filter')} for x in faces]
    if cmd not in {'print','list'}:errors.append(f'{rid}: multi-face command not verified')
    if not isinstance(declared,list) or not declared or actual!=declared:errors.append(f'{rid}: face declarations differ from HTML order/filters')
    ids=[x['id'] for x in actual];filters=[x['filter'] for x in actual]
    if not ids or any(not x or not ID_RE.fullmatch(x) for x in ids) or len(set(ids))!=len(ids):errors.append(f'{rid}: invalid/duplicate face IDs')
    if any(x is not None and not x.strip() for x in filters) or len(set(filters))!=len(filters):errors.append(f'{rid}: empty/duplicate face filters')
    if len(faces)>1 and None in filters:errors.append(f'{rid}: unfiltered multi-face behavior requires manual mapping')
    if r.get('mode')=='single' and len(faces)>1:errors.append(f'{rid}: single mode cannot have multiple faces')
    for x in roles:
     if x[1]['data-bc-role']=='mock' and x[1].get('data-bc-face-ref') not in ids:errors.append(f'{rid}: mock needs valid face reference')
    warnings.append(f'{rid}: filter semantics and coverage require runtime verification')
   if any(x not in {'face','mock'} for x in labels):errors.append(f'{rid}: unsupported face/mock roles')
  if cmd=='repeater' and target=='server':
   if not r.get('scopeName'):errors.append(f'{rid}: server repeater missing scopeName')
   if labels:errors.append(f'{rid}: server repeater uses body, not faces')
  if cmd in REPEAT and not (cmd=='repeater' and target=='server') and r.get('previewCount') is not None:
   rendered=labels.count('face')+labels.count('mock')
   if rendered!=r['previewCount']:errors.append(f'{rid}: previewCount {r["previewCount"]} does not match {rendered} static items')
  if cmd=='view':
   for level in ['face-level-1','face-level-2']:
    if labels.count(level)<1 or (target!='server' and labels.count(level)!=1):errors.append(f'{rid}: requires exactly one {level}')
   if not r.get('groupcol'):errors.append(f'{rid}: missing groupcol')
  if cmd=='tree':
   if labels.count('face')<1 or (target!='server' and labels.count('face')!=1):errors.append(f'{rid}: tree requires one prototype face')
   if not any('data-bc-child-slot' in x[1] for x in p.nodes):errors.append(f'{rid}: tree requires child slot')
   for k in ('idcol','parentidcol','nullvalue'):
    if k not in r:errors.append(f'{rid}: tree missing {k}')
  if cmd=='chart':
   for k in ['chartType','x','y']:
    if not r.get(k):errors.append(f'{rid}: chart missing {k}')
  if cmd in ('input','select','form'):
   if not r.get('publishes'):errors.append(f'{rid}: client event command missing publishes')
  for tag,attr,ancestors in p.nodes:
   for key,val in attr.items():
    if manifest.get('version') in ('0.3.0-dev.30','0.3.0-dev.31') and (key.startswith('data-bc-template-') or re.fullmatch(r'data-bc-text-template(?:-\d+)?',key)):
     from dev30_policy import fields as template_fields
     fs=template_fields(val)
     if not src or not fs or any(f.lower() not in {x.lower() for x in sources.get(src,{}).get('fields',[])} for f in fs):errors.append(f'{rid}: invalid template {val}')
    if key=='data-bc-field' or key.startswith('data-bc-attr-') or re.fullmatch(r'data-bc-text-\d+',key):
     if not src:errors.append(f'{rid}: field binding without source on {tag}');continue
     if val not in sources.get(src,{}).get('fields',[]):errors.append(f'{rid}: unknown field {val} for source {src}')
  info[rid]={'parent':parents[rid],'target':target,'command':cmd,'source':src,'faces':labels.count('face'),'mocks':labels.count('mock'),'status':r.get('status')}
 for sid,s in sources.items():
  if s.get('target') not in {'client','server'}:errors.append('Source '+sid+': no target')
  if s.get('status') not in {'unresolved','annotated','integrated'}:errors.append('Source '+sid+': invalid status')
  if s.get('target')=='server' and s.get('core')=='api':warnings.append('Source '+sid+': server API requires runtime verification')
  if s.get('security')=='authenticated' and s.get('target')=='client':warnings.append('Source '+sid+': authenticated client API requires runtime auth/CORS checks')
 for location in (['header','footer'] if manifest.get('version') in {'0.3.0-dev.4','0.3.0-dev.5','0.3.0-dev.6','0.3.0-dev.7','0.3.0-dev.8','0.3.0-dev.9','0.3.0-dev.10','0.3.0-dev.11','0.3.0-dev.12','0.3.0-dev.13','0.3.0-dev.14','0.3.0-dev.15'} else ['header'] if manifest.get('version')=='0.3.0-dev.3' else []):
  decisions=manifest.get(location+'MenuDecisions',[]);seen_decisions=set()
  for d in decisions:
   rid=d.get('region');header=d.get(location);status=d.get('status')
   if rid in seen_decisions:errors.append(f'{rid}: duplicate menu decision')
   seen_decisions.add(rid)
   if regions.get(header,{}).get('command')!='call':errors.append(f'{rid}: menu decision requires CALL')
   if status not in {'dynamic','static','pending'} or type(d.get('hasSubmenu')) is not bool:errors.append(f'{rid}: invalid header menu decision')
   if status=='dynamic':
    if not d.get('hasSubmenu') or rid not in regions or regions[rid].get('command') not in {'print','tree'}:errors.append(f'{rid}: dynamic submenu requires existing submenu and PRINT/TREE region')
    ancestor=parents.get(rid);visited=set()
    while ancestor and ancestor!=header and ancestor not in visited:
     visited.add(ancestor);ancestor=parents.get(ancestor)
    if ancestor!=header:errors.append(f'{rid}: dynamic submenu outside owning CALL')
   elif rid in regions:errors.append(f'{rid}: static/pending submenu must not be annotated')
   if status=='pending':warnings.append(f'{rid}: submenu decision pending owner confirmation')
 if manifest.get('version') in ('0.3.0-dev.27','0.3.0-dev.28','0.3.0-dev.29','0.3.0-dev.30','0.3.0-dev.31'):
  try:
   from header_parts import collect
   collect(html,manifest)
   if any(r.get('fragment') in ('menu.inc','cursor.inc','search-modal.inc','search.inc') for r in regions.values() if r.get('command')=='call' and any(x.get('fragment')=='header.inc' for x in regions.values())):errors.append('Header UI must use one header.inc CALL')
   for rid,r in regions.items():
    if r.get('command')=='call' and r.get('parent') and regions.get(r['parent'],{}).get('fragment')=='header.inc':errors.append(rid+': nested CALL in header.inc')
  except ValueError as e:errors.append(str(e))
 return {'ok':not errors,'errors':errors,'warnings':warnings,'regions':info,'regionCount':len(info),'sourceCount':len(sources)}

def main():
 a=argparse.ArgumentParser();a.add_argument('html');a.add_argument('--manifest',required=True);a.add_argument('--json',action='store_true');args=a.parse_args()
 r=validate(Path(args.html).read_text(encoding='utf8'),json.loads(Path(args.manifest).read_text(encoding='utf8')))
 if args.json:print(json.dumps(r,ensure_ascii=False,indent=2))
 else:
  print('PASS' if r['ok'] else 'FAIL', r['regionCount'],'regions /',r['sourceCount'],'sources')
  for e in r['errors']:print('ERROR:',e)
  for w in r['warnings']:print('WARNING:',w)
 raise SystemExit(0 if r['ok'] else 1)
if __name__=='__main__':main()
