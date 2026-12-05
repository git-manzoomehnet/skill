"""Dev25: owner-approved BasisCore conventions. No live Schema/debug input.
Semantic source declarations are authored after inspecting the front end.
Project-specific values are collected once, then bound deterministically.
"""
import json,re,html
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
REG=json.loads((ROOT/'references/data-source-registry.json').read_text())
SCHEMAS=json.loads((ROOT/'references/schema-knowledge.json').read_text())
MID=REG['midMappings']; LID=REG['lidMappings']; QUERY_ID='[##cms.query.id##]'; QUERY_CAT='[##cms.query.catid##]'; QUERY_Q='[##cms.query.q##]'
SPEC_EXCLUDE='typeid not in (150,159,160,161,162,144)'
SAFE=re.compile(r'^[A-Za-z][A-Za-z0-9_.-]*$')

def schema_field(mid,prpid):
    return next((f for f in SCHEMAS.get(str(mid),{}).get('fields',[]) if f['prpid']==prpid),None)

def social_text(mid,lid):
    s=SCHEMAS.get(str(mid),{}); f=next((f for f in s.get('fields',[]) if f['typeid']==245),None)
    if not f: raise ValueError('No known social schema')
    if lid==1: return [o['text'] for o in f['parts'][0]['options']]
    if lid==2 and mid==5: return s['socialEnglish']
    raise ValueError('Exact social labels not learned for this MID/LID')

def field_filter(mid,prpid):
    f=schema_field(mid,prpid)
    if not f: raise ValueError('Unknown standard property')
    if mid==1 and prpid not in (7243,7246):return f'prpid={prpid}'
    same=[x for x in SCHEMAS[str(mid)]['fields'] if x['typeid']==f['typeid']]
    return f'typeid={f["typeid"]}' if f['typeid'] is not None and len(same)==1 else f'prpid={prpid}'

