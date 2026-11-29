#!/usr/bin/env python3
"""Multi-page, bottom-up conversion. Output is a non-deployable blueprint."""
import argparse, json, re, html
from pathlib import Path
from bs4 import BeautifulSoup, Tag, NavigableString
from validate_annotations import validate, TOKEN, PAIR

def clean(s):
    return re.sub(r'\sdata-bc-[\w-]+(?:\s*=\s*(?:"[^"]*"|\'[^\']*\'|[^\s>]+))?', '', s)

def leaf(segment, rid, r, manifest, strict_server=False):
    soup=BeautifulSoup(segment,'html.parser')
    root=soup.find(attrs={'data-bc-region':rid})
    faces=[root] if root.get('data-bc-role')=='face' else root.find_all(attrs={'data-bc-role':'face'})
    if not faces: raise ValueError(f'{rid}: missing face')
    container=faces[0].parent if r.get('allowNestedLayout') and faces[0] is not root else root
    if any(f is not root and f.parent is not container for f in faces): raise ValueError(f'{rid}: faces must share layout container')
    original=str(root); rendered=[]
    token=lambda field: '@'+field+('' if strict_server else '@')
    if faces[0] is not root and (strict_server or len(faces)>1):
        items=[x for x in container.children if isinstance(x,Tag) or str(x).strip()]
        positions=[i for i,x in enumerate(items) if isinstance(x,Tag) and x.get('data-bc-role') in ('face','mock')]
        if positions != list(range(min(positions),max(positions)+1)): raise ValueError(f'{rid}: interleaved static layout requires manual mapping')
    for face in faces:
        filt=face.get('data-bc-filter');raw_face=None
        for el in [face]+list(face.find_all(True)):
            from text_binding import apply
            apply(el,token)
            if el.has_attr('data-bc-field'):
                field=el['data-bc-field']
                if strict_server and el.get('data-bc-replace-element')=='true':
                    if el is face:raw_face=token(field)
                    else:el.replace_with(NavigableString(token(field)))
                    continue
                if el.find(True): raise ValueError(f'{rid}: mixed markup field requires manual mapping')
                el.clear();el.append(token(field))
            for k in list(el.attrs):
                if k.startswith('data-bc-attr-'): el[k[13:]]=token(el[k])
                if k.startswith('data-bc-template-') and strict_server: el[k[17:]]=el[k]
                if k in ('data-bc-image-width','data-bc-image-height') and strict_server:el[k[14:]]=el[k]
        if strict_server and r.get('navigationRootKey'):
            # Category links are repeated path items, not the final Show object.
            for el in [face]+list(face.find_all(True)):el.attrs.pop('aria-current',None)
        for el in list(face.find_all(attrs={'data-bc-preview-only':True})): el.decompose()
        attr='' if filt is None else ' filter="'+html.escape(filt,quote=True)+'"'
        if strict_server and filt in ('odd','even'):
            if r['command']!='list': raise ValueError(f'{rid}: rowtype not documented for this command')
            attr=' rowtype="'+filt+'"'
        siblings=''.join(clean(str(n)) for n in soup.find_all(attrs={'data-bc-print-part':rid})) if r.get('printParts') else ''
        rendered.append('<face'+attr+'>'+(raw_face if raw_face is not None else clean(str(face)))+siblings+'</face>')
    if faces[0] is root: layout='@child'
    else:
        faces[0].replace_with(NavigableString('@child'))
        for face in faces[1:]: face.decompose()
        for mock in list(root.find_all(attrs={'data-bc-role':'mock'})): mock.decompose()
        layout=clean(str(root))
    src=manifest['sources'][r['source']]['output']
    run=' run="atclient"' if r['target']=='client' else ''
    face_code=''.join(rendered)
    code=f'<basis core="{r["command"]}" datamembername="{html.escape(src,quote=True)}"{run}><layout>{layout}</layout>{face_code}</basis>'
    if r.get('printParts'):
        code=code.replace('<layout>@child</layout>','',1)
        if len(faces)!=1 or faces[0] is not root:raise ValueError('Multi-root PRINT requires a single root prototype')
        for n in soup.find_all(attrs={'data-bc-print-part':rid}):n.decompose()
        return code
    return str(soup).replace(str(root),code,1)

