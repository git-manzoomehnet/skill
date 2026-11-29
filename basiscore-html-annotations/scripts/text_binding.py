"""Replace selected direct nonempty text nodes; preserve child DOM and whitespace."""
import re
from semantic_coverage import text_nodes

def apply(el, token):
    if el.has_attr('data-bc-text-template'):
        if el.find(True):raise ValueError('Text template cannot clear child markup')
        el.clear();el.append(el['data-bc-text-template'])
    nodes=text_nodes(el)
    for key,value in list(el.attrs.items()):
        m=re.fullmatch(r'data-bc-text-(?:(template)-)?(\d+)',key)
        if not m:continue
        idx=int(m[2])
        if idx>=len(nodes):raise ValueError('Direct text node no longer exists')
        node=nodes[idx]; original=str(node); lead=re.match(r'\s*',original)[0];tail=re.search(r'\s*$',original)[0]
        node.replace_with(lead+el.get('data-bc-text-prefix-'+m[2],'')+(value if m[1] else token(value))+el.get('data-bc-text-suffix-'+m[2],'')+tail)
