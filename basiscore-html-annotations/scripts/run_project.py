"""Mandatory dev.36 CLI. Same reviewed plan + answers -> identical code across agents."""
import argparse,json,hashlib,sys,shutil
from pathlib import Path
from project_workflow import analyze,generate
from project_policy import verify_output_includes
from dev33_seo import verify_open_graph
from dev34_jsonld import identity, verify_jsonld

def load(p):return json.loads(p.read_text(encoding='utf-8'))
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def manifest(out):
    files={p.relative_to(out).as_posix():digest(p) for p in sorted(out.rglob('*')) if p.is_file() and p.name!='delivery-manifest.json'}
    (out/'delivery-manifest.json').write_text(json.dumps({'version':'0.3.0-dev.36','runtimeTested':False,'files':files},indent=2,sort_keys=True)+'\n',encoding='utf-8')
def verify(out):
    m=load(out/'delivery-manifest.json'); files={p.relative_to(out).as_posix():digest(p) for p in sorted(out.rglob('*')) if p.is_file() and p.name!='delivery-manifest.json'}
    if files!=m['files']:raise ValueError('Delivery missing, modified or unexpected files')
    code={p.name:p.read_text(encoding='utf-8') for p in out.glob('*') if p.suffix in ('.bc','.inc')}
    if not any(n.endswith('.bc') for n in code):raise ValueError('No BC pages delivered')
    verify_output_includes(code)
    report=load(out/'conversion-report.json')
    from dev35_server import verify as verify35, SCRIPT_PATH
    modules=report.get('dev35',{}); endpoints=set(modules.get('endpoints',[]))
    verify35(code,modules)
    if modules.get('assets') and (out/SCRIPT_PATH).read_bytes()!=(Path(__file__).resolve().parents[1]/'assets/comments/basis-comments.js').read_bytes():raise ValueError('Comment runtime changed')
    verify_open_graph(code,sorted(n for n in code if n.endswith(".bc") and n not in endpoints))
    if 'dev32' not in report:raise ValueError('Not a dev.32 conversion')
    expected={n[:-5]+'.bc' if n.endswith('.html') else n for n in report['files']}
    if set(code)!=expected:raise ValueError('BC/INC inventory differs from conversion report')
    metadata={n[:-5]+'.bc' if n.endswith('.html') else n:v for n,v in report['dev32']['pages'].items()}
    if set(metadata)!={n for n in code if n.endswith('.bc') and n not in endpoints}:raise ValueError('SEO page inventory differs from conversion report')
    for n,v in metadata.items():
        if 'jsonLdIdentity' not in v or v['jsonLdIdentity']!=identity(v):raise ValueError('JSON-LD identity audit mismatch: '+n)
    verify_jsonld(code,metadata)
    from dev36_paths import verify as verify36
    paths=report.get('dev36',{})
    if paths.get('policy')!='root-relative-v1':raise ValueError('Missing dev.36 URL policy audit; regenerate')
    verify36(code,paths.get('fullUrlBindings',[]))
    return len(code)
def main():
    p=argparse.ArgumentParser();sub=p.add_subparsers(dest='stage',required=True)
    a=sub.add_parser('analyze');a.add_argument('front',type=Path);a.add_argument('plan',type=Path);a.add_argument('review',type=Path)
    c=sub.add_parser('convert');c.add_argument('review',type=Path);c.add_argument('answers',type=Path);c.add_argument('output',type=Path)
    v=sub.add_parser('verify');v.add_argument('output',type=Path)
    x=p.parse_args()
    if x.stage=='analyze':
        plan=load(x.plan)
        if 'dev32' not in plan:raise ValueError('dev.32 plan contract required; read PROJECT_WORKFLOW_dev32.md')
        plan['requireCoverageReview']=True
        analyze(x.front,plan,x.review)
    elif x.stage=='convert':
        plan=load(x.review/'project-plan.json')
        if 'dev32' not in plan:raise ValueError('Reanalyze with dev.32 plan contract')
        ans=load(x.answers)
        if 'required' in ans:ans={**{k:v['value'] for k,v in ans['required'].items()},**ans.get('optional',{})}
        generate(x.review,ans,x.output);manifest(x.output);print('Static verified files:',verify(x.output))
    else:print('Static verified files:',verify(x.output))
if __name__=='__main__':main()