def convert(pages, strict_server=False):
    outputs={}; audit=[]
    def put(name,body):
        if name in outputs and outputs[name]!=body: raise ValueError('Conflicting output: '+name)
        outputs[name]=body
    for name, content, manifest in pages:
        if not re.fullmatch(r'[\w.-]+\.html',name): raise ValueError('Invalid page name: '+name)
        v=validate(content,manifest)
        if not v['ok']: raise ValueError('; '.join(v['errors']))
        from header_parts import collect
        header_parts=collect(content,manifest)
        stack=[]; nodes=[]
        for m in TOKEN.finditer(content):
            a={x.group(1):x.group(3) for x in PAIR.finditer(m.group(2))}
            if m.group(1).upper()=='START':
                n=[a['id'],m.start(),m.end(),None,None,[]];(stack[-1][5] if stack else nodes).append(n);stack.append(n)
            else:
                n=stack.pop();n[3]=m.start();n[4]=m.end()
        # A relocated part stays in its original preview location. Render its
        # own dynamic regions, then append raw rendered markup to the owning INC.
        from smart_annotate import Offsets
        dom=BeautifulSoup(content,'html.parser');raw=Offsets(content).nodes;tags=dom.find_all(True)
        detached={};consumed=set()
        if any(r.get('detachedParts') for r in manifest['regions'].values()):
            if [x.name for x in tags]!=[x['tag'] for x in raw]:raise ValueError('Detached part parser mismatch')
            offsets={id(t):v for t,v in zip(tags,raw)}
            for owner,r in manifest['regions'].items():
                for part in r.get('detachedParts',[]):
                    found=dom.find_all(attrs={'data-bc-detached-part':part['id']})
                    if len(found)!=1 or found[0].parent is not dom.body:raise ValueError('Unsafe detached part')
                    if manifest.get('version')=='0.3.0-dev.31' and (found[0].get('data-bc-call-owner')!=owner or found[0].get('data-bc-call-placement')!=part['placement']):raise ValueError('Detached part destination mismatch')
                    o=offsets[id(found[0])];a,b=o['start'],o['end']; contained=[n for n in nodes if a<=n[1] and n[4]<=b]
                    if any(manifest['regions'][n[0]].get('detachedOwner')!=owner for n in contained):raise ValueError('Detached part ownership mismatch')
                    consumed.update(n[0] for n in contained);detached.setdefault(owner,[]).append((a,b,contained))
        def render(n):
            rid,start,lo,hi,end,children=n;r=manifest['regions'][rid];segment=content[lo:hi]
            for c in reversed(children): segment=segment[:c[1]-lo]+render(c)+segment[c[4]-lo:]
            cmd=r['command'];run=' run="atclient"' if r['target']=='client' else ''
            if cmd=='call':
                filename=r['fragment']
                if not re.fullmatch(r'[\w-][\w.-]*\.inc',filename): raise ValueError('Unsafe or unsupported fragment: '+filename)
                # Canonicalize only the whitespace seam of reviewed appended siblings,
                # so adjacent and detached occurrences assemble the same INC.
                if r.get('mergedDependencies'):
                    fragment=BeautifulSoup(segment,'html.parser'); elems=fragment.find_all(True); positions=Offsets(segment).nodes
                    if [x.name for x in elems]!=[x['tag'] for x in positions]:raise ValueError('Merged dependency parser mismatch')
                    for pos in reversed([o['start'] for t,o in zip(elems,positions) if t.has_attr('data-bc-call-dependency')]):
                        segment=segment[:pos].rstrip()+'\n'+segment[pos:]
                extras=header_parts.get(rid,[])
                before=[clean(content[a:b]) for _,where,a,b in extras if where=='before']
                after=[clean(content[a:b]) for _,where,a,b in extras if where=='after']
                for a,b,ns in detached.get(rid,[]):
                    piece=content[a:b]
                    for child in reversed(ns):piece=piece[:child[1]-a]+render(child)+piece[child[4]-a:]
                    after.append(clean(piece))
                if filename=='header.inc' and re.search(r'<basis\s+[^>]*core=[\"\']call[\"\']',segment,re.I):raise ValueError('Nested CALL in header.inc')
                put(filename,'\n'.join(before+[clean(segment).strip()]+after)+'\n');result=f'<basis core="call" file="{filename}"{run}></basis>'
            elif cmd=='group':
                condition=' if="'+html.escape(r['condition'],quote=True)+'"' if strict_server else ''
                if strict_server and r.get('showWhenEmpty'):
                    # Only the group root loses the mock hidden attribute.
                    g=BeautifulSoup(segment,'html.parser'); root=g.find(attrs={'data-bc-region':rid})
                    if root is not None:root.attrs.pop('hidden',None)
                    segment=str(g)
                result=f'<basis core="group"{condition}{run}>{clean(segment)}</basis>'
            elif cmd=='repeater' and strict_server:
                scope=r['scopeName']; src=manifest['sources'][r['source']]['output']
                if not re.fullmatch(r'[A-Za-z_][\w]*',scope): raise ValueError('Invalid repeater scope')
                result=f'<basis core="repeater" name="{scope}" datamembername="{html.escape(src,quote=True)}">{clean(segment)}</basis>'
            elif cmd in ('tree','view') and strict_server:
                from convert_hierarchy import convert_hierarchy
                result=convert_hierarchy(segment,rid,r,manifest)
            elif cmd in ('print','list'):
                result=leaf(segment,rid,r,manifest,strict_server)
                if strict_server and r.get('fallbackSource'):
                    src=manifest['sources'][r['source']]['output']; dst=manifest['sources'][r['fallbackSource']]['output']
                    if src==dst:raise ValueError('Fallback source cannot equal primary source')
                    backup=result.replace('datamembername="'+src+'"','datamembername="'+dst+'"',1)
                    result+=f"<basis core=\"group\" if=\"'[##{src}.RowNumber##]' = ''\">{backup}</basis>"
            else: raise ValueError(f'{rid}: unsupported conversion {cmd}; manual mapping required')
            audit.append({'page':name,'region':rid,'command':cmd,'source':r.get('source'),'fragment':r.get('fragment')})
            return result
        edits=[(n[1],n[4],render(n)) for n in nodes if n[0] not in consumed]
        edits.extend((a,b,'') for parts in detached.values() for a,b,_ in parts)
        edits.extend((a,b,'') for parts in header_parts.values() for _,_,a,b in parts)
        result=content; last=len(content)
        for a,b,replacement in sorted(edits,reverse=True):
            if b>last:raise ValueError('Overlapping header part and region')
            result=result[:a]+replacement+result[b:];last=a
        put(name,result)
    for name,body in outputs.items():
        if TOKEN.search(body) or re.search(r'\sdata-bc-[\w-]+=',body): raise ValueError('Residual annotation: '+name)
    return outputs,{'deployable':False,'serverCompilerTested':False,'clientRuntimeTested':False,'producerGeneration':False,'regions':audit,'files':sorted(outputs)}

def main():
    p=argparse.ArgumentParser();p.add_argument('--page',nargs=3,action='append',required=True,metavar=('OUTPUT_NAME','HTML','MANIFEST'));p.add_argument('--output-dir',required=True);a=p.parse_args()
    outputs,report=convert([(n,Path(h).read_text(),json.loads(Path(m).read_text())) for n,h,m in a.page]);dest=Path(a.output_dir);dest.mkdir(parents=True,exist_ok=False)
    for n,b in outputs.items(): (dest/n).write_text(b,encoding='utf8')
    (dest/'conversion-report.json').write_text(json.dumps(report,indent=2),encoding='utf8')
if __name__=='__main__':main()
