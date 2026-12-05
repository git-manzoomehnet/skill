"""Owner-supplied native paging and comment module, separate from Schema forms.
Plan selectors preserve the design; unknown designs fail rather than fabricate markup.
"""
import copy, re, html
from pathlib import Path
from bs4 import BeautifulSoup, NavigableString
from dev32_policy import parse, splice, require_node, attrs
from project_contract import QUERY_ID, QUERY_CAT

PAGE_NO='[##cms.query.pageno|(1)##]'
SCRIPT_PATH='js/basis-comments.js'
SCRIPT_URL='/'+SCRIPT_PATH
ENDPOINTS={'captcha.bc','add-comment.bc'}
MESSAGE_KEYS=('success','invalid','network','captchaError','captchaMissing','captchaRefreshFailure')
RESERVED={'bccomment','bccommentcaptcha','bcpagingroute','bccommentresult','bccommentlogin'}
CAPTCHA='''<basis core="dbsource" source="trust_login" name="bccommentcaptcha" cache="refresh">
    <member name="code" type="scalar" request="captcha" />
</basis>'''
# The legacy wire name mmmm is retained, independently of clean internal naming.
ADD='''<basis core="dbsource" source="trust_login" name="bccommentlogin" rkey="[##cms.cookie.rkey##]">
    <member name="userid" type="scalar" request="userid" />
</basis>
<basis core="dbsource" source="userbehavior" name="bccommentresult" parentid="[##cms.query.parentid|(0)##]"
       usedforid="[##cms.form.usedforid##]" userid="0" title="[##cms.form.title##]" comment="_comment"
       username="[##cms.form.name##]" captcha="[##cms.form.captcha##]" captchaid="[##cms.form.captchaid##]"
       mid="[##cms.form.mmmm##]">
    <member name="action" type="scalar" request="comment" />
    <params><add name="comment" value="[##cms.form.comment##]" /></params>
</basis>
<basis core="print" datamembername="bccommentresult.action">
    <face filter="Column1='ok'"><p data-comment-status="ok">دیدگاه شما با موفقیت ثبت گردید.</p></face>
    <face filter="Column1='not ok'"><p data-comment-status="not ok">تصویر وارد شده صحیح نمی باشد.</p></face>
</basis>
'''
CAPTCHA_ENDPOINT=CAPTCHA+'''
<basis core="print" datamembername="bccommentcaptcha.code">
    <face><img src="/@captcha" height="50" width="135" alt="کپچا فرم" loading="lazy" />
        <input type="hidden" name="captchaid" value="@captcha" />
    </face>
</basis>
'''

def descendants(root,node): return node is root or any(x is root for x in node.parents)
def relative(root,selector): return root if selector==':self' else require_node(root,selector)
def is_paging(n):
    if n.name in ('script','style','basis','form','input'):return False
    words=' '.join([str(n.get('id','')),*n.get('class',[]),str(n.get('aria-label',''))])
    return bool(re.search(r'(?i)(?:^|[\s_-])(?:pagination|paging|page-numbers|pagenav|page-navigation)(?:$|[\s_-])|صفحه.?بندی',words)) and bool(n.find('a') or n.find('button'))
def is_comment(n):
    words=' '.join([str(n.get('id','')),*n.get('class',[]),str(n.get('action','')),str(n.get('aria-label',''))])
    return bool(re.search(r'comment|دیدگاه|نظرات',words,re.I) or n.find(['textarea','_textarea'],attrs={'name':'comment'}))
def module_candidates(s):
    from semantic_coverage import selector
    found=[]
    for n in s.find_all(True):
        kind='paging' if is_paging(n) else 'comments' if n.name=='form' and is_comment(n) else None
        if kind:found.append({'kind':kind,'selector':selector(n),'hint':n.get_text(' ',strip=True)[:160]})
    return found

def ensure_page_local(s, p, root):
    for r in p['regions']:
        if r['kind']=='static':continue
        n=require_node(s,r['selector'])
        if descendants(n,root) or descendants(root,n):raise ValueError('Module overlaps CALL/dynamic region; use separate page-local region: '+r['id'])