def card_page_size(columns):
    if type(columns)!=int or not 1<=columns<=20: raise ValueError('Invalid desktop column count')
    return columns*min(4,20//columns)

def effective_content(c,mid=None):
    if c=='event' and mid!=2:return 'article'
    if c in ('service','project') and mid==1:return 'article'
    return REG['contentAliases'].get(c,c)

def field_set(endpoint,member):
    fs={x.lower() for x in REG['endpoints'][endpoint]['fields']}; fs.add('rownumber')
    if endpoint=='basiscore/list':
        for k,prefix in [('typeid','type_'),('propertyid','prp_')]:
            fs.update(prefix+x for x in str(member.get(k,'')).split(',') if x)
        if member.get('size'):
            w,h=map(int,member['size'].lower().split('x'));fs.add(f'{w:05d}X{h:05d}prp'.lower())
    return fs

def requirements(specs):
    """No user input for standard fields; only explicit project-scoped references."""
    needed={}
    def req(key,label,kind):
        if not SAFE.fullmatch(key):raise ValueError('Invalid request key '+key)
        old=needed.setdefault(key,{'label':label,'kind':kind,'value':None})
        if old['kind']!=kind:raise ValueError('Conflicting request key '+key)
    for s in specs.values():
        purpose=s['purpose']; content=s.get('content'); mid=s.get('mid'); current=s.get('current',False); key=s.get('objectKey'); cat=s.get('categoryKey'); parent=s.get('parentKey')
        if content in ('service','project') and mid is None and s.get('midAmbiguous',True):
            req(s.get('midKey',content+'.mid'), 'MID خدمات/پروژه (1 یا 19)', 'mid_service')
        if purpose=='related' and s.get('destination') in ('service','project') and s.get('destinationMid') is None:
            req(s.get('destinationMidKey',s.get('midKey',content+'.mid') if s['destination']==content else s['destination']+'.mid'),'MID مقصد خدمات/پروژه (1 یا 19)','mid_service')
        if s.get('navigationRootKey'):req(s['navigationRootKey'],'شناسه ریشه Navigation '+str(content),'id')
        if purpose in ('view','media','related','navigation') or (purpose=='list' and current):
            if not current and not s.get('objectId'):
                if not key:raise ValueError('Fixed object requires objectKey')
                req(key,s.get('label',key),'id')
        if purpose in ('list','search','fallback') and not current and not s.get('categoryQuery') and not s.get('categoryId') and not s.get('allObjects'):
            if not cat:raise ValueError('Category scope requires categoryKey (or explicit allObjects)')
            req(cat,s.get('label',cat),'id')
        if purpose in ('category','category_breadcrumb') and 'parentId' not in s and not s.get('categoryQuery'):
            if not parent:raise ValueError('Category tree requires parentKey or explicit parentId')
            req(parent,s.get('label',parent),'parentid')
    return {'required':needed,'optional':{'assetBase':None,'optimizedLinks':{}}}

def compile_sources(specs,answers,*,planning=False):
    req=requirements(specs)['required']; missing=[k for k in req if answers.get(k) in (None,'')]
    if missing:raise ValueError('Missing project IDs: '+', '.join(missing))
    def ident(v,kind='id'):
        if planning and isinstance(v,str) and v.startswith('__request.'):return v
        if not re.fullmatch(r'0|[1-9]\d*' if kind=='parentid' else r'[1-9]\d*',str(v)):raise ValueError('Invalid '+kind+': '+str(v))
        return str(v)
    for k,r in req.items():
        if r['kind']=='mid_service':
            if str(answers[k]) not in ('1','19'):raise ValueError('Service/project MID must be 1 or 19')
        else:ident(answers[k],r['kind'])
    groups={}; bindings={}; names=set()
    # Desktop/common definitions precede their responsive alternatives, even if
    # the source declarations arrived in mobile-first order.
    for sid,s in specs.items():
        desktop=s.get('mobileOf')
        if desktop and (desktop==sid or desktop not in specs or specs[desktop].get('mobileOf') or specs[desktop]['scope']!=s['scope']):raise ValueError('Invalid mobileOf: '+sid)
    for sid,s in sorted(specs.items(),key=lambda kv:bool(kv[1].get('mobileOf'))):
        if not SAFE.fullmatch(sid):raise ValueError('Invalid source key')
        scope=s['scope'];
        if not re.fullmatch(r'[\w.-]+\.(?:html|inc)',scope):raise ValueError('Invalid source scope')
        purpose=s['purpose']; c=s['content']; lid=s.get('lid',1)
        if type(lid)!=int or lid not in LID.values():raise ValueError('Invalid LID')
        mid=s.get('mid')
        if mid is None and c in ('service','project') and s.get('midAmbiguous',True):mid=int(answers[s.get('midKey',c+'.mid')])
        if mid is None:mid=1 if c=='event' else MID[c]
        if type(mid)!=int or mid not in MID.values():raise ValueError('Invalid MID')
        b={'core':'dbsource','source':'basiscore','name':'db','mid':str(mid),'lid':str(lid)}; m={}; ep='basiscore/list'
        current=s.get('current',False)
        if purpose in ('view','media','related','navigation') or (purpose=='list' and current):
            b['usedforid']=QUERY_ID if current else ident(s.get('objectId') or answers[s['objectKey']])
        if purpose in ('list','search','fallback'):
            if s.get('categoryQuery'):b['catid']=QUERY_CAT
            elif not s.get('allObjects') and not current:b['catid']=ident(s.get('categoryId') or answers[s['categoryKey']])
            if purpose=='search':b['q']=QUERY_Q
        if purpose=='view':
            ep='basiscore/view';m={'type':'view'}
            if s.get('articleBody'):
                if mid!=1:raise ValueError('Article body response member requires MID=1')
                m['postsql']='__article_body_self__'
        elif purpose in ('category','navigation','category_breadcrumb'):
            ep={'category':'basiscore/cat','navigation':'basiscore/navigationcat','category_breadcrumb':'basiscore/navcatid'}[purpose];m={'type':'tree','request':ep.split('/')[1]}
            if purpose in ('category','category_breadcrumb'):m['parentid']=QUERY_CAT if s.get('categoryQuery') else ident(s.get('parentId',answers.get(s.get('parentKey'))),'parentid')
        elif purpose=='media':
            ep='media/else-list';b.pop('mid');b.update(source='media',sourcemid=s.get('sourceMid', 'product' if mid==20 else '1' if mid==1 else str(mid)));m={'type':'list','format':REG['mediaFormatMappings'][s.get('mediaKind','image')]}
        elif purpose in ('list','related','search','fallback'):
            m={'type':'list'}
            actual_mid=mid
            if purpose=='related':
                dm=s.get('destinationMid')
                if dm is None and s['destination'] in ('service','project'):dm=int(answers[s.get('destinationMidKey',s.get('midKey',c+'.mid') if s['destination']==c else s['destination']+'.mid')])
                dest=effective_content(s['destination'],dm);actual_mid=dm or MID[dest]
                origin=effective_content(c,mid)
                rel=REG['relatedParameter']['valueMapping'].get(origin,{}).get(dest)
                if rel is None:raise ValueError('Unknown BLGID relationship')
                m['blgid']=str(rel)
            mode=s.get('limit','unlimited')
            if mode=='pagination':
                m['perpage']=str(s.get('pageSize',card_page_size(s['columns'])))
                if not re.fullmatch(r'[1-9]\d{0,2}',m['perpage']) or int(m['perpage'])>100:raise ValueError('Invalid explicit page size')
                if 'pageNo' in s:
                    value=str(s['pageNo'])
                    if not re.fullmatch(r'[1-9]\d*|\[##cms\.query\.[A-Za-z][\w-]*(?:\|(?:1|\(1\)))?##\]',value):raise ValueError('Unconfirmed/invalid pageNo syntax')
                    m['pageno']=value
            elif mode=='latest':m['perpage']=ident(s['count'])
            elif mode!='unlimited':raise ValueError('Unknown limit mode')
            tids=set(s.get('typeids',[]));pids=set(s.get('propertyids',[]))
            if s.get('contentIntro'):
                if actual_mid==1:pids.add(7244)
                else:tids.add(144)
            if c in ('service','project') and s.get('mid') is None and s.get('midAmbiguous',True) and (144 in s.get('typeids',[]) or 7244 in s.get('propertyids',[])):
                raise ValueError('Ambiguous MID: use contentIntro semantic binding or confirm MID first')
            if s.get('imageSize'):
                w,h=s['imageSize'];m['size']=f'{ident(w)}X{ident(h)}';tids.add(159)
            elif s.get('image'):tids.add(159)
            if any(type(x)!=int or x<=0 for x in tids|pids):raise ValueError('Invalid field ID')
            known={150,159,160,161,162,144}|{f['typeid'] for f in SCHEMAS.get(str(actual_mid),{}).get('fields',[]) if f['typeid'] is not None}
            if actual_mid==1 and 144 in tids:raise ValueError('Article intro uses propertyid=7244, not typeid=144')
            if tids-known:raise ValueError('Unlearned typeid '+str(sorted(tids-known)))
            for p in pids:
                if not schema_field(actual_mid,p):raise ValueError('Unlearned property '+str(p))
            if tids:m['typeid']=','.join(map(str,sorted(tids)))
            if pids:m['propertyid']=','.join(map(str,sorted(pids)))
            if s.get('link'):m['link']=s['link'] # explicit actual routing target, not inferred
        else:raise ValueError('Unsupported purpose '+purpose)
        gkey=(scope,tuple(sorted(b.items()))); group=groups.setdefault(gkey,{})
        mk=tuple(sorted(m.items())); ns=names
        if mk not in group:
            desktop=s.get('mobileOf')
            if desktop:
                base=bindings[desktop]['output'].split('.',1)[1]
                n=base+'-vmobile';i=2
                while n.lower() in ns:n=f'{base}-{i}-vmobile';i+=1
            else:
                base=re.sub(r'[^a-zA-Z0-9_-]','_',s.get('member',sid));base='m_'+base if not base or not base[0].isalpha() else base; n=base;i=2
                while n.lower() in ns:n=f'{base}_{i}';i+=1
            ns.add(n.lower());group[mk]=n
        bindings[sid]={'semanticFields':({'content_intro':'prp_7244' if 7244 in pids else 'type_144'} if s.get('contentIntro') and ep=='basiscore/list' else {}),'output':'db.'+group[mk],'fields':sorted(field_set(ep,m)),'scope':scope,'mid':mid,'endpoint':ep,'member':m}
    if planning:
        for binding in bindings.values():binding['fields']=sorted(set(binding['fields'])|set(binding['semanticFields']))
    def attrs(d):return ' '.join(f'{k}="{html.escape(v,quote=True)}"' for k,v in d.items())
    producers={}
    for (scope,b),ms in groups.items():
        code='<basis '+attrs(dict(b))+'>\n'+''.join('    <member '+attrs({k:(f'select * from [db.{n}] where typeid=250 and prpid=7246' if v=='__article_body_self__' else v) for k,v in dict(dict(m),name=n).items()})+'></member>\n' for m,n in ms.items())+'</basis>\n'
        producers[scope]=producers.get(scope,'')+code
    return bindings,{} if planning else producers
