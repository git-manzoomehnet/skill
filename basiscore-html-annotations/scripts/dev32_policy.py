"""Owner rules for dev.32. Deterministic output from a reviewed project plan.
No live BasisCore requests. Legacy plans remain supported by the legacy entry point.
"""
import copy, html, json, re, hashlib
from pathlib import Path
from collections import Counter
from xml.etree import ElementTree as ET
from bs4 import BeautifulSoup
from smart_annotate import Offsets
from project_contract import LID, QUERY_ID, QUERY_CAT
from project_policy import verify_output_includes
from dev33_seo import SOURCE as OG_SOURCE, PRINT as OG_PRINT, og_edits, verify_open_graph

from dev34_jsonld import identity, source as jsonld_source, SCRIPT as JSONLD_SCRIPT, migrate as jsonld_migrate, verify_jsonld

CANONICAL='https:[##cms.request.full-url##]'
PAGEINDEX='[##cms.cms.pageindex##]'
GUID=r'[0-9a-fA-F]{8}(?:-[0-9a-fA-F]{4}){3}-[0-9a-fA-F]{12}'
SCHEMA_URL=re.compile(r'/schema/domainform/('+GUID+r')/('+GUID+r')/([a-zA-Z-]+)/([^/?#]+)')
SAFE_KEY=re.compile(r'[A-Za-z][\w.-]*\Z')

def attrs(values):
    return ' '.join(f'{k}="{html.escape(str(v),quote=True)}"' for k,v in values.items())

def parse(body):
    s=BeautifulSoup(body,'html.parser'); nodes=s.find_all(True); offsets=Offsets(body).nodes
    if [n.name for n in nodes]!=[n['tag'] for n in offsets]: raise ValueError('HTML parser mismatch; review markup')
    return s,{id(n):o for n,o in zip(nodes,offsets)}

def splice(body,edits):
    last=len(body)
    for a,b,v in sorted(edits,key=lambda x:(x[0],x[1]),reverse=True):
        if b>last or b<a: raise ValueError('Overlapping dev32 edits')
        body=body[:a]+v+body[b:]; last=a
    return body

def require_node(s,sel):
    nodes=s.select(sel)
    if len(nodes)!=1: raise ValueError('Selector must match exactly once: '+sel)
    return nodes[0]

