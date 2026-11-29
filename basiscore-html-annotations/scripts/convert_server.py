"""Strict server-only structural conversion; no unverified producer insertion."""
import re
from convert_pages import convert
from validate_annotations import TOKEN, PAIR

def build(pages):
    for name, body, manifest in pages:
        for rid,r in manifest['regions'].items():
            if r['target']!='server': raise ValueError(f'{rid}: client region in server conversion')
            if r['command']=='group' and not r.get('condition'): raise ValueError(f'{rid}: explicit group condition required')
            if r.get('source'):
                s=manifest['sources'][r['source']]
                if s.get('status')!='integrated' or not s.get('output') or '__UNRESOLVED__' in s['output']:
                    raise ValueError(f'{rid}: unresolved source')
        if re.search(r'\brun\s*=\s*["\']atclient["\']',body,re.I): raise ValueError('Existing client command in server-only input')
    outputs,report=convert(pages,strict_server=True)
    report['mode']='strict_server_blueprint'
    return outputs,report

if __name__=='__main__':
    import argparse,json
    from pathlib import Path
    p=argparse.ArgumentParser();p.add_argument('--page',nargs=3,action='append',required=True);p.add_argument('--output-dir',required=True);a=p.parse_args()
    outputs,report=build([(n,Path(h).read_text(),json.loads(Path(m).read_text())) for n,h,m in a.page]);dest=Path(a.output_dir);dest.mkdir(parents=True,exist_ok=False)
    for n,b in outputs.items(): (dest/n).write_text(b,encoding='utf8')
    (dest/'conversion-report.json').write_text(json.dumps(report,indent=2),encoding='utf8')
