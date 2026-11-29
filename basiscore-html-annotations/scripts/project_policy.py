"""Project-wide gates for optional headings and genuinely shared CALLs."""
import copy, hashlib, json
from collections import defaultdict
from bs4 import BeautifulSoup


def enforce_project_policy(front, plan):
    plan=copy.deepcopy(plan)
    pages=plan['pages']; sources=plan['sources']
    inventory={str(p.relative_to(front)) for p in front.rglob('*.html')}
    if set(pages)!=inventory:
        raise ValueError('Review ALL HTML pages before extracting CALLs: '+str(sorted(inventory-set(pages))))
    opt=plan.get('dynamicStaticHeadings',False)
    if not isinstance(opt,bool):raise ValueError('dynamicStaticHeadings requires explicit boolean approval')
    soups={p:BeautifulSoup((front/p).read_bytes().decode('utf8'),'html.parser') for p in pages}
    def select(s,sel):
        n=s.select(sel)
        if len(n)!=1:raise ValueError('Ambiguous project selector '+sel)
        return n[0]
    removed=[]; groups=defaultdict(list)
    for p,entry in pages.items():
        rs=entry['regions']; kept=[]
        for r in rs:
            if r['kind']=='dynamic':
                # Explicit classification is required for span/label headings; data titles
                # in list/show/breadcrumbs are not static headings.
                role=r.get('headingRole')
                src=sources.get(r.get('source'),{})
                node=select(soups[p],r['selector'])
                headings={'h1','h2','h3','h4','h5','h6'}
                standalone_heading=(node.name in headings or any(a.name in headings for a in node.parents))
                if role is None and standalone_heading and src.get('purpose')=='view' and src.get('content')=='article' and not src.get('current'):
                    # A fixed article used solely for a heading needs explicit classification
                    # as genuine editorial content or explicit user opt-in.
                    role='static'
                if role not in (None,'static','content'):raise ValueError('Invalid headingRole')
                if role=='static' and not opt:
                    if any(x.get('parent')==r['id'] for x in rs):raise ValueError('Static heading cannot own other regions')
                    removed.append((p,r['id']));continue
                before=sum(len(f.get('bindings',[])) for f in r.get('faces',[]))
                for f in r.get('faces',[]):
                    f['bindings']=[b for b in f.get('bindings',[]) if opt or b.get('headingRole')!='static']
                if not opt and before and not any(f.get('bindings') for f in r.get('faces',[])):
                    if any(x.get('parent')==r['id'] for x in rs):raise ValueError('Heading region cannot own other regions')
                    removed.append((p,r['id']));continue
            kept.append(r)
            if r['kind']=='call':
                s=soups[p]; n=select(s,r['selector']); parts=[str(n)]
                if r.get('endSelector'):
                    end=select(s,r['endSelector'])
                    while n is not end:
                        n=n.find_next_sibling()
                        if n is None:raise ValueError('Invalid CALL range')
                        parts.append(('after' if any(n is select(s,x['selector']) for x in r.get('mergedDependencies',[])) else '')+str(n))
                for extra in r.get('headerParts',[])+r.get('detachedParts',[]):parts.append(extra['placement']+str(select(s,extra['selector'])))
                groups[r['fragment']].append((p,r,hashlib.sha256('\n'.join(parts).encode()).hexdigest()))
        entry['regions']=kept
    # Single-page candidates stay inline. Different markup is not proof of sharing:
    # require a reviewed variant mapping with exact occurrence hashes and reason.
    inlined=[]; evidence={}
    for frag,occ in groups.items():
        page_set=sorted({p for p,_,_ in occ}); hashes={p:h for p,_,h in occ}
        if len(page_set)<2:
            for p,r,_ in occ:
                rs=pages[p]['regions'];rs.remove(r)
                for d in rs:
                    if d.get('detachedOwner')==r['id']:d.pop('detachedOwner')
                    if d.get('parent')==r['id']:
                        if r.get('parent'):d['parent']=r['parent']
                        else:d.pop('parent',None)
                for s in sources.values():
                    if s['scope']==frag:s['scope']=p
                inlined.append({'page':p,'fragment':frag})
            continue
        if len(set(hashes.values()))>1:
            reviewed=plan.get('reviewedIncludes',{}).get(frag,{})
            if reviewed.get('hashes')!=hashes or not str(reviewed.get('reason','')).strip():
                raise ValueError('CALL variants require explicit equivalence review (or keep inline): '+frag+' '+json.dumps(hashes))
        evidence[frag]={'pages':page_set,'hashes':hashes,'exact':len(set(hashes.values()))==1}
    # Unused heading-only sources are eliminated before the ID request.
    used=set()
    for entry in pages.values():
        for r in entry['regions']:
            used.update(x for x in (r.get('source'),r.get('fallbackSource')) if x)
            used.update(r.get('emptySources',[]))
    plan['sources']={k:s for k,s in sources.items() if k in used}
    plan['policyAudit']={'allPages':sorted(inventory),'sharedIncludes':evidence,'inlinedSingletons':inlined,'staticHeadings':removed,'dynamicStaticHeadings':opt}
    return plan


def verify_output_includes(outputs):
    """Count distinct reachable root pages, not occurrences or unused INCs."""
    usage=defaultdict(set)
    def walk(name,page,stack):
        if name in stack:raise ValueError('CALL cycle: '+name)
        if name not in outputs:raise ValueError('Missing CALL target: '+name)
        for tag in BeautifulSoup(outputs[name],'html.parser').find_all('basis',core='call'):
            dest=tag.get('file','');usage[dest].add(page);walk(dest,page,stack|{name})
    for name in outputs:
        if name.endswith(('.html','.bc')):walk(name,name,set())
    for name in outputs:
        if name.endswith('.inc') and len(usage[name])<2:raise ValueError('INC must be used in at least two distinct pages: '+name)
    return {k:sorted(v) for k,v in usage.items()}