def prepare(front,plan,asset_front=None):
    """Existing plans remain reproducible; new CLI plans explicitly cover candidates."""
    audit={}
    for page,p in sorted(plan['pages'].items()):
        s=BeautifulSoup((front/page).read_text(encoding='utf-8'),'html.parser'); meta=p.get('seo',{}); pg=p.get('paging'); cm=p.get('comments'); markers=[]; roots=[]
        if pg:
            if meta.get('kind')!='list':raise ValueError('Paging requires a List page')
            sid=pg['source']; src=plan['sources'].get(sid,{})
            if src.get('scope')!=page or src.get('purpose')!='list' or src.get('limit')!='pagination' or not src.get('categoryQuery'):
                raise ValueError('Paging needs page-local paginated category list; other routing requires review')
            if src.get('pageNo') not in (None,PAGE_NO,'[##cms.query.pageno|1##]'):raise ValueError('Use native pageno default (1)')
            src['pageNo']=PAGE_NO
            if 'pageSize' in pg:
                if type(pg['pageSize']) is not int or not 1<=pg['pageSize']<=100:raise ValueError('Invalid explicit page size')
                src['pageSize']=pg['pageSize']
            if type(pg.get('count',3)) is not int or not 1<=pg.get('count',3)<=20:raise ValueError('Invalid paging count')
            if pg.get('route','auto') not in ('auto','query','pretty'):raise ValueError('Unknown paging route')
            if pg.get('route')=='pretty' and not str(pg.get('routeEvidence','')).strip():raise ValueError('Pretty route requires evidence')
            root=require_node(s,pg['selector']); ensure_page_local(s,p,root); roots.append(root)
            paging_markup(root,pg,'db.example','db.example-paging','?pageno=@page') # structural check now
            markers.append((pg['selector'],'paging'))
        if cm:
            if meta.get('kind')!='show':raise ValueError('Comments need current Show object')
            sid=cm['objectSource']; src=plan['sources'].get(sid,{})
            if src.get('scope')!=page or not src.get('current') or src.get('purpose') not in ('list','view'):raise ValueError('Comments need current Show source MID')
            root=require_node(s,cm['selector']); ensure_page_local(s,p,root); roots.append(root)
            form=relative(root,cm['form']);
            if form.name!='form':raise ValueError('Comment form selector must select form')
            if cm.get('identity','guest')!='guest':raise ValueError('Authenticated comment mapping needs verified server contract')
            if not str(cm.get('listenerReview','')).strip():raise ValueError('Review existing comment submit/refresh listeners')
            if meta['lid']!=1 and set(cm.get('messages',{}))!=set(MESSAGE_KEYS):raise ValueError('Non-Persian comments require localized messages')
            if any(not isinstance(v,str) or not v.strip() for v in cm.get('messages',{}).values()):raise ValueError('Invalid comment message')
            if not str(cm.get('prototypeReview','')).strip():raise ValueError('Review comment prototypes for mock authors, dates and avatars')
            if cm.get('idRenames'):
                if not str(cm.get('renameReview','')).strip():raise ValueError('ID rename requires CSS/JS and reference review')
                for old,new in cm['idRenames'].items():
                    if not re.fullmatch(r'[A-Za-z][\w-]*',new) or len(s.find_all(id=old))!=1 or s.find(id=new):raise ValueError('Unsafe comment ID rename '+old)
                    # Reject an obvious reference in original inline CSS/JS and external project assets; never mutate those files.
                    patterns=(r'(?<![\w-])#'+re.escape(old)+r'(?![\w-])',r'["\']'+re.escape(old)+r'["\']')
                    texts=[t.get_text() for t in s.find_all(['script','style'])]
                    for asset in (asset_front or front).rglob('*'):
                        if asset.is_file() and asset.suffix.lower() in ('.css','.js','.mjs'):texts.append(asset.read_text(encoding='utf-8',errors='replace'))
                    if any(re.search(pat,txt) for txt in texts for pat in patterns):raise ValueError('ID rename would break CSS/JS: '+old)
                    for x in s.find_all(True):
                        if descendants(root,x):continue
                        if x.get('href')=='#'+old or any(old in str(x.get(k,'')).split() for k in ('for','aria-labelledby','aria-describedby','aria-controls','aria-owns','list','form')):raise ValueError('ID rename has external HTML reference: '+old)
            decisions=[d for d in p.get('forms',[]) if d.get('mode')=='comment']
            if len(decisions)!=1 or require_node(s,decisions[0]['selector']) is not form:raise ValueError('Comment form needs mode=comment (not schema/static)')
            comment_markup(root,cm,1) # structural check
            markers.append((cm['selector'],'comments'))
            markers.append((decisions[0]['selector'],'comment-form'))
        elif any(d.get('mode')=='comment' for d in p.get('forms',[])):raise ValueError('Missing comments plan')
        exceptions=p.get('moduleExceptions',{})
        for n in s.find_all(True):
            typ='paging' if is_paging(n) else 'comments' if n.name=='form' and is_comment(n) else None
            if typ and not any(descendants(r,n) or descendants(n,r) for r in roots):
                from semantic_coverage import selector
                sel=selector(n)
                if not str(exceptions.get(sel,'')).strip():raise ValueError('Unreviewed '+typ+' candidate '+page+': '+sel)
        if pg or cm:audit[page]={'paging':pg,'comments':cm,'markers':markers}
    if audit:plan['dev35Audit']=audit
    return plan

