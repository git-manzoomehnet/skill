"""Design-aware, reviewed plan macros. No arbitrary selector or schema inference.
All selectors and design decisions are authored by the skill after full-site review.
"""
import copy, re, hashlib
from pathlib import Path
from bs4 import BeautifulSoup
from smart_annotate import Offsets

ARTICLE={'article','blog','news'}

def one(root,sel):
    if sel==':self':return root
    ns=root.select(sel)
    if len(ns)!=1:raise ValueError(f'dev30 selector {sel!r}: expected one, got {len(ns)}')
    return ns[0]

def fields(template):
    # Owner-approved BasisCore animation suffix; do not treat rownumber0 as a column.
    return ['rownumber' if t=='rownumber0' else t for t in re.findall(r'@([\w]+)',template)]

def region(p,rid):
    rs=[r for r in p['regions'] if r['id']==rid]
    if len(rs)!=1:raise ValueError('Missing or ambiguous region '+rid)
    return rs[0]

def put_binding(f,b):
    old=[x for x in f.get('bindings',[]) if x['selector']==b['selector'] and x.get('attr')==b.get('attr') and x.get('textIndex')==b.get('textIndex')]
    for x in old:f['bindings'].remove(x)
    f.setdefault('bindings',[]).append(b)

def insert_before(raw,sel,markup,append=False):
    soup=BeautifulSoup(raw,'html.parser');n=one(soup,sel);dom=soup.find_all(True);o=Offsets(raw).nodes
    if [x.name for x in dom]!=[x['tag'] for x in o]:raise ValueError('Design insertion parser mismatch')
    i=next(i for i,x in enumerate(dom) if x is n);pos=o[i]['start']
    if append:
        end=o[i]['end'];m=re.search(r'</'+re.escape(n.name)+r'\s*>$',raw[:end],re.I) if end else None
        if not m:raise ValueError('Cannot append to unclosed breadcrumb')
        pos=m.start()
    frag=BeautifulSoup(markup,'html.parser')
    if frag.find(['script','style','basis','html','body','head']):raise ValueError('Design insertions may only add reviewed HTML markup')
    return raw[:pos]+markup+'\n'+raw[pos:]

