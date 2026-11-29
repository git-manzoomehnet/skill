"""Disjoint, static header pieces: one owning CALL, no nested CALLs.
Preview keeps original DOM/bytes; conversion moves explicitly marked pieces.
"""
from bs4 import BeautifulSoup


def collect(content, manifest):
    from smart_annotate import Offsets
    from validate_annotations import TOKEN
    soup=BeautifulSoup(content,'html.parser')
    nodes=soup.find_all(True); parts=soup.select('[data-bc-header-part]')
    expected={}
    for rid,r in manifest.get('regions',{}).items():
        for part in r.get('headerParts',[]):
            key=part.get('id')
            if (r.get('command')!='call' or r.get('fragment')!='header.inc' or r.get('parent') or not key or key in expected or part.get('placement') not in ('before','after')):
                raise ValueError('Invalid header part owner or declaration')
            expected[key]=(rid,part['placement'])
    if not parts and not expected:return {}
    raw=Offsets(content).nodes
    if [n.name for n in nodes]!=[n['tag'] for n in raw]:raise ValueError('Header parts HTML parser mismatch')
    positions={id(n):r for n,r in zip(nodes,raw)}; result={}; seen=set()
    for part in parts:
        key=part['data-bc-header-part']
        if key not in expected or key in seen:raise ValueError('Undeclared or duplicate header part '+key)
        seen.add(key);rid,placement=expected[key]; owner=soup.find(attrs={'data-bc-region':rid})
        if owner is None or owner.parent is not part.parent or part.parent is not soup.body:raise ValueError('Detached header part must be a direct body sibling')
        r=positions[id(part)]
        if r['end'] is None or part.has_attr('data-bc-region') or part.has_attr('data-bc-call-part') or part.select_one('[data-bc-region],[data-bc-header-part]') or TOKEN.search(content[r['start']:r['end']]):raise ValueError('Detached header part cannot contain regions/CALLs')
        # The only detached pieces supported by this rule are explicit shared header UI.
        result.setdefault(rid,[]).append((key,placement,r['start'],r['end']))
    if seen!=set(expected):raise ValueError('Missing header part')
    for rid,items in result.items():
        ordered=[p['id'] for p in manifest['regions'][rid]['headerParts']]
        items.sort(key=lambda p:ordered.index(p[0]))
    return result
