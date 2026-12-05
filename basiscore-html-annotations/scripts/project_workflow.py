"""Two-gate project workflow: semantic selector plan -> annotated preview + requests -> BC/INC.
The semantic plan is authored by the skill's HTML analysis, never by the customer.
No live schema/debug inputs. Output is statically checked, not runtime certified.
"""
import argparse,copy,hashlib,html,json,re
from pathlib import Path
from bs4 import BeautifulSoup
from smart_annotate import Offsets
from validate_annotations import validate
from convert_pages import convert
from project_contract import compile_sources,requirements,SPEC_EXCLUDE,SAFE,field_filter,social_text
STATIC=re.compile(r'<!-- BC:STATIC(?:-END)? id="[A-Za-z][\w.-]*" -->')
TOKEN=re.compile(r'@([\w]+)')

def dump(path,data):path.write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding='utf-8')
def sha(s):return hashlib.sha256(s.encode()).hexdigest()
def one(node,selector):
    if selector==':self':return node
    matches=node.select(selector)
    if len(matches)!=1:raise ValueError(f'Selector {selector!r}: expected one, found {len(matches)}')
    return matches[0]

def annotate(body,page,spec,source_specs,provisional):
    soup=BeautifulSoup(body,'html.parser'); dom=soup.find_all(True); raw=Offsets(body).nodes
    if [x.name for x in dom]!=[x['tag'] for x in raw]:raise ValueError('HTML parser mismatch in '+page)
    offsets={id(n):r for n,r in zip(dom,raw)}; edits={}; markers=[]; regions={}; sources={}; marked={}; static=[]
    def add(pos,v):edits.setdefault(pos,[]).append(v)
    def attr(node,k,v):
        if node.has_attr(k):raise ValueError('Duplicate annotation '+k)
        node[k]=str(v);r=offsets[id(node)];pos=r['open']-1
        if body[pos-1]=='/':pos-=1
        add(pos,' '+k+'="'+html.escape(str(v),quote=True)+'"')
    def bind(root,b,fields):
        node=one(root,b['selector']);field=b.get('field'); at=b.get('attr')
        if field is not None:
            if field.lower() not in fields:raise ValueError('Unknown source field '+field)
            if at:attr(node,'data-bc-attr-'+at,field)
            else:
                if 'textIndex' in b:
                    from semantic_coverage import text_nodes
                    idx=b['textIndex']; texts=text_nodes(node)
                    if type(idx)!=int or not 0<=idx<len(texts):raise ValueError('Invalid direct text index')
                    attr(node,'data-bc-text-'+str(idx),field)
                    if b.get('prefix'):attr(node,'data-bc-text-prefix-'+str(idx),b['prefix'])
                    if b.get('suffix'):attr(node,'data-bc-text-suffix-'+str(idx),b['suffix'])
                else:attr(node,'data-bc-field',field)
                if b.get('replaceElement'):attr(node,'data-bc-replace-element','true')
        elif 'textTemplate' in b:
            from dev30_policy import fields as template_fields
            template=b['textTemplate']; found=template_fields(template)
            if at or not found or any(f.lower() not in fields for f in found):raise ValueError('Unknown text template field')
            if node.find(True) and 'textIndex' not in b:raise ValueError('Mixed text template requires textIndex')
            if 'textIndex' in b:
                from semantic_coverage import text_nodes
                idx=b['textIndex']
                if type(idx)!=int or not 0<=idx<len(text_nodes(node)):raise ValueError('Invalid text template index')
                attr(node,'data-bc-text-template-'+str(idx),template)
            else:attr(node,'data-bc-text-template',template)
        else:
            from dev30_policy import fields as template_fields
            template=b['template']; found=template_fields(template)
            if not at or not found or any(f.lower() not in fields for f in found):raise ValueError('Unrecognized attribute template '+template)
            attr(node,'data-bc-template-'+at,template)
    for d in spec['regions']:
        rid=d['id'];kind=d['kind']
        # Static content is intentionally unmarked, including legacy plans.
        if kind=='static':continue
        root=one(soup,d['selector']);r=offsets[id(root)]
        parts=[]
        if d.get('endSelector'):
            if kind!='call' and d.get('command','print')!='print':raise ValueError('Only CALL and PRINT can span adjacent siblings')
            end=one(soup,d['endSelector'])
            if end is root or end.parent is not root.parent:raise ValueError('CALL range must span distinct siblings')
            n=root.find_next_sibling()
            while n is not None:
                parts.append(n)
                if n is end:break
                n=n.find_next_sibling()
            if not parts or parts[-1] is not end:raise ValueError('CALL range end must follow start')
            if offsets[id(end)]['end'] is None:raise ValueError('Unclosed CALL range end')
            r={**r,'end':offsets[id(end)]['end']}
        if not SAFE.fullmatch(rid) or rid in marked or r['end'] is None:raise ValueError('Invalid region '+rid)
        marked[rid]=r
        cmd=d.get('command','print') if kind=='dynamic' else 'call'
        if kind not in ('dynamic','call'):raise ValueError('Unknown region kind')
        rr={'target':'server','command':cmd,'status':'annotated'}
        if d.get('parent'):rr['parent']=d['parent']
        text=f'<!-- BC:START id="{rid}" target="server" command="{cmd}"'
        if kind=='call':
            rr['fragment']=d['fragment']
            if d.get('detachedParts'):
                rr['detachedParts']=[]
                for part in d['detachedParts']:
                    n=one(soup,part['selector']);attr(n,'data-bc-detached-part',part['id']);attr(n,'data-bc-call-owner',rid);attr(n,'data-bc-call-placement',part['placement']);rr['detachedParts'].append({'id':part['id'],'placement':part['placement']})
            if d.get('headerParts'):
                rr['headerParts']=[]
                for part in d['headerParts']:
                    detached=one(soup,part['selector'])
                    dr=offsets[id(detached)]
                    if detached.parent is not root.parent or detached.parent is not soup.body or dr['end'] is None or (dr['start']<r['end'] and r['start']<dr['end']):raise ValueError('Unsafe detached header part')
                    attr(detached,'data-bc-header-part',part['id'])
                    rr['headerParts'].append({'id':part['id'],'placement':part['placement']})
            if d.get('mergedDependencies'):rr['mergedDependencies']=[{'id':p['id'],'placement':p['placement']} for p in d['mergedDependencies']]
            if parts:
                rr['callParts']=1+len(parts)
                for part in parts:
                    attr(part,'data-bc-call-part',rid)
                    for dep in d.get('mergedDependencies',[]):
                        if one(soup,dep['selector']) is part:attr(part,'data-bc-call-dependency',dep['id'])
        elif cmd=='group':
            ids=d.get('emptySources',[])
            if not ids:raise ValueError('Group needs explicit emptySources')
            rr['emptySources']=ids
            if d.get('showWhenEmpty'):rr['showWhenEmpty']=True
            rr['condition']=' and '.join("'[##"+provisional[s]['output']+".RowNumber##]' = ''" for s in ids)
            for sid in ids:
                fb=provisional[sid];sources.setdefault(sid,{'target':'server','core':'dbsource','status':'annotated','output':fb['output'],'fields':fb['fields']})
        else:
            sid=d['source']; sr=source_specs[sid]; fb=provisional[sid];fields=set(fb['fields']); rr['source']=sid
            expected_scope=next((x['fragment'] for x in spec['regions'] if x['id']==(d.get('parent') or d.get('detachedOwner')) and x['kind']=='call'),page)
            if d.get('detachedOwner'):rr['detachedOwner']=d['detachedOwner']
            if sr['scope']!=expected_scope:raise ValueError(f'{rid}: source scope {sr["scope"]} differs from {expected_scope}')
            sources.setdefault(sid,{'target':'server','core':'dbsource','status':'annotated','output':fb['output'],'fields':sorted(fields),'plannedMid':fb['mid']})
            text+=f' source="{sid}"'
            if cmd not in ('print','view','tree'):raise ValueError('Unsupported renderer '+cmd)
            if parts:
                rr['printParts']=1+len(parts)
                face_end=one(soup,d['faceEndSelector']) if d.get('faceEndSelector') else parts[-1]
                if not any(x is face_end for x in parts):raise ValueError('Face end outside PRINT range')
                keep=True
                for part in parts:
                    attr(part,'data-bc-print-part' if keep else 'data-bc-preview-only',rid)
                    if part is face_end:keep=False
            faces=d['faces']; explicit=len(faces)>1 or any(f.get('filter') or f.get('property') or f.get('social') or f.get('specifications') for f in faces) or bool(sr.get('navigationRootKey'));decl=[];allfields=set()
            if cmd=='view':rr['groupcol']='prpid';rr['allowNestedLayout']=True
            if cmd=='tree':rr.update({k:d[k] for k in ('idcol','parentidcol','nullvalue')})
            for i,f in enumerate(faces):
                node=one(root,f['selector']);role=f.get('role','face');attr(node,'data-bc-role',role)
                filt=f.get('filter')
                if sr.get('navigationRootKey'):
                    if cmd!='print' or sr['purpose'] not in ('navigation','category_breadcrumb'):raise ValueError('Navigation root requires PRINT of navigation member')
                    filt='parentcatid <> __request.'+sr['navigationRootKey']
                    rr['navigationRootKey']=sr['navigationRootKey']
                if 'property' in f:filt=field_filter(fb['mid'],f['property'])
                if f.get('specifications'):filt=SPEC_EXCLUDE
                if 'social' in f:
                    label=f['social'];
                    if label not in social_text(fb['mid'],sr.get('lid',1)):raise ValueError('Unlearned social label '+label)
                    filt="text='"+label+"'"
                if explicit and cmd=='print':
                    fid=f'f{i+1}';attr(node,'data-bc-face-id',fid);decl.append({'id':fid,'filter':filt})
                if filt:
                    # Validate SQL-like field names against actual member output; quoted labels are literals.
                    expr=re.sub(r'__request\.[A-Za-z][\w.-]*','0',re.sub(r"'[^']*'|\"[^\"]*\"",'',filt))
                    words=set(re.findall(r'[A-Za-z_][A-Za-z_0-9]*',expr.lower()))
                    if words-fields-{'and','or','not','in','is','null','like','true','false','between'}:raise ValueError('Unknown filter column: '+str(words-fields-{'and','or','not','in','is','null','like','true','false','between'}))
                    attr(node,'data-bc-filter',filt)
                if f.get('childSlot'):attr(one(node,f['childSlot']),'data-bc-child-slot','true')
                for b in f.get('bindings',[]):
                    bind(node,b,fields)
                    from dev30_policy import fields as template_fields
                    allfields.update([b['field']] if 'field' in b else template_fields(b.get('textTemplate',b.get('template',''))))
                for im in ([node] if node.name=='img' else [])+node.select('img'):
                    if not (im.has_attr('data-bc-attr-src') or im.has_attr('data-bc-template-src') or im.has_attr('data-bc-attr-data-src') or im.has_attr('data-bc-template-data-src')):continue
                    alt='name' if fb['endpoint']=='media/else-list' else 'title'
                    if alt in fields and not (im.has_attr('data-bc-attr-alt') or im.has_attr('data-bc-template-alt')):attr(im,'data-bc-attr-alt',alt)
                    if fb['member'].get('size') and fb['endpoint']=='basiscore/list':
                        w,h=fb['member']['size'].split('X')
                        if not im.has_attr('width'):attr(im,'data-bc-image-width',w)
                        if not im.has_attr('height'):attr(im,'data-bc-image-height',h)
                for selector in f.get('mocks',[]):
                    mn=one(root,selector);attr(mn,'data-bc-role','mock')
                    if explicit and cmd=='print':attr(mn,'data-bc-face-ref',fid)
            if cmd=='print':
                rr['allowNestedLayout']=True;rr['mode']='repeat'
                if explicit:rr['faces']=decl
            sources[sid]['fields']=sorted(set(sources[sid]['fields'])|allfields)
            if d.get('fallbackSource'):
                if sr['purpose']!='related' or sr['content'] not in ('article','blog','news'):raise ValueError('Fallback only on article-backed Show; use actual page semantics')
                fs=d['fallbackSource'];fp=provisional[fs]
                if source_specs[fs]['scope']!=sr['scope'] or not {x.lower() for x in allfields}<=set(fp['fields']):raise ValueError('Fallback source incompatible')
                rr['fallbackSource']=fs
                sources[fs]={'target':'server','core':'dbsource','status':'annotated','output':fp['output'],'fields':fp['fields']}
        if d.get('parent'):text+=f' parent="{d["parent"]}"'
        attr(root,'data-bc-region',rid);regions[rid]=rr
        markers.append((r['start'],r['end'],text+' -->',f'<!-- BC:END id="{rid}" -->'))
    for pos in sorted({x for a,b,_,_ in markers for x in (a,b)}):
        ends=[v[3] for v in sorted((v for v in markers if v[1]==pos),key=lambda v:-v[0])]
        starts=[v[2] for v in sorted((v for v in markers if v[0]==pos),key=lambda v:-v[1])]
        edits[pos]=ends+starts+edits.get(pos,[])
    output=body
    for pos,vs in sorted(edits.items(),reverse=True):output=output[:pos]+''.join(vs)+output[pos:]
    m={'version':'0.3.0-dev.31','sources':sources,'regions':regions,'staticRegions':static}
    v=validate(output,m)
    if not v['ok']:raise ValueError(page+': '+'; '.join(v['errors']))
    return output,m

