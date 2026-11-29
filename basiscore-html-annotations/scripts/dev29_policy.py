"""Plan improvements; conservative structural equivalence and reviewed relocation."""
import copy,re,json
from bs4 import BeautifulSoup
from semantic_coverage import selector,text_nodes,candidates

def one(root,s):
    if s==':self':return root
    ns=root.select(s)
    if len(ns)!=1:raise ValueError('Invalid selector '+s)
    return ns[0]

def signature(root,f):
    node=one(root,f['selector']);clone=BeautifulSoup(str(node),'html.parser').find(True)
    for b in f.get('bindings',[]):
        n=one(clone,b['selector']);a=b.get('attr');v=json.dumps({k:v for k,v in b.items() if k!='selector'},sort_keys=True,ensure_ascii=False)
        if a:n[a]=v
        elif 'textIndex' in b:
            t=text_nodes(n);t[b['textIndex']].replace_with(v)
        else:n.clear();n.append(v)
    return str(clone),json.dumps({k:v for k,v in f.items() if k not in ('selector','mocks','filter')},sort_keys=True)

def compress(root,faces):
    # Only consecutive equality-filtered prototypes; preserve all static attributes,
    # scripts and animation delay unless explicitly bound to the same template.
    result=[];i=0
    while i<len(faces):
        f=faces[i];m=re.fullmatch(r'rownumber\s*=\s*(\d+)',f.get('filter',''),re.I)
        if not m or f.get('mocks'):result.append(f);i+=1;continue
        start=int(m[1]);end=start;j=i+1;sig=signature(root,f);a=one(root,f['selector'])
        while j<len(faces):
            g=faces[j];q=re.fullmatch(r'rownumber\s*=\s*(\d+)',g.get('filter',''),re.I);b=one(root,g['selector'])
            if not q or int(q[1])!=end+1 or g.get('mocks') or a.find_next_sibling() is not b or signature(root,g)!=sig:break
            end+=1;j+=1;a=b
        if j>i+1:
            f=copy.deepcopy(f);f['mocks']=[x['selector'] for x in faces[i+1:j]];f['filter']=(f'rownumber>{start-1} and ' if start>1 else '')+f'rownumber<{end+1}'
        result.append(f);i=j
    return result

def optimize_plan(front,plan):
    plan=copy.deepcopy(plan);sources=plan['sources'];moved=[];optimized=[]
    for page,p in plan['pages'].items():
        soup=BeautifulSoup((front/page).read_bytes().decode('utf8'),'html.parser');rs=p['regions']
        expand_navigation(page,p,sources)
        complete_reviewed_contact(soup,rs,sources,page,p)
        for r in rs:
            if r.get('kind')=='dynamic' and r.get('command','print')=='print' and len(r.get('faces',[]))>1:
                n=len(r['faces']);r['faces']=compress(one(soup,r['selector']),r['faces'])
                if n!=len(r['faces']):optimized.append({'page':page,'region':r['id'],'before':n,'after':len(r['faces'])})
        # A reviewed relocation is explicit and project-specific. A fixed class by
        # itself is NOT sufficient. Owner must be a direct body sibling.
        for r in list(rs):
            if r['kind']!='call' or not r.get('relocateTo'):continue
            target=r['relocateTo'];proof=r.get('relocationReview',{})
            if target not in ('header.inc','footer.inc') or not all(str(proof.get(k,'')).strip() for k in ('css','js','parent','presence')):raise ValueError('Relocation requires CSS, JS, parent and presence review')
            owners=[x for x in rs if x['kind']=='call' and x.get('fragment')==target];n=one(soup,r['selector'])
            if r.get('parent') or r.get('endSelector') or n.parent is not soup.body:raise ValueError('Relocation requires direct body sibling')
            if any(x['kind']=='call' and x.get('parent')==r['id'] for x in rs):raise ValueError('Nested CALL in relocated part')
            owner=owners[0] if len(owners)==1 else None
            if len(owners)>1:raise ValueError('Ambiguous relocation owner')
            if owner:
                if one(soup,owner['selector']).parent is not soup.body:raise ValueError('Relocation owner must be direct body sibling')
                owner.setdefault('detachedParts',[]).append({'id':r['id'],'selector':r['selector'],'placement':'after'})
            for x in rs:
                if x.get('parent')!=r['id']:continue
                x.pop('parent');scope=target if owner else page
                if owner:x['detachedOwner']=owner['id']
                if x.get('source'):
                    sid=x['source'];old=sources[sid];new={**old,'scope':scope}
                    # Reuse exactly matching contact/member semantics, not merely equal IDs.
                    match=next((k for k,v in sources.items() if v==new),None)
                    if not match:match=sid+'.'+re.sub(r'[^\w]','_',scope);sources[match]=new
                    x['source']=match
            rs.remove(r);moved.append({'page':page,'part':r['id'],'owner':target if owner else 'inline','review':proof})
    plan['dev29Audit']={'faceCompression':optimized,'relocations':moved};return plan

