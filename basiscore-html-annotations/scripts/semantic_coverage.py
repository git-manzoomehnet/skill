"""High-confidence semantic candidates, including inside CALLs. Review is mandatory.
Candidates are not proof of complete semantic coverage or of a particular MID.
"""
import re
from bs4 import BeautifulSoup, NavigableString, Comment
SOCIAL={'instagram':'اینستاگرام','linkedin':'لینکدین','telegram':'تلگرام','whatsapp':'واتس اپ','youtube':'یوتیوب','aparat':'آپارات','facebook':'فیس بوک','twitter':'توییتر','اینستاگرام':'اینستاگرام','لینکدین':'لینکدین','تلگرام':'تلگرام','واتساپ':'واتس اپ','واتس اپ':'واتس اپ'}
def selector(n):
    parts=[]
    while n and n.name and n.name!='[document]':
        parts.append(f'{n.name}:nth-child({len(n.find_previous_siblings())+1})');n=n.parent
    return ' > '.join(reversed(parts))
def text_nodes(n):return [x for x in n.children if isinstance(x,NavigableString) and not isinstance(x,Comment) and str(x).strip()]
def candidates(markup):
    soup=BeautifulSoup(markup,'html.parser');out=[]
    def add(n,kind,**kw):out.append({'selector':selector(n),'kind':kind,'evidence':n.get_text(' ',strip=True)[:160],**kw})
    for n in soup.select('a,address,[itemprop="address"],h1,h2,h3,h4,h5,h6,time,span'):
        if n.find_parent(['script','style','template']):continue
        if n.name=='a':
            href=n.get('href','').lower()
            if href.startswith('tel:'):add(n,'phone');continue
            if href.startswith('mailto:'):add(n,'email');continue
            evidence=' '.join([href,n.get('aria-label',''),n.get('title',''),*[' '.join([i.get('src',''),i.get('alt','')]) for i in n.select('img')]]) .lower()
            social=next((v for k,v in SOCIAL.items() if k in evidence),None)
            if social:add(n,'social',social=social);continue
        if n.name=='address' or n.get('itemprop')=='address':add(n,'address');continue
        if n.name in ('h1','h2','h3','h4','h5','h6') and n.find(True) and text_nodes(n):add(n,'mixed-heading')
        txt=n.get_text(strip=True).translate(str.maketrans('۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩','01234567890123456789'))
        if not n.find(True) and (n.name=='time' or re.fullmatch(r'(?:13|14|19|20)\d{2}(?:[/.-]\d{1,2}[/.-]\d{1,2})?',txt)):
            add(n,'date-candidate')
    # Review dynamic media roles and behavior, not just human-readable text.
    for n in soup.select('video source,video[src],iframe[src],img,[data-featured],[data-delay]'):
        if n.find_parent(['script','style','template']):continue
        if n.name in ('source','video','iframe'):add(n,'media-candidate',path=n.get('src',''))
        elif n.name=='img':
            classes=' '.join(n.get('class',[]))
            if re.search(r'(?:hover|focus-visible)[^ ]*:opacity-(?:0|100)',classes) and n.parent and len(n.parent.find_all('img',recursive=False))>1:
                add(n,'alternate-image-candidate',path=n.get('src',''))
        elif n.has_attr('data-featured'):add(n,'featured-candidate')
        if n.has_attr('data-delay') and (n.name in ('li','article') or n.has_attr('data-featured')):add(n,'row-delay-candidate',value=n.get('data-delay'))
    return out

def audit(original,annotated):
    soup=BeautifulSoup(annotated,'html.parser'); findings=[]
    for c in candidates(original):
        nodes=soup.select(c['selector']);n=nodes[0] if len(nodes)==1 else None
        if n is None: status='review'
        else:
            attrs=n.attrs; bound=any(k=='data-bc-field' or k.startswith(('data-bc-text-','data-bc-attr-','data-bc-template-')) for k in attrs)
            if c['kind']=='featured-candidate':bound=n.get('data-bc-role')=='face' and n.get('data-bc-filter') is not None
            if c['kind']=='row-delay-candidate':bound='data-bc-template-data-delay' in attrs or 'data-bc-attr-data-delay' in attrs
            if c['kind'] in ('media-candidate','alternate-image-candidate'):bound='data-bc-template-src' in attrs or 'data-bc-attr-src' in attrs
            mock=any(x.get('data-bc-role')=='mock' for x in [n,*n.parents] if getattr(x,'attrs',None))
            status='bound' if bound else 'prototype-mock-review' if mock else 'review'
        findings.append({**c,'status':status})
    return findings