def annotate_preview(body,p):
    s,o=parse(body); edits=[]
    def mark(n,k,v):
        pos=o[id(n)]['open']-1
        if body[pos-1]=='/':pos-=1
        edits.append((pos,pos,' data-bc-module'+k+'="'+html.escape(v,quote=True)+'"'))
    pg=p.get('paging');cm=p.get('comments')
    if pg:
        root=require_node(s,pg['selector']);mark(root,'','paging');mark(root,'-source',pg['source'])
        items=relative(root,pg.get('items',':self'))
        for k,sel in pg['templates'].items():mark(relative(items,sel),'-role','paging-'+k)
        for sel in pg.get('mocks',[]):mark(relative(items,sel),'-role','paging-mock')
    if cm:
        root=require_node(s,cm['selector']);mark(root,'','comments');mark(root,'-source','userbehavior/listcomment')
        mark(relative(root,cm['form']),'-form','comment')
        for k,sel in cm['fields'].items():mark(relative(root,sel),'-role','comment-'+k)
        listing=relative(root,cm['list']);mark(listing,'-role','comment-list')
        item=relative(listing,cm['item']);mark(item,'-role','comment-level1');mark(relative(item,cm['commentText']),'-binding','@comment')
        if cm.get('reply'):
            reply=relative(item,cm['reply']);mark(reply,'-role','comment-level2');mark(relative(reply,cm['replyAuthor']),'-binding','@username');mark(relative(reply,cm['replyText']),'-binding','@comment')
        mark(relative(root if cm.get('emptyLayout') else listing,cm['empty']),'-role','comment-empty')
        for sel in cm.get('mocks',[]):mark(relative(listing,sel),'-role','comment-mock')
    return splice(body,edits)

def markup(tag):
    # HTML parser lowercases attributes; restore known SVG case in serialized templates.
    raw=str(tag)
    def svg(m):
        x=m[0]
        for a in ('viewBox','preserveAspectRatio','gradientUnits','gradientTransform','patternUnits','patternTransform','markerWidth','markerHeight','refX','refY','textLength','lengthAdjust','clipPathUnits','maskUnits','maskContentUnits'):
            x=re.sub(r'(?<=\s)'+a.lower()+r'=',a+'=',x)
        return x
    return re.sub(r'<svg\b.*?</svg>',svg,raw,flags=re.S|re.I)
def basis(code):return BeautifulSoup(code,'html.parser')
def bind_text(node,value):
    if node.find(True):raise ValueError('Select a leaf text slot to preserve markup/icons')
    node.clear();node.append(NavigableString(value))
