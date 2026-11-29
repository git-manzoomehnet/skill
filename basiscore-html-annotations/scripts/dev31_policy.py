"""Reviewed CALL ownership and responsive data-source identity policy."""
from bs4 import BeautifulSoup, Tag, NavigableString, Comment
from dev29_policy import one
import re


def normalize_dependencies(front,plan):
    audit=[]
    for page,p in plan['pages'].items():
        soup=BeautifulSoup((front/page).read_text(encoding='utf8'),'html.parser')
        rs=p['regions']
        for owner in rs:
            if owner['kind']!='call':continue
            root=one(soup,owner['selector'])
            pending=owner.get('detachedParts',[])[:]
            # Only extend through contiguous siblings, never through main content.
            while pending:
                end=one(soup,owner.get('endSelector',owner['selector']))
                nxt=end.find_next_sibling()
                part=next((d for d in pending if d['placement']=='after' and one(soup,d['selector']) is nxt),None)
                if part is None or nxt is None or nxt.parent is not root.parent:break
                between=[]
                for n in end.next_siblings:
                    if n is nxt:break
                    between.append(n)
                if any(not isinstance(n,Comment) and str(n).strip() for n in between):break
                owner['endSelector']=part['selector']
                owner.setdefault('mergedDependencies',[]).append(part)
                for r in rs:
                    if r.get('detachedOwner')==owner['id']:
                        n=one(soup,r['selector'])
                        if n is nxt or any(a is nxt for a in n.parents):
                            r.pop('detachedOwner');r['parent']=owner['id']
                pending.remove(part)
                audit.append({'page':page,'owner':owner['id'],'part':part['id'],'mode':'contiguous-call'})
            if pending:
                owner['detachedParts']=pending
                for part in pending:
                    if part['placement']!='after':raise ValueError('Detached dependency must append to owner')
                    audit.append({'page':page,'owner':owner['id'],'part':part['id'],'mode':'detached-append'})
            else:owner.pop('detachedParts',None)
    plan['dev31Audit']={'callDependencies':audit}
    return plan


def apply_responsive_pairs(plan):
    specs=plan['sources']; audit=[]
    for page,p in plan['pages'].items():
        for pair in p.get('responsivePairs',[]):
            desktop,mobile=pair['desktop'],pair['mobile']
            if desktop==mobile:continue
            d,m=specs[desktop],specs[mobile]
            if d['scope']!=m['scope']:raise ValueError('Responsive pair must share producer scope')
            if m.get('mobileOf',desktop)!=desktop:raise ValueError('Conflicting responsive pair')
            if pair.get('member'):
                if d.get('member',pair['member'])!=pair['member']:raise ValueError('Conflicting desktop member name')
                d['member']=pair['member']
            m['mobileOf']=desktop
            audit.append({'page':page,'desktop':desktop,'mobile':mobile})
    plan.setdefault('dev31Audit',{})['responsivePairs']=audit
    return plan