def provisional_bindings(specs):
    # Temporary structural values never written as real source IDs or converted.
    req=requirements(specs)['required'];symbolic={k:(19 if v['kind']=='mid_service' else '__request.'+k) for k,v in req.items()}
    return compile_sources(specs,symbolic,planning=True)[0]

def normalize_plan(front,plan):
    """All header UI lives directly in header.inc. No nested menu/search CALLs.
    Legacy adjacent header/menu ranges are merged; reviewed detached static UI is
    marked as a header part, not as a CALL. Non-adjacent core menus require review.
    """
    plan=copy.deepcopy(plan)
    remap_scopes=set()
    for page,p in plan['pages'].items():
        rs=p['regions']=[copy.deepcopy(d) for d in p['regions'] if d['kind']!='static']
        hs=[d for d in rs if d['kind']=='call' and d.get('fragment')=='header.inc']
        ms=[d for d in rs if d['kind']=='call' and d.get('fragment')=='menu.inc']
        if not hs and not ms:continue
        if len(hs)>1 or len(ms)>1:raise ValueError(page+': ambiguous header/menu CALLs')
        soup=BeautifulSoup((front/page).read_bytes().decode('utf-8'),'html.parser')
        if hs and ms:
            h,m=hs[0],ms[0];a,b=one(soup,h['selector']),one(soup,m['selector'])
            if h.get('parent') or m.get('endSelector'):
                raise ValueError(page+': complex header/menu requires one reviewed header CALL')
            if any(x is a for x in b.parents) and m.get('parent') in (None,h['id']):
                pass # Already in header DOM: remove inner CALL, not the markup.
            elif not m.get('parent') and not h.get('endSelector') and a.find_next_sibling() is b:
                h['endSelector']=m['selector']
            else:raise ValueError(page+': non-adjacent or complex header/menu requires one reviewed header CALL')
            rs.remove(m)
            for d in rs:
                if d.get('parent')==m['id']:d['parent']=h['id']
            remap_scopes.add('menu.inc')
        else:
            h=(hs or ms)[0]
            if ms:remap_scopes.add('menu.inc')
        old=h['id'];h['id']='header';h['fragment']='header.inc'
        for d in rs:
            if d.get('parent')==old:d['parent']='header'
        for d in list(rs):
            if d is h or d['kind']!='call' or d.get('fragment') not in ('cursor.inc','search-modal.inc','search.inc'):continue
            root=one(soup,h['selector']);part=one(soup,d['selector'])
            if any(x is root for x in part.parents) and d.get('parent') in (None,'header') and not d.get('endSelector'):
                for child in rs:
                    if child.get('parent')==d['id']:child['parent']='header'
                remap_scopes.add(d['fragment']);rs.remove(d);continue
            if d.get('parent') or d.get('endSelector') or any(x.get('parent')==d['id'] for x in rs):raise ValueError(page+': detached dynamic header part needs explicit review')
            if any(x.get('scope')==d['fragment'] for x in plan['sources'].values()):raise ValueError(page+': detached header source needs explicit review')
            h.setdefault('headerParts',[]).append({'id':d['id'],'selector':d['selector'],'placement':'before' if d['fragment']=='cursor.inc' else 'after'})
            rs.remove(d)
        if any(d['kind']=='call' and d.get('parent')=='header' for d in rs):raise ValueError(page+': header.inc must not contain nested CALLs')
    for s in plan['sources'].values():
        if s.get('scope') in remap_scopes:s['scope']='header.inc'
    return plan