def paging_markup(root,pg,source,paging,href):
    root=copy.copy(root); items=relative(root,pg.get('items',':self')); templates={}; used=set()
    for role,sel in pg['templates'].items():
        if role not in ('pre','active','number','nex'):raise ValueError('Unknown paging template role')
        n=relative(items,sel)
        if n.parent is not items or id(n) in used:raise ValueError('Paging prototypes must be distinct direct children')
        used.add(id(n));templates[role]=copy.copy(n)
    if not {'active','number'}<=set(templates):raise ValueError('Paging requires active and normal prototypes')
    for sel in pg.get('mocks',[]):
        n=relative(items,sel)
        if n.parent is not items or id(n) in used:raise ValueError('Paging mock must be distinct direct child')
        used.add(id(n))
    if any(id(n) not in used for n in items.find_all(True,recursive=False)):raise ValueError('Unreviewed paging children')
    if any(str(n).strip() for n in items.children if isinstance(n,NavigableString)):raise ValueError('Unexpected paging text outside prototypes')
    filters={'pre':"sta='pre'",'active':"sta='no' and page <> 0 and page="+PAGE_NO,'number':"sta='no' and page <> 0 and page <> "+PAGE_NO,'nex':"sta='nex'"}
    faces={}
    for role,n in templates.items():
        a=n if n.name=='a' else require_node(n,'a'); a['href']=href
        if role in ('active','number'):
            bind_text(relative(a,pg.get('numberText',':self')),'@page')
            if role=='active':a['aria-current']='page'
            else:a.attrs.pop('aria-current',None)
        # Never introduce row IDs that collide with the rest of the page.
        for el in [n,*n.find_all(True)]:
            if el.has_attr('id'):
                if el['id'].isdigit() or el['id']=='@page':el.attrs.pop('id')
                else:raise ValueError('Repeating paging ID needs coordinated selector review')
        faces[role]='<face filter="'+html.escape(filters[role],quote=True)+'">'+markup(n)+'</face>'
    items.clear()
    # Separate pre/number/nex groups keep the owner-supplied order.
    for roles in [('pre',),('active','number'),('nex',)]:
        code=''.join(faces[r] for r in roles if r in faces)
        if code:items.append(basis('<basis core="print" datamembername="'+paging+'">'+code+'</basis>'))
    return markup(root)

