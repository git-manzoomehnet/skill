#!/usr/bin/env python3
"""Convert a single print/list region into a conservative BasisCore HTML snippet.
Prototype only; requires bs4. Does not build data sources or prove runtime compatibility.
"""
from __future__ import annotations
import argparse,html,re,json
from pathlib import Path
from bs4 import BeautifulSoup
from validate_annotations import validate, TOKEN, PAIR

def build(html_content:str, manifest:dict, region_id:str)->str:
 valid=validate(html_content,manifest)
 if not valid['ok']:raise ValueError('Annotation validation failed: '+'; '.join(valid['errors']))
 r=manifest['regions'][region_id]
 if r.get('parent') or any(x.get('parent')==region_id for x in manifest['regions'].values()):raise ValueError('Nested conversion deferred; annotation only')
 if r.get('faces') is not None:
  from convert_pages import convert
  # Use the shared leaf renderer, retaining legacy single-face behavior.
  from convert_pages import leaf
  start=next(m.end() for m in TOKEN.finditer(html_content) if m.group(1).upper()=='START' and dict((x.group(1),x.group(3)) for x in PAIR.finditer(m.group(2))).get('id')==region_id)
  end=next(m.start() for m in TOKEN.finditer(html_content,start) if m.group(1).upper()=='END')
  return leaf(html_content[start:end],region_id,r,manifest)
 if r['command'] not in ('print','list'):raise ValueError('Only print/list are deterministic in this converter')
 a=None;segment=None;start=None
 for match in TOKEN.finditer(html_content):
  typ=match.group(1).upper();attrs=dict((m.group(1),m.group(3)) for m in PAIR.finditer(match.group(2)))
  if typ=='START' and attrs.get('id')==region_id:start=match.end()
  elif typ=='END' and attrs.get('id')==region_id and start is not None:
   segment=html_content[start:match.start()];break
 if segment is None:raise ValueError('Region not found')
 soup=BeautifulSoup(segment,'html.parser')
 wrapper=soup.select_one('[data-bc-region="'+region_id+'"]')
 prototype=wrapper.select_one('[data-bc-role="face"]')
 if not prototype:raise ValueError('Missing face')
 root_attrs={k:v for k,v in wrapper.attrs.items() if k!='data-bc-region'}
 wrapper_tag=wrapper.name
 face=BeautifulSoup(str(prototype),'html.parser').find()
 for el in [face]+list(face.find_all(True)):
  if el.has_attr('data-bc-field'):
   field=el.attrs.pop('data-bc-field');el.clear();el.append('@'+field+'@')
  for attr in list(el.attrs):
   if attr.startswith('data-bc-attr-'):
    a=attr[len('data-bc-attr-'):];field=el.attrs.pop(attr);el[a]='@'+field+'@'
  el.attrs.pop('data-bc-role',None)
  el.attrs.pop('data-bc-child-slot',None)
 # Remove preview-only art/demo elements. Dynamic product photos must be visible at runtime.
 for el in list(face.find_all(attrs={'data-bc-preview-only':True})):el.decompose()
 for el in [face]+list(face.find_all(True)):
  el.attrs.pop('data-card-name',None)
  if el.name=='img' and el.get('src','').startswith('@'):
   classes=el.get('class',[])
   el['class']=[c for c in classes if c!='art-pixel']+['product-photo']
 face_html=str(face)
 astring=''.join(f' {k}="{html.escape(" ".join(v) if isinstance(v,list) else str(v),quote=True)}"' for k,v in root_attrs.items())
 # Keep only stable wrapper; any static toolbar / section heading needs manual layout spec.
 layout=f'<{wrapper_tag}{astring}>@child</{wrapper_tag}>'
 core=r['command'];src=manifest['sources'][r['source']]['output'];run=' run="atclient"' if r['target']=='client' else ''
 return (f'<!-- GENERATED PROTOTYPE: {region_id}; requires a configured source -->\n'
         f'<basis core="{core}" datamembername="{src}"{run}>\n'
         f'  <layout>{layout}</layout>\n'
         f'  <face>\n{face_html}\n  </face>\n</basis>\n')

def main():
 ap=argparse.ArgumentParser();ap.add_argument('html');ap.add_argument('--manifest',required=True);ap.add_argument('--region',required=True);ap.add_argument('--output');args=ap.parse_args()
 s=build(Path(args.html).read_text(encoding='utf8'),json.loads(Path(args.manifest).read_text(encoding='utf8')),args.region)
 if args.output:Path(args.output).write_text(s,encoding='utf8')
 else:print(s)
if __name__=='__main__':main()
