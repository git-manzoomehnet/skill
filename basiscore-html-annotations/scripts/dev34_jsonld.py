"""Owner-approved JSON-LD identity policy. Semantic role comes from reviewed plan."""
from bs4 import BeautifulSoup
from project_contract import QUERY_ID
from dev33_seo import same_tree

OWNER_ID = '[##cms.cms.ownerid##]'
ROLES = ('home', 'about', 'contact', 'other')
BINDING = '[##bcjson.json.Column1##]'
SCRIPT = '<script type="application/ld+json">\n'+BINDING+'\n</script>'

def identity(meta):
    kind=meta['kind']; role=meta.get('role')
    if kind=='single' and role not in ROLES:
        raise ValueError('Single page SEO requires reviewed role: home/about/contact/other')
    if kind!='single' and role is not None:
        raise ValueError('SEO role is only for Single pages')
    ident=QUERY_ID if kind=='show' else OWNER_ID if role in ('about','contact') else None
    if 'jsonLd' in meta and (type(meta['jsonLd']) is not bool or meta['jsonLd'] != bool(ident)):
        raise ValueError('JSON-LD flag conflicts with mandatory page identity policy')
    for key in ('jsonLdId','jsonLdKey','jsonLdUsedForId','jsonLdOwnerId'):
        if key in meta:raise ValueError('JSON-LD ID is supplied by CMS, not plan: '+key)
    return ident

def source(lid, ident, name='bcjson'):
    return f'<basis core="dbsource" source="basiscore" name="{name}" lid="{lid}" usedforid="{ident}">\n  <member request="json-ld" type="scalar" name="json" />\n</basis>'

def producers(soup):
    return [n for n in soup.find_all('basis') if str(n.get('name','')).lower()=='bcjson' or (n.get('core')=='dbsource' and n.find('member',attrs={'request':'json-ld'},recursive=False))]

def scripts(soup):
    return [n for n in soup.find_all('script') if str(n.get('type','')).lower()=='application/ld+json']

def migrate(soup, offsets, meta, ident):
    """Only exact existing owner wires migrate automatically. Unknown logic blocks."""
    edits=[]; known=set()
    for n in producers(soup):
        name=n.get('name')
        if name not in ('json','bcjson') or not same_tree(n,source(meta['lid'],ident,name)) or n.parent is not soup:
            raise ValueError('Conflicting JSON-LD source; review migration')
        known.add(f'[##{name}.json.Column1##]')
        o=offsets[id(n)]; edits.append((o['start'],o['end'],''))
    existing=scripts(soup)
    for n in existing:
        if n.parent is not soup.head:raise ValueError('JSON-LD must be migrated to head explicitly')
        if n.get_text().strip() not in known and not meta.get('replaceJsonLd'):
            raise ValueError('Existing JSON-LD needs review before replacement')
    return edits,existing

def verify_jsonld(outputs, metadata):
    def walk(name,stack):
        if name in stack:raise ValueError('CALL cycle during JSON-LD verification')
        s=BeautifulSoup(outputs[name],'html.parser')
        if producers(s) or scripts(s):raise ValueError('JSON-LD duplicate/shared INC requires migration: '+name)
        for n in s.find_all('basis',core='call'):walk(n['file'],stack+(name,))
    for page,meta in metadata.items():
        ident=identity(meta)
        if ident is None:continue  # unrelated preexisting JSON-LD stays untouched
        s=BeautifulSoup(outputs[page],'html.parser'); p=producers(s); r=scripts(s)
        if len(p)!=1 or not same_tree(p[0],source(meta['lid'],ident)) or p[0].parent is not s:
            raise ValueError('JSON-LD producer missing, duplicate or wrong identity: '+page)
        if len(r)!=1 or r[0].parent is not s.head or r[0].get_text().strip()!=BINDING:
            raise ValueError('JSON-LD head script missing, duplicate or invalid: '+page)
        for n in s.find_all('basis',core='call'):walk(n['file'],(page,))