def prepare(front,plan):
    """Validate complete page classification and form inventory before annotation."""
    cfg=plan['dev32']; forms=cfg.get('forms',{}); seen=set(); nums=set(); audit={}; shared={}
    for key,f in sorted(forms.items()):
        if not SAFE_KEY.fullmatch(key):raise ValueError('Invalid form key')
        if type(f.get('number'))!=int or not 1<=f['number']<=30 or f['number'] in nums:raise ValueError('Form N must be unique, 1..30')
        nums.add(f['number'])
        if not f.get('scope') in set(plan['pages'])|{r['fragment'] for p in plan['pages'].values() for r in p['regions'] if r['kind']=='call'}:raise ValueError('Invalid form owner '+key)
        if not f.get('selector') or not isinstance(f.get('layout',{}),dict) or str(f.get('layout',{}).get('cols')) not in ('1','2','6'):raise ValueError('Missing form selector/explicit column layout '+key)
        if f.get('schemaUrl') and (not SCHEMA_URL.fullmatch(f['schemaUrl']) or not str(f.get('schemaEvidence','')).strip()):raise ValueError('Unverified existing schema URL '+key)
        if not isinstance(f.get('captcha'),bool):raise ValueError('Explicit captcha policy required '+key)
        if not f.get('schemaKey') or not SAFE_KEY.fullmatch(f['schemaKey']):raise ValueError('Missing schema key '+key)
    if forms:
        runtime=cfg.get('formRuntime',{})
        for k in ('renderSrc','submitSrc','hostEvidence','styleReview','listenerReview'):
            if not str(runtime.get(k,'')).strip():raise ValueError('Missing shared form runtime evidence: '+k)
        if not runtime.get('runtimeSrc') and not str(runtime.get('serverRuntimeEvidence','')).strip():raise ValueError('Confirm BasisCore runtime path or server-provided runtime')
    for page,p in sorted(plan['pages'].items()):
        meta=p.get('seo',{}); kind=meta.get('kind'); lid=meta.get('lid')
        if kind not in ('single','list','show') or type(lid)!=int or lid not in LID.values():raise ValueError('Explicit page SEO kind/lid required: '+page)
        if kind=='show':
            if meta.get('objectId') or meta.get('objectKey'):raise ValueError('Show SEO must use query.id')
            if meta.get('request') not in ('product',) and not (re.fullmatch(r'[A-Za-z][\w-]*',str(meta.get('request',''))) and str(meta.get('requestEvidence','')).strip()):raise ValueError('Unconfirmed Show SEO request: '+page)
        if kind=='list' and meta.get('categoryId') and meta.get('categoryKey'):raise ValueError('Choose one SEO category source')
        for k in ('categoryId',):
            if k in meta and not re.fullmatch(r'[1-9]\d*',str(meta[k])):raise ValueError('Invalid SEO category ID')
        if meta.get('categoryKey') and not SAFE_KEY.fullmatch(meta['categoryKey']):raise ValueError('Invalid SEO category key')
        meta['jsonLd']=bool(identity(meta))
        raw=(front/page).read_text(encoding='utf-8'); soup=BeautifulSoup(raw,'html.parser'); originals=soup.find_all('form'); decisions=p.get('forms',[]); covered=set(); inventory=[]
        owners=[(require_node(soup,r['selector']),r['fragment']) for r in p['regions'] if r['kind']=='call']
        for node in soup.find_all(['header','footer']):
            if node.find_parent(['main','article','section']):continue
            digest=hashlib.sha256(str(node).encode()).hexdigest()
            owner=next((frag for root,frag in owners if root is node or any(a is root for a in node.parents)),None)
            shared.setdefault((node.name,digest),[]).append((page,owner))
        for d in decisions:
            node=require_node(soup,d['selector'])
            if node.name!='form' or id(node) in covered:raise ValueError('Duplicate/non-form decision '+page)
            covered.add(id(node)); mode=d.get('mode'); key=d.get('key')
            if mode=='schema':
                if key not in forms:raise ValueError('Unknown form key '+str(key))
                seen.add(key)
            elif mode=='comment':
                if not p.get('comments'):raise ValueError('Comment mode requires comments module')
            elif mode!='static' or not str(d.get('reason','')).strip():raise ValueError('Form requires explicit schema/static decision '+page)
            fields=[]
            for field in node.find_all(['input','select','textarea','_textarea']):
                fields.append({'name':field.get('name'),'id':field.get('id'),'type':field.get('type',field.name),'required':field.has_attr('required'),'placeholder':field.get('placeholder'),'options':[o.get_text(strip=True) for o in field.find_all('option')]})
            inventory.append({'selector':d['selector'],'mode':mode,'key':key,'fields':fields})
        if len(covered)!=len(originals):raise ValueError('All forms require decisions: '+page)
        audit[page]={'seo':meta,'forms':inventory}
    for (tag,digest),occ in shared.items():
        if len({p for p,_ in occ})>=2 and (None in {f for _,f in occ} or len({f for _,f in occ})!=1):
            if not str(cfg.get('includeExceptions',{}).get(digest,'')).strip():raise ValueError('Shared '+tag+' needs one real CALL/INC or reviewed exception: '+digest)
    if seen!=set(forms):raise ValueError('Unused form plans: '+str(set(forms)-seen))
    # Optional pageno expression is explicit evidence, not an invented request.
    for s in plan['sources'].values():
        if s.get('pageNo') and s.get('limit')!='pagination':raise ValueError('pageNo requires pagination limit')
    plan['dev32Audit']=audit
    return plan

def extra_requirements(plan,req):
    for page,p in plan['pages'].items():
        key=p['seo'].get('categoryKey')
        if key: req['required'].setdefault(key,{'label':'SEO category: '+page,'kind':'id','value':None})
    for key,f in plan['dev32'].get('forms',{}).items():
        req['required'].setdefault(f['schemaKey'],{'label':'Complete confirmed schema URL for '+key,'kind':'schema_url','value':f.get('schemaUrl')})
    if plan.get('dev35Audit'):
        req['dev35']={'projectIds':'Reuse existing List/Show source IDs and MID; no separate pagination/comment IDs','modules':sorted(plan['dev35Audit']),'commentIdentity':'guest only; live server verification required'}
    req['dev32']={'formRuntime':plan['dev32'].get('formRuntime'),'pending':['Twitter Cards separate contract not yet owner-approved','Paging controls supported by dev35; live verification required','Real BasisCore runtime not tested']}