def prepare_front(front,plan,staging):
    """Copy HTML only; additions are explicit and logged. External assets untouched."""
    plan=copy.deepcopy(plan); pages=plan['pages'];src=plan['sources']; audit=[]
    actual={str(f.relative_to(front)) for f in front.rglob('*.html')}
    if actual!=set(pages):raise ValueError('Review all HTML pages before dev30 design decisions')
    original={n:(front/n).read_bytes().decode('utf8') for n in pages}
    # A reviewed breadcrumb example is evidence of a site convention. Never add on a site without one.
    nav_examples=[]
    for n,p in pages.items():
        soup=BeautifulSoup(original[n],'html.parser')
        for b in p.get('breadcrumbs',[]):
            if not p.get('navigationRepair'):
                one(soup,b['first']);nav_examples.append(n)
    for n,p in pages.items():
        raw=original[n];repair=p.pop('navigationRepair',None)
        if repair:
            if not nav_examples:raise ValueError('No existing site breadcrumb: do not invent navigation')
            if repair.get('referencePage') not in nav_examples or not str(repair.get('designReview','')).strip():raise ValueError('Breadcrumb repair requires reviewed existing page and design')
            raw=insert_before(raw,repair.get('appendTo',repair.get('before')),repair['html'],append='appendTo' in repair);audit.append({'page':n,'kind':'navigation-added','reference':repair['referencePage']})
        if nav_examples and p.get('pageType') in ('list','show') and not p.get('breadcrumbs') and not p.get('navigationReview'):
            raise ValueError('Review missing breadcrumb on '+n+' (existing site convention)')
        soup=BeautifulSoup(raw,'html.parser')
        # Search result sources are exactly the sources actually printed on this page.
        search_regions=[r for r in p['regions'] if src.get(r.get('source'),{}).get('purpose')=='search']
        if search_regions:
            ids=list(dict.fromkeys(r['source'] for r in search_regions));cfg=p.get('search',{})
            for r in search_regions:
                if r.get('command','print')!='print':raise ValueError('Search results need PRINT layout')
                root=one(soup,r['selector'])
                if root.name!='section' and not r.get('fullResultLayoutReviewed'):raise ValueError('Search results require complete section layout: '+r['id'])
                if any(f['selector']==':self' for f in r.get('faces',[])):raise ValueError('Search results require cards inside full layout')
            groups=[r for r in p['regions'] if r.get('command')=='group' and (set(r.get('emptySources',[]))&set(ids) or r.get('id')=='search-empty')]
            if len(groups)>1:raise ValueError('One combined no-results Group is required')
            if groups:
                g=groups[0];g['emptySources']=ids;g['showWhenEmpty']=True
            else:
                sel=cfg.get('emptySelector')
                if not sel and len(soup.select('[data-empty]'))==1:sel='[data-empty]'
                if not sel:
                    sel='#bc-search-empty'
                    if soup.select(sel):raise ValueError('Search empty ID collision')
                    markup=cfg.get('emptyHtml','<p id="bc-search-empty" role="status" class="text-center py-24">نتیجه‌ای یافت نشد. لطفاً واژه دیگری جستجو کنید.</p>')
                    if not BeautifulSoup(markup,'html.parser').select_one(sel):raise ValueError('Search emptyHtml must include #bc-search-empty')
                    raw=insert_before(raw,cfg.get('before',search_regions[0]['selector']),markup)
                    audit.append({'page':n,'kind':'search-empty-added'})
                p['regions'].append({'id':'search-empty','kind':'dynamic','command':'group','selector':sel,'emptySources':ids,'showWhenEmpty':True})
            audit.append({'page':n,'kind':'search-group','sources':ids})
        soup=BeautifulSoup(raw,'html.parser')
        # Featured and rest may be separated by arbitrary layout; retain one data member.
        for pair in p.get('featuredLists',[]):
            a,b=region(p,pair['featured']),region(p,pair['rest']);sid=a['source']
            if b['source']!=sid or src[sid]['purpose']!='list':raise ValueError('Featured and rest must share a List source')
            count=pair.get('count',1)
            if type(count)!=int or count<1:raise ValueError('Invalid featured count')
            if len(a['faces'])!=1 or len(b['faces'])!=1:raise ValueError('Complex featured design requires explicit nonoverlapping filters')
            a['faces'][0]['filter']='rownumber=1' if count==1 else f'rownumber<{count+1}'
            b['faces'][0]['filter']=f'rownumber>{count}'
            audit.append({'page':n,'kind':'featured-list','source':sid,'count':count})
        for pair in p.get('sidebarFallbacks',[]):
            r=region(p,pair['region']);sid=r['source'];s=src[sid]
            if s['purpose']!='related' or s['content'] not in ARTICLE or not s.get('current') or s.get('destination') not in ('article','product'):raise ValueError('Sidebar fallback requires current Article Show related products/articles')
            if not str(pair.get('designReview','')).strip():raise ValueError('Review sidebar design before fallback')
            key=pair['source'];new={k:copy.deepcopy(v) for k,v in s.items() if k not in ('current','objectKey','objectId','destination','destinationMid','destinationMidKey','mid','midKey','midAmbiguous','navigationRootKey','categoryQuery','categoryKey','categoryId','allObjects','member','mobileOf')}
            new.update(purpose='fallback',content=s['destination'])
            if s.get('destinationMid'):new['mid']=s['destinationMid']
            if pair.get('categoryId'):new['categoryId']=pair['categoryId']
            else:new['categoryKey']=pair['categoryKey']
            if pair.get('count'):new.update(limit='latest',count=pair['count'])
            if key in src and src[key]!=new:raise ValueError('Conflicting fallback source '+key)
            src[key]=new;r['fallbackSource']=key
            audit.append({'page':n,'kind':'sidebar-fallback','related':sid,'fallback':key})
        for v in p.get('articleVideos',[]):
            root=one(soup,v['selector']);video=one(root,v.get('videoSelector','video'));media=one(root,v.get('mediaSelector','video source'))
            if video.name!='video' or media.name not in ('source','video'):raise ValueError('Reviewed article video must use video/source element')
            sid=v['source'];s=src.get(sid)
            if s is None:src[sid]=s={'scope':n,'content':'article','purpose':'media','current':True,'mediaKind':'video'}
            if s.get('purpose')!='media' or not s.get('current') or s.get('mediaKind')!='video' or s.get('content') not in ARTICLE:raise ValueError('Video must use current article Media')
            b=[{'selector':v.get('mediaSelector','video source'),'attr':'src','template':'/@largeIMG'}]
            if v.get('labelFromName'):b.append({'selector':v.get('videoSelector','video'),'attr':'aria-label','field':'name'})
            if v.get('posterField'):b.append({'selector':v.get('videoSelector','video'),'attr':'poster','template':'/@'+v['posterField']})
            f={'selector':':self','bindings':b}
            if v.get('single',True):f['filter']='rownumber=1'
            p['regions'].append({'id':v['id'],'kind':'dynamic','selector':v['selector'],'source':sid,'faces':[f]})
            audit.append({'page':n,'kind':'article-video','source':sid})
        # Explicit pairs and timing templates are authored after CSS/JS review.
        # Apply to every prototype before structural equivalence compression.
        for r in p['regions']:
            if r.get('kind')!='dynamic' or not r.get('source'):continue
            s=src[r['source']];root=one(soup,r['selector'])
            for f in r.get('faces',[]):
                face=one(root,f['selector'])
                pair=f.get('imagePair',r.get('imagePair'))
                if pair:
                    if s['purpose'] not in ('list','related','search','fallback') or not s.get('imageSize'):raise ValueError('Image pair requires sized List')
                    main,hover=one(face,pair['main']),one(face,pair['alternate'])
                    if main is hover or main.name!='img' or hover.name!='img' or not str(pair.get('review','')).strip():raise ValueError('Review both content images and their role')
                    w,h=s['imageSize'];sized=f'{w:05d}X{h:05d}prp'
                    for sel,val in [(pair['main'],'type_159'),(pair['alternate'],sized)]:
                        put_binding(f,{'selector':sel,'attr':'src','template':'/@'+val});put_binding(f,{'selector':sel,'attr':'alt','field':'title'})
                for b in r.get('rowAttributes',[])+f.get('rowAttributes',[]):
                    node=one(face,b['selector'])
                    if not node.has_attr(b['attr']) or not str(b.get('review','')).strip() or 'rownumber' not in fields(b['template']):raise ValueError('Row-dependent attribute requires reviewed existing attribute and rownumber template')
                    put_binding(f,{k:b[k] for k in ('selector','attr','template')})
        dest=staging/n;dest.parent.mkdir(parents=True,exist_ok=True);dest.write_text(raw,encoding='utf8')
    plan['dev30Audit']={'designActions':audit,'originalSha256':{n:hashlib.sha256(raw.encode()).hexdigest() for n,raw in original.items()}}
    return plan