def comment_markup(root,cm,mid):
    root=copy.copy(root); form=relative(root,cm['form']); form['action']='/add-comment.bc';form['method']='POST';form['data-comment-form']='';form['data-comment-mid']=str(mid)
    if form.has_attr('onsubmit') or form.has_attr('bc-triggers'):raise ValueError('Existing comment submit handler must be explicitly migrated')
    for k,v in cm.get('messages',{}).items():
        if k not in MESSAGE_KEYS:raise ValueError('Unknown localized message')
        root['data-comment-message-'+re.sub(r'[A-Z]',lambda m:'-'+m[0].lower(),k)]=v
    fieldmap=cm['fields']; required={'author','comment','captcha','captchaId','captchaImage','refresh','result'}
    if not required<=set(fieldmap):raise ValueError('Incomplete comment field map')
    slots={k:relative(root,v) for k,v in fieldmap.items()}
    if len({id(x) for x in slots.values()})!=len(slots):raise ValueError('Comment slots must be distinct')
    for k in ('author','comment','captcha','captchaId','captchaImage','refresh'):
        if not descendants(form,slots[k]):raise ValueError('Comment field outside form: '+k)
    for k,nm,tag in [('author','title','input'),('comment','comment','textarea'),('captcha','captcha','input'),('captchaId','captchaid','input')]:
        n=slots[k]
        if n.name not in (tag,'_textarea' if tag=='textarea' else tag):raise ValueError('Wrong comment field type '+k)
        if n.name=='_textarea' and not str(cm.get('textareaSelectorReview','')).strip():raise ValueError('Review CSS/JS before changing _textarea to textarea')
        n.name=tag;n['name']=nm
        if k!='captchaId':n['required']='required'
    slots['captchaId']['type']='hidden'; slots['captchaId']['value']='[##bccommentcaptcha.code.captcha##]'
    img=slots['captchaImage'];
    if img.name!='img':raise ValueError('Comment captcha image expected')
    img['src']='/[##bccommentcaptcha.code.captcha##]';img['data-comment-captcha-image']=''
    refresh=slots['refresh'];refresh['data-comment-refresh']='';
    if refresh.has_attr('onclick') or refresh.has_attr('bc-triggers'):raise ValueError('Existing refresh handler must be explicitly migrated')
    if refresh.name=='button':refresh['type']='button'
    else:refresh['role']='button';refresh['tabindex']='0'
    result=slots['result'];
    if result.find(True):raise ValueError('Select leaf comment result slot, not its designed wrapper')
    result['data-comment-result']='';result['role']='status';result['aria-live']='polite';result.clear()
    for state,classes in cm.get('statusClasses',{}).items():
        if state not in ('success','error') or not isinstance(classes,str) or not re.fullmatch(r'[\w-]+(?: [\w-]+)*',classes):raise ValueError('Invalid reviewed status class')
        result['data-comment-'+state+'-class']=classes
    # Maintain hidden wire fields, do not convert this to Schema.
    for nm,value in [('usedforid',QUERY_ID),('mmmm',str(mid)),('userid','0'),('name','')]:
        matches=form.find_all('input',attrs={'name':nm})
        if len(matches)>1:raise ValueError('Duplicate comment wire '+nm)
        if matches:
            n=matches[0]
            if n.get('type')!='hidden':raise ValueError('Comment wire collides with visible field '+nm)
        else:
            n=basis('<input type="hidden" />').input;form.insert(0,n)
        n['name']=nm;n['value']=value
    expected={id(slots[x]) for x in ('author','comment','captcha','captchaId')}
    for n in form.find_all(['input','textarea','select']):
        if id(n) in expected or n.get('name') in ('usedforid','mmmm','userid','name'):continue
        if n.get('type') in ('submit','button','reset'):continue
        if n.get('type')=='file':raise ValueError('Native comment endpoint has no learned file upload contract')
        if not str(cm.get('extraFieldsReview','')).strip():raise ValueError('Additional comment field has no learned persistence contract: '+str(n.get('name')))
    if form.find_all('input',attrs={'name':'captchaid'})!=[slots['captchaId']]:raise ValueError('Duplicate captchaid')
    listing=relative(root,cm['list']); item=relative(listing,cm['item']); full=bool(cm.get('emptyLayout')); empty=relative(root if full else listing,cm['empty']);
    if item is empty or item.parent is None or (not full and item.parent is not empty.parent) or (full and (empty is listing or empty.parent is not listing.parent)):raise ValueError('Comment empty layout placement mismatch')
    if descendants(listing,form) or descendants(form,listing):raise ValueError('List and form must be independent')
    container=item.parent; mock=[relative(listing,x) for x in cm.get('mocks',[])];
    if any(n.parent is not container for n in mock):raise ValueError('Comment mocks must share item container')
    if any(not any(n is x for x in ([item,*mock] if full else [item,empty,*mock])) for n in container.find_all(True,recursive=False)):raise ValueError('Unreviewed comment list children')
    rootface=copy.copy(item); bind_text(relative(rootface,cm['commentText']),'@comment')
    if cm.get('authorText'):
        label=cm.get('guestLabel')
        if not isinstance(label,str) or not label.strip():raise ValueError('Explicit guest label required; do not repeat mock author')
        bind_text(relative(rootface,cm['authorText']),label)
    replycode=''
    if cm.get('reply'):
        reply=relative(rootface,cm['reply']);rep=copy.copy(reply)
        bind_text(relative(rep,cm['replyText']),'@comment');bind_text(relative(rep,cm['replyAuthor']),'@username')
        reply.replace_with(NavigableString('@child'));replycode='<face level="2">'+markup(rep)+'</face>'
    for n in [rootface,*rootface.find_all(True)]:
        if n.has_attr('id'):raise ValueError('Repeating comment ID requires selector review')
    if cm.get('reply') and any(n.has_attr('id') for n in [rep,*rep.find_all(True)]):raise ValueError('Repeating comment reply ID requires selector review')
    for n in [item,empty,*mock]:n.extract()
    faces='<face level="1">'+markup(rootface)+'</face>'+replycode+'<else-layout>'+markup(empty)+'</else-layout>'
    if full:
        container.append(NavigableString('@child'))
        listing.replace_with(basis('<basis core="view" datamembername="bccomment.list"><layout>'+markup(listing)+'</layout>'+faces+'</basis>'))
    else:container.append(basis('<basis core="view" datamembername="bccomment.list">'+faces+'</basis>'))
    for old,new in cm.get('idRenames',{}).items():
        n=root if root.get('id')==old else require_node(root,'#'+old);n['id']=new
        for x in [root,*root.find_all(True)]:
            for k in ('for','aria-labelledby','aria-describedby','aria-controls','aria-owns','list','form'):
                if x.has_attr(k):x[k]=' '.join(new if y==old else y for y in str(x[k]).split())
            if x.get('href')=='#'+old:x['href']='#'+new
    root['data-comment-module']='';return markup(root)

def replace_root(body,selector,fn):
    s,o=parse(body); n=require_node(s,selector);r=o[id(n)];return splice(body,[(r['start'],r['end'],fn(n))])