def seo(body,meta,answers):
    s,o=parse(body); head=s.head
    if head is None:raise ValueError('SEO requires head')
    kind=meta['kind']; lid=meta['lid']; prefix=''; title='[##cms.seo.title##]'; desc='[##cms.seo.description##]'
    if kind!='single':
        request='cat' if kind=='list' else meta['request']; ident=QUERY_ID if kind=='show' else str(meta.get('categoryId') or answers.get(meta.get('categoryKey')) or QUERY_CAT)
        if kind=='list' and meta.get('categoryKey') and not re.fullmatch(r'[1-9]\d*',ident):raise ValueError('Missing/invalid SEO category ID')
        if s.find('basis',attrs={'name':'bcseo'}):raise ValueError('Reserved SEO source name bcseo already exists')
        member={'name':'page','type':'list','request':request,'id':ident}
        if meta.get('preview') is True:member['preview']='true'
        prefix='<basis '+attrs({'core':'dbsource','source':'basiscore','name':'bcseo','lid':lid,'request':'seo'})+'>\n  <member '+attrs(member)+' />\n</basis>\n'
        title='[##cms.seo.title|bcseo.page.title##]';desc='[##cms.seo.description|bcseo.page.description##]'
    tags=[(head.find_all('title',recursive=False),'<title>'+title+'</title>'),(head.find_all('meta',attrs={'name':re.compile('^description$',re.I)},recursive=False),'<meta content="'+desc+'" name="description" />'),(head.find_all('link',rel='canonical',recursive=False),'<link rel="canonical" href="'+CANONICAL+'" />')]
    ident=identity(meta)
    json_edits=[]
    if ident:
        json_edits,existing=jsonld_migrate(s,o,meta,ident)
        prefix+=jsonld_source(lid,ident)+"\n"
        tags.append((existing,JSONLD_SCRIPT))
    prefix+=OG_SOURCE+"\n"
    edits=og_edits(s,o)+json_edits; missing=[OG_PRINT]
    for nodes,tag in tags:
        if nodes:
            for i,n in enumerate(nodes):edits.append((o[id(n)]['start'],o[id(n)]['end'],tag if i==0 else ''))
        else:missing.append(tag)
    if missing:edits.append((o[id(head)]['open'],o[id(head)]['open'],'\n'+'\n'.join(missing)+'\n'))
    return prefix+splice(body,edits)

def call_attrs(body,lid):
    s,o=parse(body); edits=[]
    for tag in s.find_all('basis',core='call'):
        d=dict(tag.attrs); name=d.get('file','')
        if re.fullmatch(r'(?:header|footer)(?:[-_.][\w.-]+)?\.inc',name,re.I):d['pageindex']=PAGEINDEX
        if lid!=1:d['lid']=str(lid)
        elif 'lid' in d and d['lid']!='1':raise ValueError('Conflicting CALL LID')
        pos=o[id(tag)]; raw=body[pos['start']:pos['open']]
        if raw.rstrip().endswith('/>'):repl='<basis '+attrs(d)+' />'
        else:repl='<basis '+attrs(d)+'>'
        edits.append((pos['start'],pos['open'],repl))
    return splice(body,edits)

def extract_assets(outputs,pages,kind):
    """Only identical, contiguous external load tags shared by all pages; no reorder."""
    fragment=kind+'.inc'; candidates={}; parsed={}
    for page in pages:
        body=outputs[page]; soup,o=parse(body); parsed[page]=(soup,o)
        tags=[n for n in soup.find_all('link' if kind=='style' else 'script') if (kind=='style' and 'stylesheet' in n.get('rel',[]) and n.get('href') and n.parent is soup.head) or (kind=='script' and n.get('src') and not n.get_text(strip=True) and n.parent in (soup.head,soup.body))]
        candidates[page]=[(body[o[id(n)]['start']:o[id(n)]['end']],o[id(n)]) for n in tags]
    if len(pages)<2:return {'status':'single-page'}
    first=candidates[pages[0]]; common=set.intersection(*(set(x for x,_ in candidates[p]) for p in pages))
    if not common:return {'status':'no-identical-common-tags'}
    seq=[x for x,_ in first if x in common]
    if len(seq)!=len(set(seq)):raise ValueError('Duplicate common asset: '+kind)
    ranges={}
    for p in pages:
        sel=[(x,o) for x,o in candidates[p] if x in common]
        if [x for x,_ in sel]!=seq:return {'status':'blocked','reason':'different load order','common':len(common)}
        positions=[o for _,o in sel]; body=outputs[p]
        if any(body[a['end']:b['start']].strip() for a,b in zip(positions,positions[1:])):return {'status':'blocked','reason':'common loads are interleaved; cannot move safely','common':len(common)}
        ranges[p]=(positions[0]['start'],positions[-1]['end'])
    if fragment in outputs:raise ValueError('Existing asset include conflicts: '+fragment)
    outputs[fragment]='\n'.join(seq)+'\n'
    for p,(a,b) in ranges.items():outputs[p]=splice(outputs[p],[(a,b,'<basis core="call" file="'+fragment+'" />')])
    return {'status':'extracted','count':len(seq),'pages':pages,'file':fragment}