def expand_navigation(page,p,sources):
    """Explicit reviewed breadcrumb macro. No guessed route or root ID."""
    for b in p.pop('breadcrumbs',[]):
        mode=b['mode'];sid=b['source'];s=sources[sid]
        if mode not in ('list','show'):raise ValueError('Navigation mode must be list/show')
        if not s.get('navigationRootKey'):s['navigationRootKey']=s['content']+'.navigation.root'
        s['purpose']='category_breadcrumb' if mode=='list' else 'navigation'
        if mode=='list':s['categoryQuery']=True;s.pop('current',None)
        else:s['current']=True
        reg={'id':b['id'],'kind':'dynamic','selector':b['first'],'endSelector':b['lastCategoryMock'],'faceEndSelector':b['separator'],'source':sid,'faces':[{'selector':':self','bindings':[{'selector':b.get('linkSelector','a'),'field':'title'},{'selector':b.get('linkSelector','a'),'attr':'href','template':'/@link'}]}]}
        p['regions'].append(reg)
        if mode=='show':
            view=b['viewSource'];v=sources[view]
            if v['purpose']!='view' or not v.get('current') or v['content']!=s['content']:raise ValueError('Show breadcrumb must reuse current object View')
            p['regions'].append({'id':b['id']+'-title','kind':'dynamic','selector':b['title'],'source':view,'headingRole':'content','faces':[{'selector':':self','filter':'typeid=150','bindings':[{'selector':':self','field':'answer'}]}]})


def complete_reviewed_contact(soup,rs,sources,page,p):
    """Only fill contact candidates in an explicitly reviewed object boundary.
    Icon-only telephone anchors require a verified raw number field; leave flagged.
    """
    for scope in p.get('contactScopes',[]):
        sid=scope['source'];src=sources[sid];root=one(soup,scope['selector'])
        if src['content']!='company' or src['purpose']!='view' or src.get('lid',1)!=1:raise ValueError('Contact automation requires reviewed Persian company View')
        existing=set()
        for r in rs:
            if r['kind']!='dynamic':continue
            n=one(soup,r['selector'])
            for f in r.get('faces',[]):
                face=one(n,f['selector'])
                for bind in f.get('bindings',[]):existing.add(id(one(face,bind['selector'])))
                for mock in f.get('mocks',[]):existing.update(id(x) for x in [one(n,mock),*one(n,mock).find_all(True)])
        for i,c in enumerate(candidates(str(soup))):
            n=one(soup,c['selector'])
            if n is not root and not any(a is root for a in n.parents):continue
            if id(n) in existing or c['kind'] not in ('address','social','phone','email'):continue
            f={'selector':':self','bindings':[]}
            if c['kind']=='social':
                from project_contract import social_text
                if c['social'] not in social_text(5,1):continue
                f['social']=c['social'];f['bindings']=[{'selector':':self','attr':'href','field':'largetext'}]
            elif c['kind']=='address':
                f['property']=9872;bind={'selector':':self','field':'answer'}
                if n.find(True):
                    if len(text_nodes(n))!=1:continue
                    bind['textIndex']=0
                f['bindings']=[bind]
            else:
                # @answer may be an entire <a>; do not nest it or invent raw href.
                if n.find(True):continue
                f['property']=7283 if c['kind']=='phone' else 9870
                if c['kind']=='email':
                    from project_contract import SCHEMAS
                    fields=[x for x in SCHEMAS['5']['fields'] if x['typeid']==242]
                    if len(fields)!=1:continue
                    f['property']=fields[0]['prpid']
                f['bindings']=[{'selector':':self','field':'answer','replaceElement':True}]
            d={'id':scope.get('id','contact-auto')+'-'+str(i),'kind':'dynamic','selector':c['selector'],'source':sid,'faces':[f]}
            if scope.get('parent'):d['parent']=scope['parent']
            rs.append(d);existing.add(id(n))
