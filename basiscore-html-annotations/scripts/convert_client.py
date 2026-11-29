"""Conservative client Print blueprint, using the supplied Academy template example."""
import argparse,json,re,html
from pathlib import Path
from bs4 import BeautifulSoup,Tag,NavigableString
from validate_annotations import validate,TOKEN,PAIR

def build(body,manifest):
    v=validate(body,manifest)
    if not v['ok']: raise ValueError('; '.join(v['errors']))
    spans=[]; start=None; audit=[]
    for m in TOKEN.finditer(body):
        a={x.group(1):x.group(3) for x in PAIR.finditer(m.group(2))}
        if m.group(1).upper()=='START':
            if start: raise ValueError('Nested conversion requires manual review')
            start=(m,a['id'])
        else:
            b,rid=start; start=None; r=manifest['regions'][rid]
            if r['target']!='client' or r['command']!='print': raise ValueError(f'{rid}: only client Print supported')
            s=manifest['sources'][r['source']]; out=s.get('output')
            if s.get('target')!='client' or s.get('status')!='integrated' or not isinstance(out,str) or not re.fullmatch(r'[\w-]+(?:\.[\w-]+)+',out) or '__UNRESOLVED__' in out: raise ValueError(f'{rid}: explicit integrated client source required')
            soup=BeautifulSoup(body[b.end():m.start()],'html.parser'); root=soup.find(attrs={'data-bc-region':rid})
            faces=([root] if root.get('data-bc-role')=='face' else root.find_all(attrs={'data-bc-role':'face'}))
            if len(faces)!=1 or faces[0].has_attr('data-bc-filter') or r.get('faces'): raise ValueError('Only one unconditional face supported')
            f=faces[0]
            if f is not root and f.parent is not root: raise ValueError('Direct face required')
            if f.name in ('script','style','template','form','input','select','button','textarea') or f.find(['script','style','template','form','input','select','button','textarea','basis']): raise ValueError('Interactive or executable template requires review')
            for e in [f]+list(f.find_all(True)):
                if any(k.startswith('on') or k.startswith('bc-') or k=='data-bc-preview-only' for k in e.attrs): raise ValueError('Event or preview-only template requires review')
                if e.has_attr('data-bc-field'):
                    if e.find(True): raise ValueError('Mixed field markup')
                    e.clear();e.append('@'+e['data-bc-field']+'@')
                for k in list(e.attrs):
                    if k.startswith('data-bc-attr-'):
                        if k[13:] not in ('src','href','alt'): raise ValueError('Unsupported dynamic attribute')
                        e[k[13:]]='@'+e[k]+'@'
            def clean(node):
                for e in [node]+list(node.find_all(True)):
                    for k in list(e.attrs):
                        if k.startswith('data-bc-'): del e[k]
                return str(node)
            template=clean(f)
            if re.search(r'</script\s*>',template,re.I): raise ValueError('Unsafe template delimiter')
            code=f'<basis core="print" run="AtClient" datamembername="{html.escape(out,quote=True)}"><face><script type="text/template">{template}</script></face></basis>'
            if f is root: root.replace_with(BeautifulSoup(code,'html.parser'))
            else:
                for mock in root.find_all(attrs={'data-bc-role':'mock'}):
                    if mock.parent is not root: raise ValueError('Direct mock required')
                    mock.decompose()
                f.replace_with(BeautifulSoup(code,'html.parser')); clean(root)
            spans.append((b.start(),m.end(),str(soup)));audit.append({'region':rid,'source':out})
    for lo,hi,code in reversed(spans): body=body[:lo]+code+body[hi:]
    if re.search(r'\sdata-bc-[\w-]+=',body): raise ValueError('Residual annotation')
    return body,{'mode':'client_print_blueprint','regions':audit,'deployable':False,'clientRuntimeTested':False,'producerGeneration':False,'requiredReview':['host and runtime version','source publication and schema','URL safety and escaping','render lifecycle and responsive behavior']}

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('html');p.add_argument('manifest');p.add_argument('--output-dir',required=True);a=p.parse_args()
    body,report=build(Path(a.html).read_text(),json.loads(Path(a.manifest).read_text()));d=Path(a.output_dir);d.mkdir(parents=True,exist_ok=False);(d/'preview.bc.html').write_text(body);(d/'report.json').write_text(json.dumps(report,indent=2))
