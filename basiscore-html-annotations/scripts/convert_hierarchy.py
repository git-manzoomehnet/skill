"""Explicit server hierarchy templates; no inferred keys, filters or producers."""
import html,re
from bs4 import BeautifulSoup, Tag, NavigableString

def convert_hierarchy(segment,rid,r,manifest):
    soup=BeautifulSoup(segment,'html.parser'); root=soup.find(attrs={'data-bc-region':rid})
    cmd=r['command']; source=manifest['sources'][r['source']]; fields=source['fields']
    def fail(msg): raise ValueError(f'{rid}: {msg}')
    def attr(k,v): return ' '+k+'="'+html.escape(str(v),quote=True)+'"'
    def clean(node):
        for e in [node]+list(node.find_all(True)):
            for k in list(e.attrs):
                if k.startswith('data-bc-'): del e[k]
        return str(node)
    roles={'face','face-level-1','face-level-2','face-end','else-layout','mock'}
    templates=root.find_all(attrs={'data-bc-role':True})
    if not templates or any(t['data-bc-role'] not in roles for t in templates): fail('explicit template roles required')
    top=[t for t in templates if t.parent is root]
    if len(top)!=len(templates):
        if not (cmd=='view' and r.get('allowNestedLayout')):fail('explicit direct template roles required')
        for t in templates:
            if t.parent is root:continue
            if t['data-bc-role'] not in ('face-level-2','mock') or not t.find_parent(attrs={'data-bc-child-slot':True}):fail('nested response must be in child slot')
    items=[x for x in root.children if isinstance(x,Tag) or str(x).strip()]
    pos=[i for i,x in enumerate(items) if isinstance(x,Tag) and x in top]
    if pos!=list(range(min(pos),max(pos)+1)): fail('interleaved layout')
    attrs=''; faces=[]; fallback=[]; defaults=set(); seen=set()
    if cmd=='tree':
        for k in ('idcol','parentidcol'):
            if r.get(k) not in fields: fail('undeclared '+k)
        if r.get('nullvalue') is None: fail('missing nullvalue')
        attrs=''.join(attr(k,r[k]) for k in ('idcol','parentidcol','nullvalue'))
    else:
        if r.get('groupcol')!='prpid' or 'prpid' not in fields: fail('only documented default prpid grouping supported')
    for t in templates:
        role=t['data-bc-role']
        if role=='mock': continue
        if role not in ({'face','face-end','else-layout'} if cmd=='tree' else {'face-level-1','face-level-2','else-layout'}): fail('role incompatible with command')
        node=BeautifulSoup(str(t),'html.parser').find(True)
        slots=node.find_all(attrs={'data-bc-child-slot':True})
        required=role in ('face-level-1','face')
        if len(slots)!=int(required): fail('incorrect child slot count for '+role)
        if role=='else-layout':
            if node.find(attrs={'data-bc-field':True}) or any(k.startswith('data-bc-attr-') or k=='data-bc-field' for e in [node]+list(node.find_all(True)) for k in e.attrs): fail('dynamic fallback not supported')
            fallback.append('<else-layout>'+clean(node)+'</else-layout>');continue
        level={'face-level-1':'1','face-level-2':'2','face-end':'end','face':''}[role]
        filt=node.get('data-bc-filter'); row=node.get('data-bc-rowtype')
        if row is not None and row not in ('odd','even'): fail('invalid rowtype')
        if filt is not None and not filt.strip(): fail('empty filter')
        key=(level,filt,row)
        if key in seen or level in defaults: fail('duplicate or shadowed face')
        if cmd=='tree' and level=='end' and any(k[0]=='' for k in seen): fail('leaf must precede branch')
        seen.add(key)
        if filt is None and row is None: defaults.add(level)
        for e in [node]+list(node.find_all(True)):
            if role in ('face-level-1','face') and e.find_parent(attrs={'data-bc-child-slot':True}):continue
            from text_binding import apply
            apply(e,lambda f:'@'+f)
            if e.has_attr('data-bc-field'):
                if e.find(True) or e.has_attr('data-bc-child-slot'): fail('mixed field markup')
                e.clear();e.append('@'+e['data-bc-field'])
            for k in list(e.attrs):
                if k.startswith('data-bc-attr-'): e[k[13:]]='@'+e[k]
                if k.startswith('data-bc-template-'): e[k[17:]]=e[k]
        for slot in slots:
            if slot.name in {'img','input','br','hr','source','meta','link'}: fail('void child slot')
            slot.clear();slot.append('@child')
        a=(attr('level',level) if level else '')+(attr('filter',filt) if filt is not None else '')+(attr('rowtype',row) if row else '')
        faces.append('<face'+a+'>'+clean(node)+'</face>')
    if len(fallback)>1: fail('multiple else layouts')
    levels={k[0] for k in seen}
    if levels!=({'1','2'} if cmd=='view' else {'','end'}): fail('required face levels missing')
    original=str(root); outer=str(soup);top[0].replace_with(NavigableString('@child'))
    for t in top[1:]: t.decompose()
    code='<basis core="'+cmd+'"'+attr('datamembername',source['output'])+attrs+'><layout>'+clean(root)+'</layout>'+''.join(faces+fallback)+'</basis>'
    return outer.replace(original,code,1)