def analyze(front,plan,out):
    import tempfile
    from dev30_policy import prepare_front
    with tempfile.TemporaryDirectory() as d:
        staged=Path(d)
        plan=prepare_front(front,plan,staged)
        return _analyze(staged,plan,out,asset_front=front)

def _analyze(front,plan,out,asset_front=None):
    plan=normalize_plan(front,plan)
    from dev29_policy import optimize_plan
    plan=optimize_plan(front,plan)
    from dev31_policy import normalize_dependencies,apply_responsive_pairs
    plan=normalize_dependencies(front,plan)
    plan=apply_responsive_pairs(plan)
    from project_policy import enforce_project_policy
    plan=enforce_project_policy(front,plan)
    if 'dev32' in plan:
        from dev32_policy import prepare
        plan=prepare(front,plan)
        from dev35_server import prepare as prepare35
        plan=prepare35(front,plan,asset_front=asset_front)
        from dev36_paths import Scanner, reviewed_bindings
        full_urls=reviewed_bindings(plan)
        plan['dev36Audit']={page:len(Scanner((front/page).read_text(encoding='utf-8'),full_urls).edits) for page in sorted(plan['pages'])}
    specs=plan['sources']; req=requirements(specs); provisional=provisional_bindings(specs)
    if 'dev32' in plan:
        from dev32_policy import extra_requirements
        extra_requirements(plan,req)
    out.mkdir(parents=True,exist_ok=False)
    index={}; used=set(); coverage={}
    for page,p in plan['pages'].items():
        if not re.fullmatch(r'[\w.-]+\.html',page):raise ValueError('Unsafe page filename')
        raw=(front/page).read_bytes().decode('utf-8'); annotated,m=annotate(raw,page,p,specs,provisional)
        from semantic_coverage import audit
        coverage[page]=audit(raw,annotated)
        if p.get('paging') or p.get('comments'):
            from dev35_server import annotate_preview
            annotated=annotate_preview(annotated,p)
            m['serverModules']={k:p[k] for k in ('paging','comments') if p.get(k)}
        decisions=p.get('coverageDecisions',{})
        for finding in coverage[page]:
            reason=decisions.get(finding['selector'])
            if finding['status']!='bound' and isinstance(reason,str) and reason.strip():finding.update(status='reviewed',reason=reason)
        for s in m['sources']:used.add(s)
        (out/page).write_text(annotated,encoding='utf-8');dump(out/(page+'.manifest.json'),m);index[page]={'originalSha256':sha(raw),'annotationSha256':sha(annotated),'manifestSha256':sha(json.dumps(m,sort_keys=True,ensure_ascii=False)),'dynamic':sum(r['command']!='call' for r in m['regions'].values()),'calls':sum(r['command']=='call' for r in m['regions'].values()),'static':len(m['staticRegions'])}
    if used!=set(specs):raise ValueError('Unused semantic source(s): '+str(set(specs)-used))
    for key,r in req['required'].items():
        r['uses']=[{'source':k,'scope':s['scope'],'purpose':s['purpose']} for k,s in specs.items() if key in [s.get('objectKey'),s.get('categoryKey'),s.get('parentKey'),s.get('navigationRootKey'),s.get('destinationMidKey'),s.get('midKey',s.get('content','')+'.mid')]]
    req['headingDecision']={'question':'آیا عنوان‌های ثابت سکشن‌ها هم داینامیک شوند؟','default':False,'approved':plan.get('dynamicStaticHeadings',False),'requiresReanalysisOnChange':True,'excluded':plan['policyAudit']['staticHeadings']}
    if 'dev32' in plan:dump(out/'dev32-review.json',plan['dev32Audit'])
    if plan.get('dev35Audit'):dump(out/'dev35-review.json',plan['dev35Audit'])
    if 'dev36Audit' in plan:dump(out/'dev36-path-review.json',{'candidateCountByPage':plan['dev36Audit'],'previewUnchanged':True})
    dump(out/'semantic-coverage.json',coverage);dump(out/'project-requirements.json',req);dump(out/'project-plan.json',plan);dump(out/'analysis-report.json',{'pages':index,'stage':'annotated_waiting_for_project_ids','planSha256':sha(json.dumps(plan,sort_keys=True,ensure_ascii=False)),'runtimeTested':False,'policyAudit':plan['policyAudit'],'dev29Audit':plan['dev29Audit'],'dev30Audit':plan['dev30Audit'],'dev31Audit':plan['dev31Audit']});
    return index