def xml_fragment(node):
    # BeautifulSoup renders HTML void elements with />. Normalize boolean attributes.
    for t in [node]+node.find_all(True):
        for k,v in list(t.attrs.items()):
            if v is None:t[k]=''
    return str(node)

def render_form(node,f,url):
    m=SCHEMA_URL.fullmatch(url or '')
    if not m:raise ValueError('Missing/invalid confirmed schema URL')
    domain,_,lang,_=m.groups(); n=f['number']; fid=f.get('id') or node.get('id')
    if not fid or not SAFE_KEY.fullmatch(fid):raise ValueError('Form requires unique valid id')
    if node.get('id') and node['id']!=fid:raise ValueError('Preserve original form id')
    button=node.select('button[type="submit"]')
    if len(button)!=1:raise ValueError('Exactly one original submit button required')
    btn=copy.copy(button[0]);btn['data-btn-add'+str(n)]='';btn['data-btn-submit']=''
    d=dict(node.attrs); d['class']=' '.join(dict.fromkeys([*node.get('class',[]),f'homeForm{n}','order-form']));d.update(id=fid,method='post',novalidate='novalidate',**{'data-ct-schema':url,'data-ct-id':fid,'data-ct-captcha':'required' if f['captcha'] else 'none'})
    layout=f.get('layout',{}); allowed={'cols','half-count','half-words','short','groups','picks','success'}
    if set(layout)-allowed:raise ValueError('Unknown form layout attribute')
    for k,v in layout.items():d['data-ct-'+k]=str(v).lower() if isinstance(v,bool) else str(v)
    code=f'<form {attrs(d)}>\n'
    code+=f'  <basis core="schema" run="atclient" name="db.schema{n}" schemaUrl="{html.escape(url,quote=True)}" displayMode="new" button="[data-btn-add{n}]" resultSourceId="demo.data{n}" onRendered="renderFn{n}"></basis>\n'
    code+=f'  <basis core="callback" run="AtClient" triggers="demo.data{n}" method="onSource{n}"></basis>\n'
    body='object_edit={##edit.object%d.value##}&captcha={##edit.object%d.captcha##}&captchaid={##edit.object%d.captchaid##}'%(n,n,n)
    code+='  <basis '+attrs({'core':'api','url':f'/schema/domainform/{domain}/{lang}/editobject','method':'post','run':'atclient','body':body,'content-type':'application/x-www-form-urlencoded','triggers':f'edit.object{n}','if':'{##edit.object%d##}'%n,'OnProcessed':f'OnProcessedEditObject{n}','onRendered':f'renderEditobject{n}'})+'></basis>\n'
    code+='  <div data-bc-question="" class="qclass8">\n'
    if f['captcha']:
        captcha=node.select('.captcha');
        if len(captcha)!=1:raise ValueError('Need original captcha prototype; review adapter')
        cap=copy.copy(captcha[0]);img=cap.select_one('img'); token=cap.select_one('input[name="captchaid"]'); inp=cap.select_one('input[name="captcha"]');refresh=cap.select_one('button')
        if any(x is None for x in (img,token,inp,refresh)):raise ValueError('Incomplete original captcha prototype')
        img['src']='/@captcha@';token['value']='@captcha@';inp['required']='required';refresh.attrs.pop('data-captcha-refresh',None);refresh['class']=list(dict.fromkeys([*refresh.get('class',[]),'refressh']))
        refresh['run']='atclient';refresh['bc-triggers']='click';refresh['bc-name']=f'cms.reload{n}'
        parent=captcha[0].parent; wrapper=copy.copy(parent); wrapcap=wrapper.select_one('.captcha');wrapcap.replace_with(BeautifulSoup('<div class="captchaContainerclass" data-bc-answer-container="" data-bc-schema-info-multi="0" data-bc-schema-info-word="58" data-bc-schema-info-part="1" data-bc-schema-info-part-0-type="text"></div>','html.parser').div)
        marker=xml_fragment(wrapper); start=marker.index('</div>',marker.index('class="captchaContainerclass"'))
        bc=f'<basis core="dbsource" source="trust_login" name="captcha{n}" triggers="cms.reload{n}" run="atclient"><member name="code{n}" type="scalar" request="captcha"></member></basis><basis core="print" datamembername="captcha{n}.code{n}" run="atclient"><face><script type="text/template">{xml_fragment(cap)}</script></face></basis>'
        code+='    '+marker[:start]+bc+marker[start:]+'\n'
    code+='    '+xml_fragment(btn)+'\n  </div>\n</form>'
    ET.fromstring(code)  # includes the actual markup inside script templates
    return code

