"""Owner-supplied hosting/taglist Open Graph contract (dev.33)."""
from bs4 import BeautifulSoup

SOURCE = '''<basis core="dbsource" source="hosting" name="tag" urlid="[##cms.seo.urlid##]">
  <member type="list" name="list" request="taglist" preview=""></member>
</basis>'''
PRINT = '''<basis core="print" datamembername="tag.list">
  <face>
    <meta property="@key" content="@value" />
  </face>
</basis>'''

def same_tree(node, template):
    """Only migrate the exact owner contract; unknown variants require review."""
    def shape(n):
        return (n.name, dict(n.attrs), tuple(shape(c) for c in n.find_all(True, recursive=False)),
                tuple(str(c).strip() for c in n.children if isinstance(c,str) and str(c).strip()))
    return shape(node)==shape(BeautifulSoup(template,'html.parser').basis)

def is_og(node):
    return any(str(node.get(k,'')).lower().startswith('og:') for k in ('property','name'))

def og_edits(soup, offsets):
    """Return removals for existing equivalent wires and literal OG head tags."""
    edits=[]
    for node in soup.find_all('basis'):
        template=None
        if str(node.get('name','')).lower()=='tag': template=SOURCE
        elif str(node.get('datamembername','')).lower()=='tag.list': template=PRINT
        if template is not None:
            if not same_tree(node,template):
                raise ValueError('Reserved Open Graph tag/tag.list conflicts; review existing source or consumer')
            o=offsets[id(node)]; edits.append((o['start'],o['end'],''))
    for node in soup.head.find_all('meta'):
        if is_og(node):
            if node.parent is not soup.head:
                raise ValueError('Nested static Open Graph metadata requires explicit migration')
            o=offsets[id(node)]; edits.append((o['start'],o['end'],''))
    return edits

def verify_open_graph(outputs, pages):
    """One page-local producer and one head renderer; none in reachable INCs."""
    def check_include(name,stack):
        if name in stack: raise ValueError('CALL cycle during Open Graph verification')
        s=BeautifulSoup(outputs[name],'html.parser')
        if any(str(n.get('name','')).lower()=='tag' or str(n.get('datamembername','')).lower()=='tag.list' for n in s.find_all('basis')) or any(is_og(n) for n in s.find_all('meta')):
            raise ValueError('Open Graph metadata in shared INC must be migrated to page-local contract: '+name)
        for n in s.find_all('basis',core='call'):check_include(n['file'],stack+(name,))
    for page in pages:
        s=BeautifulSoup(outputs[page],'html.parser')
        producers=[n for n in s.find_all('basis') if str(n.get('name','')).lower()=='tag']
        consumers=[n for n in s.find_all('basis') if str(n.get('datamembername','')).lower()=='tag.list']
        if len(producers)!=1 or not same_tree(producers[0],SOURCE) or producers[0].parent is not s:
            raise ValueError('Open Graph producer missing, duplicate or invalid: '+page)
        if len(consumers)!=1 or not same_tree(consumers[0],PRINT) or consumers[0].parent is not s.head:
            raise ValueError('Open Graph head renderer missing, duplicate or invalid: '+page)
        if any(is_og(n) for n in s.find_all('meta')):raise ValueError('Static Open Graph tags remain: '+page)
        for n in s.find_all('basis',core='call'):check_include(n['file'],(page,))
