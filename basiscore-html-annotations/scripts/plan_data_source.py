"""Documented source planner; never emits runtime code."""
import json
from pathlib import Path
REGISTRY=Path(__file__).resolve().parents[1]/'references'/'data-source-registry.json'
def plan(content,purpose,*,lid=None,blgid=None,origin_content=None,usedforid=None,parentid=None,media_kind=None):
    registry=json.loads(REGISTRY.read_text())
    candidates={'list':'basiscore/list','show':'basiscore/view','category':'basiscore/cat','breadcrumb':'basiscore/navigationcat','media':'media/else-list','company':'basiscore/ownerview','related':'basiscore/list','category_breadcrumb':'basiscore/navcatid'}
    endpoint=candidates.get(purpose); spec=registry['endpoints'].get(endpoint,{})
    # Related queries are scoped to the current page, not the returned objects.
    aliases=registry.get('contentAliases',{})
    # Independent lists/categories use the requested content, not the page type.
    mid_content=origin_content if purpose=='related' or (origin_content is not None and purpose in ('show','breadcrumb','media')) else content
    mid=registry['midMappings'].get(mid_content); missing=[]
    if purpose=='related' and origin_content is None: missing.append('origin_content (page type)')
    if spec.get('status')!='documented_partial': missing.append('verified endpoint contract')
    else:
        if not spec['parameters']['member']['fixed'].get('request'): missing.append('exact fixed member request confirmation')
        missing.append('runtime syntax confirmation')
    if purpose in ('list','show','related','category','breadcrumb','category_breadcrumb') and mid is None: missing.append('mid')
    if isinstance(lid,str): lid=registry['lidMappings'].get(lid.lower())
    if type(lid) is not int or lid not in registry['lidMappings'].values(): missing.append('lid (if required by endpoint)')
    if purpose in ('related','breadcrumb','show','media','company') and usedforid is None: missing.append('usedforid')
    if purpose=='related':
        origin=aliases.get(origin_content,origin_content)
        dest=aliases.get(content,content)
        expected=registry['relatedParameter']['valueMapping'].get(origin,{}).get(dest)
        if expected is None: missing.append('documented origin/destination relationship')
        if blgid is None: blgid=expected
        elif expected is not None and blgid!=expected: missing.append('blgid conflicts with documented relationship')
        if blgid is None: missing.append('blgid')
    sourcemid=None; media_format=None
    if purpose in ('category','category_breadcrumb') and parentid is None: missing.append('parentid')
    if purpose=='media':
        sourcemid=aliases.get(mid_content,mid_content)
        if sourcemid not in ('product','article'): missing.append('verified sourcemid'); sourcemid=None
        media_format=registry['mediaFormatMappings'].get(media_kind)
        if media_kind is not None and media_format is None: missing.append('verified media format')
        if media_kind in ('catalog','datasheet'): missing.append('PDF semantic discriminator if multiple PDF roles exist')
    if endpoint is None: missing.append('endpoint selection')
    return {'content':content,'purpose':purpose,'originContent':origin_content,'midContent':mid_content,'candidateEndpoint':endpoint,'parameterCandidates':{'mid':mid if purpose not in ('media','company') else None,'sourcemid':sourcemid,'format':media_format,'parentid':parentid,'lid':lid,'usedforid':usedforid,'blgid':blgid if purpose=='related' else None},'documentedFields':spec.get('fields'),'parameterPlacement':spec.get('parameterPlacement'),'status':'unresolved','missing':missing,'generationAllowed':False}