def apply(outputs,plan,bindings):
    report={'pages':{},'endpoints':[],'assets':[],'runtimeTested':False}
    if any(p.get('comments') for p in plan['pages'].values()) and any(re.search(r'<script\b[^>]*src=["\']/?js/basis-comments\.js',v,re.I) for v in outputs.values()):raise ValueError('Existing comment runtime needs migration')
    for page,p in sorted(plan['pages'].items()):
        pg=p.get('paging');cm=p.get('comments');rec={}
        if not (pg or cm):continue
        s=BeautifulSoup(outputs[page],'html.parser')
        if any(n.get('name') in RESERVED for n in s.find_all('basis',core='dbsource')):raise ValueError('Existing reserved module source; review migration')
        if pg:
            b=bindings[pg['source']]; source=b['output']; db,member=source.split('.',1); pname=member+'-paging'; paging=db+'.'+pname
            size=b['member']['perpage'];count=pg.get('count',3);s,o=parse(outputs[page]);producers=[n for n in s.find_all('basis',core='dbsource',attrs={'name':db}) if n.find('member',attrs={'name':member},recursive=False)]
            if len(producers)!=1:raise ValueError('Paging parent not unique')
            prod=producers[0]
            if prod.find('member',attrs={'name':pname}):raise ValueError('Paging member collision')
            pos=o[id(prod)]['end']-len('</basis>')
            pagingtag='<member '+attrs({'name':pname,'type':'list','request':'paging','perpage':size,'pageno':PAGE_NO,'count':count,'parentname':member})+' />\n'
            outputs[page]=splice(outputs[page],[(pos,pos,pagingtag)])
            route=pg.get('route','auto'); condition="'[##"+paging+".RowNumber##]' <> '' and '[##"+paging+".RowNumber##]' <> '1' and '[##"+source+".id##]' <> ''"
            def render(root):
                def group(href,cond):return '<basis core="group" if="'+html.escape(condition+cond,quote=True)+'">'+paging_markup(root,pg,source,paging,href)+'</basis>'
                if route=='pretty':return group('?pageno=@page','')
                if route=='query':return group('?catid='+QUERY_CAT+'&pageno=@page','')
                return group('?catid='+QUERY_CAT+'&pageno=@page'," and '[##bcpagingroute.category.link##]' = ''")+group('?pageno=@page'," and '[##bcpagingroute.category.link##]' <> ''")
            outputs[page]=replace_root(outputs[page],pg['selector'],render)
            if route=='auto':
                outputs[page]='<basis core="dbsource" source="basiscore" name="bcpagingroute" mid="'+str(b['mid'])+'" lid="'+str(p['seo']['lid'])+'"><member name="category" type="tree" request="cat" parentid="'+QUERY_CAT+'" postsql="select link,catid from [bcpagingroute.category] where catid='+QUERY_CAT+'" /></basis>\n'+outputs[page]
            rec['paging']={'source':source,'paging':paging,'perpage':size,'count':count,'route':route,'statuses':['pre','no','nex'],'roles':sorted(pg['templates'])}
        if cm:
            mid=bindings[cm['objectSource']]['mid'];outputs[page]=replace_root(outputs[page],cm['selector'],lambda n:comment_markup(n,cm,mid))
            outputs[page]='<basis core="dbsource" source="userbehavior" name="bccomment" usedforid="'+QUERY_ID+'"><member name="list" type="list" request="listcomment" /></basis>\n'+CAPTCHA+'\n'+outputs[page]
            if SCRIPT_URL in outputs[page]:raise ValueError('Existing comment runtime; explicit migration required')
            outputs[page]=outputs[page].replace('</body>','<script src="'+SCRIPT_URL+'" defer></script>\n</body>',1)
            rec['comments']={'mid':mid,'identity':'guest','reply':bool(cm.get('reply')),'extraFieldsReview':cm.get('extraFieldsReview'),'usernameMode':'mirror-author','idRenames':cm.get('idRenames',{}),'runtimeTested':False}
        report['pages'][page]=rec
    if any('comments' in x for x in report['pages'].values()):
        if ENDPOINTS&set(outputs) or any(n[:-5]+'.bc' in ENDPOINTS for n in outputs if n.endswith('.html')):raise ValueError('Comment endpoint filename conflict')
        outputs.update({'captcha.bc':CAPTCHA_ENDPOINT,'add-comment.bc':ADD});report['endpoints']=sorted(ENDPOINTS);report['assets']=[SCRIPT_PATH]
    return report