def generate(review,answers,out):
    plan=json.loads((review/'project-plan.json').read_text());report=json.loads((review/'analysis-report.json').read_text());specs=plan['sources'];
    if sha(json.dumps(plan,sort_keys=True,ensure_ascii=False))!=report['planSha256']:raise ValueError('Reviewed semantic plan changed; reanalyze')
    if plan.get('requireCoverageReview'):
        cov=json.loads((review/'semantic-coverage.json').read_text()); pending=[(p,x['selector']) for p,items in cov.items() for x in items if x['status'] not in ('bound','reviewed')]
        if pending:raise ValueError('Unreviewed semantic candidates; update plan and reanalyze: '+str(pending[:10]))
    bindings,producers=compile_sources(specs,answers)
    pages=[]
    for page,p in report['pages'].items():
        annotated=(review/page).read_text();m=json.loads((review/(page+'.manifest.json')).read_text())
        if sha(annotated)!=p['annotationSha256'] or sha(json.dumps(m,sort_keys=True,ensure_ascii=False))!=p['manifestSha256']:raise ValueError('Reviewed annotations changed; reanalyze '+page)
        for sid,s in m['sources'].items():
            b=bindings[sid];s['output']=b['output']; # keep annotated status, not falsely integrated
            aliases=b.get('semanticFields',{})
            if any(f.lower() not in b['fields'] and f not in aliases and not (aliases and f in ('prp_7244','type_144')) for f in s['fields']):raise ValueError('Field contract changed '+sid)
            s['fields']=sorted(set(b['fields'])|{aliases.get(f,f) for f in s['fields'] if aliases.get(f,f).lower() in b['fields']})
            if s.get('plannedMid',b['mid'])!=b['mid']:
                # A MID change is safe for pure list/media fields; property-based view filters need reanalysis.
                if b['endpoint']=='basiscore/view' or (b['member'].get('propertyid') and not aliases):raise ValueError('MID response changes schema; reanalyze '+sid+' with confirmed MID')
        for rid,r in m['regions'].items():
            aliases=bindings.get(r.get('source'),{}).get('semanticFields',{})
            if aliases:
                pattern=r'(<!-- BC:START id="'+re.escape(rid)+r'"[^>]* -->)(.*?)(<!-- BC:END id="'+re.escape(rid)+r'" -->)'
                def alias_region(match):
                    body=match[2]
                    for alias,field in aliases.items():body=re.sub(r'(data-bc-(?:field|text-\d+)=")'+re.escape(alias)+r'(")',lambda x:x[1]+field+x[2],body)
                    return match[1]+body+match[3]
                annotated=re.sub(pattern,alias_region,annotated,flags=re.S)
            if r.get('navigationRootKey'):
                key=r['navigationRootKey']; placeholder='__request.'+key; value=str(answers[key])
                annotated=re.sub(re.escape(placeholder)+r'(?![\w.-])',value,annotated)
                for f in r.get('faces',[]):
                    if f.get('filter'):f['filter']=f['filter'].replace(placeholder,value)
            if r.get('emptySources'):r['condition']=' and '.join("'[##"+bindings[s]['output']+".RowNumber##]' = ''" for s in r['emptySources'])
        annotated=re.sub(r'\sdata-bc-module(?:-[\w-]+)?="[^"]*"','',annotated)
        pages.append((page,STATIC.sub('',annotated),m))
    outputs,conversion=convert(pages,strict_server=True)
    from project_policy import verify_output_includes
    conversion['includeUsage']=verify_output_includes(outputs)
    for scope,code in producers.items():
        if scope not in outputs:raise ValueError('Missing producer scope '+scope)
        outputs[scope]=code+outputs[scope]
    # optional explicit manual link replacements and asset prefix, never touch CSS/JS files
    links=answers.get('optimizedLinks',{});base=answers.get('assetBase')
    if base is not None and (not isinstance(base,str) or not base.startswith('/') or base.startswith('//') or '..' in base.split('/')):raise ValueError('assetBase must be root-relative')
    for n,body in outputs.items():
        def replace(m):
            k,q,v=m.groups();new=v
            if k=='href' and v in links:new=links[v]
            elif base is not None and re.match(r'^(?:\./|\.\./)*(?:images|assets|css|js|fonts|icons)/',v):new=base.rstrip('/')+'/'+re.sub(r'^(?:\./|\.\./)*','',v)
            return k+'='+q+html.escape(new,quote=True)+q if new!=v else m[0]
        if links or base is not None:
            chunks=re.split(r'(<(?:script|style)\b[^>]*>.*?</(?:script|style)\s*>)',body,flags=re.I|re.S)
            body=''.join(part if i%2 else re.sub(r'\b(href|src|data-src)=([\"\'])(.*?)\2',replace,part) for i,part in enumerate(chunks))
        outputs[n]=body
    if 'dev32' in plan:
        from dev32_policy import apply
        conversion['dev32']=apply(outputs,plan,answers)
        conversion['includeUsage']=conversion['dev32']['includeUsage']
        from dev35_server import apply as apply35
        modules=apply35(outputs,plan,bindings)
        if modules['pages']:conversion['dev35']=modules
        from dev36_paths import apply as apply36
        conversion['dev36']=apply36(outputs,plan)
        conversion['files']=sorted(outputs)
    out.mkdir(parents=True,exist_ok=False)
    for n,body in outputs.items(): (out/(n[:-5]+'.bc' if n.endswith('.html') else n)).write_text(body,encoding='utf-8')
    if conversion.get('dev35',{}).get('assets'):
        import shutil
        from dev35_server import SCRIPT_PATH
        dest=out/SCRIPT_PATH;dest.parent.mkdir(parents=True,exist_ok=True)
        shutil.copyfile(Path(__file__).resolve().parents[1]/'assets/comments/basis-comments.js',dest)
    image_audit={}
    for n,b in outputs.items():
        imgs=BeautifulSoup(b,'html.parser').select('img');image_audit[n]={'images':len(imgs),'missingAlt':sum(not x.has_attr('alt') for x in imgs),'missingDimensions':sum(not x.has_attr('width') or not x.has_attr('height') for x in imgs)}
    conversion['imageAudit']=image_audit
    conversion.update({'producerGeneration':True,'stage':'static_conversion','deployable':False,'sourceBindings':bindings,'untouchedExternalAssets':True});dump(out/'conversion-report.json',conversion)
    return conversion

def main():
    p=argparse.ArgumentParser();sub=p.add_subparsers(dest='stage',required=True)
    a=sub.add_parser('analyze');a.add_argument('front',type=Path);a.add_argument('plan',type=Path);a.add_argument('out',type=Path)
    g=sub.add_parser('convert');g.add_argument('review',type=Path);g.add_argument('answers',type=Path);g.add_argument('out',type=Path)
    x=p.parse_args()
    if x.stage=='analyze':analyze(x.front,json.loads(x.plan.read_text()),x.out)
    else:
        answers=json.loads(x.answers.read_text());
        if 'required' in answers:answers={**{k:v['value'] for k,v in answers['required'].items()},**answers.get('optional',{})}
        generate(x.review,answers,x.out)
if __name__=='__main__':main()