def render_forms(outputs,plan,answers):
    report=[]
    for key,f in sorted(plan['dev32'].get('forms',{}).items(),key=lambda x:x[1]['number']):
        scope=f['scope']; body=outputs[scope]; soup,o=parse(body);node=require_node(soup,f['selector'])
        if node.name!='form':raise ValueError('Form selector not form')
        pos=o[id(node)];url=answers.get(f['schemaKey']) or f.get('schemaUrl'); result=render_form(node,f,url)
        outputs[scope]=splice(body,[(pos['start'],pos['end'],result)])
        report.append({'key':key,'scope':scope,'number':f['number'],'xmlValid':True,'runtimeTested':False})
    return report

def apply(outputs,plan,answers):
    pages=sorted(plan['pages']); cfg=plan['dev32']; audit={}
    for p in pages: outputs[p]=seo(outputs[p],plan['pages'][p]['seo'],answers)
    assets={k:extract_assets(outputs,pages,k) for k in ('style','script')}
    for k,v in assets.items():
        if v['status']=='blocked' and not str(cfg.get('assetExceptions',{}).get(k,'')).strip():raise ValueError('Asset extraction blocked; review without reordering: '+k+' '+v['reason'])
    forms=render_forms(outputs,plan,answers)
    usage=verify_output_includes(outputs)
    for name in sorted(outputs):
        lids={plan['pages'][p]['seo']['lid'] for p in ([name] if name in pages else usage.get(name,[]))}
        if len(lids)>1 and BeautifulSoup(outputs[name],'html.parser').find('basis',core='call'):raise ValueError('Mixed-language nested CALL requires separate INC variants')
        if len(lids)==1:outputs[name]=call_attrs(outputs[name],next(iter(lids)))
    # verify every page has one canonical/title/description, exactly one instance per form N in expanded DOM.
    def expand(name,stack=()):
        if name in stack:raise ValueError('CALL cycle')
        s=BeautifulSoup(outputs[name],'html.parser'); counts=Counter(); scripts=[]
        for t in s.find_all(['basis','script']):
            if t.name=='script' and t.get('src'):scripts.append(t['src'])
            elif t.get('core')=='schema' and t.get('name'):counts[t['name']]+=1
            elif t.get('core')=='call':
                nested,loads=expand(t['file'],stack+(name,));counts.update(nested);scripts.extend(loads)
        return counts,scripts
    for p in pages:
        soup=BeautifulSoup(outputs[p],'html.parser'); head=soup.head
        if len(head.find_all('title'))!=1 or len(head.find_all('meta',attrs={'name':'description'}))!=1 or len(head.find_all('link',rel='canonical'))!=1 or head.find('link',rel='canonical')['href']!=CANONICAL:raise ValueError('SEO validation failed '+p)
        counts,scripts=expand(p);expected={f'db.schema{cfg["forms"][d["key"]]["number"]}' for d in plan['pages'][p].get('forms',[]) if d['mode']=='schema'}
        if set(counts)!=expected or any(v!=1 for v in counts.values()):raise ValueError('Expanded form ownership/number mismatch '+p+' '+str(counts))
        if expected:
            runtime=cfg['formRuntime']; shared=set(runtime[k] for k in ('renderSrc','submitSrc'))
            if any(scripts.count(src)!=1 for src in shared):raise ValueError('Shared form script missing or duplicated: '+p)
            rt=runtime.get('runtimeSrc')
            if rt and (scripts.count(rt)!=1 or any(scripts.index(src)>scripts.index(rt) for src in shared)):raise ValueError('Shared form script/runtime load order invalid: '+p)
        meta=plan['pages'][p]['seo']; audit[p]={'kind':meta['kind'],'lid':meta['lid'],'schemaForms':sorted(counts),'jsonLdIdentity':identity(meta)}
        if meta['kind']=='single':audit[p]['role']=meta['role']
    verify_open_graph(outputs,pages)
    verify_jsonld(outputs,{p:plan['pages'][p]['seo'] for p in pages})
    for p in pages:audit[p]['openGraph']='hosting/taglist'
    return {'pages':audit,'assets':assets,'forms':forms,'includeUsage':verify_output_includes(outputs),'pending':['Twitter Cards: separate contract not yet taught','Native Paging UI: dev35 plan required','Real BasisCore server/browser integration: not tested']}
