"""Conservative semantic proposals; never modifies HTML or emits runtime code."""
import argparse, json, re
from pathlib import Path
from bs4 import BeautifulSoup
from plan_data_source import plan

TYPES={'product':r'products?|محصول(?:ات)?','article':r'articles?|news|blogs?|بلاگ|وبلاگ|مقال(?:ه|ات)|اخبار','service':r'services?|خدمات','project':r'projects?|پروژه','event':r'events?|رویداد','company':r'company|شرکت'}
def match(s,p): return bool(re.search(r'(?<!\w)(?:'+p+r')(?!\w)',s,re.I))
def types(s): return [k for k,v in TYPES.items() if match(s,v)]
def normalize(s): return re.sub(r'[-_\u200c]+',' ',s.lower())
def detect(html,filename='',*,page_content=None,page_kind=None,lid=None,usedforid=None,parentid=None):
    soup=BeautifulSoup(html,'html.parser')
    stem=normalize(Path(filename).stem)
    inferred=types(stem)
    content=page_content or (inferred[0] if len(inferred)==1 else None)
    kind=page_kind or ('show' if match(stem,'show|detail') else 'list' if match(stem,'list|category') else 'home' if stem in ('default','index','home') else None)
    regions=[]
    for i,node in enumerate(soup.find_all(['section','article','aside','nav','div'])):
        attrs=normalize(' '.join([node.get('id',''),*node.get('class',[]),node.get('aria-label','')]))
        heading=node.find(['h1','h2','h3','h4'],recursive=False)
        label=attrs+' '+normalize(heading.get_text(' ',strip=True) if heading else '')
        candidates=types(label); purpose=None; media=None; dest=content
        if match(label,'related|مرتبط|مشابه'):
            purpose='related'; dest=candidates[0] if len(candidates)==1 else None
        elif match(label,'breadcrumb|مسیر دسته بندی'):
            purpose='category_breadcrumb' if kind=='list' else 'breadcrumb' if kind=='show' else None
        elif match(label,'catalog|catalogue|کاتالوگ|datasheet|pdf|video|videos|ویدیو|فیلم|gallery|گالری'):
            purpose='media'; roles=[]
            if match(label,'catalog|catalogue|کاتالوگ'): roles.append('catalog')
            if match(label,'datasheet'): roles.append('datasheet')
            if match(label,'pdf') and not roles: roles.append('pdf')
            if match(label,'video|videos|ویدیو|فیلم'): roles.append('video')
            if match(label,'image|images|photo|photos|تصاویر|عکس') or (match(label,'gallery|گالری') and node.find('img') and not roles): roles.append('image')
            media=roles[0] if len(roles)==1 else None
        elif match(label,'categories|category|دسته بندی'): purpose='category'
        elif match(label,'list|grid|لیست') and len(candidates)==1: purpose='list'; dest=candidates[0]
        elif kind=='list' and content and not candidates and node.name=='section' and match(label,'list|grid|لیست') and len(node.find_all('article'))>=2:
            # Generic list wrapper with repeated cards on a typed list page; review only.
            purpose='list'; dest=content
        elif match(label,'details|description|specifications|مشخصات|توضیحات') and kind=='show': purpose='show'
        if not purpose: continue
        missing=[]
        if not dest: missing.append('content type')
        if purpose=='media' and not media: missing.append('media kind')
        if purpose=='related' and not content: missing.append('origin page content')
        if purpose=='related' and kind!='show': missing.append('related section page scope')
        source=plan(dest,purpose,lid=lid,origin_content=content,usedforid=usedforid,parentid=parentid,media_kind=media) if not missing else None
        regions.append({'index':i,'tag':node.name,'id':node.get('id'),'evidence':label.strip(),'content':dest,'purpose':purpose,'mediaKind':media,'status':'review_required','missing':missing,'sourcePlan':source})
    return {'page':{'content':content,'kind':kind,'evidence':filename,'status':'review_required'},'regions':regions,'contactAndTextCandidates':__import__('semantic_coverage').candidates(html),'generationAllowed':False}

if __name__=='__main__':
    p=argparse.ArgumentParser(); p.add_argument('html',type=Path); p.add_argument('--page-content'); p.add_argument('--page-kind'); p.add_argument('--lid'); p.add_argument('--usedforid'); p.add_argument('--parentid'); a=p.parse_args()
    print(json.dumps(detect(a.html.read_text(encoding='utf-8'),a.html.name,page_content=a.page_content,page_kind=a.page_kind,lid=a.lid,usedforid=a.usedforid,parentid=a.parentid),ensure_ascii=False,indent=2))