def verify(code,report):
    if not report:return
    endpoints=set(report['endpoints']); expected=set(ENDPOINTS) if any('comments' in x for x in report['pages'].values()) else set()
    if endpoints!=expected:raise ValueError('Comment endpoint inventory mismatch')
    if endpoints and (code.get('captcha.bc')!=CAPTCHA_ENDPOINT or code.get('add-comment.bc')!=ADD):raise ValueError('Missing or changed comment endpoint')
    for page,rec in report['pages'].items():
        n=page[:-5]+'.bc' if page.endswith('.html') else page;s=BeautifulSoup(code[n],'html.parser')
        if 'paging' in rec:
            p=rec['paging'];db,parent=p['source'].split('.',1);m=s.find('member',attrs={'name':p['paging'].split('.',1)[1]});
            if not m or m.get('request')!='paging' or m.get('parentname')!=parent or m.get('type')!='list' or m.get('perpage')!=str(p['perpage']) or m.get('pageno')!=PAGE_NO or m.get('count')!=str(p['count']):raise ValueError('Invalid paging request '+n)
            pm=m.parent.find('member',attrs={'name':parent},recursive=False)
            if not pm or pm.get('perpage')!=m['perpage'] or pm.get('pageno')!=PAGE_NO or m.parent.get('name')!=db:raise ValueError('Paging parent mismatch '+n)
            prints=s.find_all('basis',core='print',datamembername=p['paging'])
            filters=[f.get('filter','') for x in prints for f in x.find_all('face')]
            required={"sta='no' and page <> 0 and page="+PAGE_NO,"sta='no' and page <> 0 and page <> "+PAGE_NO}
            required.update("sta='"+r+"'" for r in p['roles'] if r in ('pre','nex'))
            if not required<=set(filters) or not any(a.get('aria-current')=='page' for x in prints for a in x.find_all('a')):raise ValueError('Missing paging controls '+n)
            routes={a.get('href') for x in prints for a in x.find_all('a')}
            wanted={'?pageno=@page'} if p['route']=='pretty' else {'?catid='+QUERY_CAT+'&pageno=@page'} if p['route']=='query' else {'?pageno=@page','?catid='+QUERY_CAT+'&pageno=@page'}
            if routes!=wanted:raise ValueError('Invalid paging route '+n)
        if 'comments' in rec:
            c=rec['comments'];forms=s.select('form[data-comment-form]');
            if len(forms)!=1 or forms[0].get('action')!='/add-comment.bc' or forms[0].get('method','').upper()!='POST':raise ValueError('Invalid comment form '+n)
            form=forms[0];
            for k,v in [('usedforid',QUERY_ID),('mmmm',str(c['mid'])),('userid','0')]:
                q=form.find_all('input',attrs={'name':k});
                if len(q)!=1 or q[0].get('value')!=v:raise ValueError('Invalid comment wire '+k)
            if form.find('basis',core='schema'):raise ValueError('Comment misclassified as schema')
            if any(len(form.find_all(attrs={'name':k}))!=1 for k in ('title','name','comment','captcha','captchaid')):raise ValueError('Missing or duplicated comment fields')
            cp=s.find('basis',core='dbsource',source='trust_login',attrs={'name':'bccommentcaptcha'})
            if not cp or cp.get('cache')!='refresh' or not cp.find('member',request='captcha'):raise ValueError('Missing comment captcha source')
            prod=s.find('basis',core='dbsource',source='userbehavior',attrs={'name':'bccomment'})
            if not prod or prod.get('usedforid')!=QUERY_ID or not prod.find('member',request='listcomment'):raise ValueError('Missing comment source '+n)
            view=s.find('basis',core='view',datamembername='bccomment.list')
            if not view or not view.find('face',level='1') or not view.find('else-layout') or (c['reply'] and not view.find('face',level='2')):raise ValueError('Missing comment faces '+n)
            if len(s.find_all('script',src=SCRIPT_URL))!=1 or not s.select_one('[data-comment-refresh]') or not s.select_one('[data-comment-result]'):raise ValueError('Missing comment runtime controls '+n)
