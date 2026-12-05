"""Owner URL convention: root-relative HTML URLs, without rewriting HTML or JS.
Only authored server output is normalized. Explicit URL schemes, anchors, query-only
navigation and full-URL bindings keep their meaning. CALL file names are not URLs.
"""
import re, posixpath
from html.parser import HTMLParser

ATTR=re.compile(r'''([^\s=/>]+)(?:\s*=\s*(?:"([^"]*)"|'([^']*)'|([^\s>]+)))?''')
TAG=re.compile(r'<[^\s/>]+')
URL_ATTRS={'href','src','action','formaction','poster','xlink:href','data-src','data-lazy-src','data-lazy','data-original','data-background','data-background-image','data-bg','data-bg-src','data-poster','data-image'}
SRCSET_ATTRS={'srcset','data-srcset','data-lazy-srcset'}
# Full URL fields, never prefix them with a slash. @answer can be a complete contact URL.
FULL_BINDINGS={'@largetext','@answer','@prp_7247'}
SCHEME=re.compile(r'^[a-z][a-z0-9+.-]*:',re.I)
CDN=re.compile(r'^\[##cms\.cms\.cdn##\](?:/|$)',re.I)
BINDING=re.compile(r'^\[##[^#]+\.((?:largetext|answer|prp_7247))##\]$',re.I)
CSS_URL=re.compile(r'''(?i)\burl\(\s*(?:"([^"]*)"|'([^']*)'|([^\s)]+))\s*\)''')

def normalize(value,attr,full=()):
    v=value.strip()
    if not v:return value
    # Existing accidental prefix on known full-URL tokens is a bug, not an internal path.
    raw=v[1:] if v.startswith('/') and not v.startswith('//') else v
    if attr in ('href','data-href','data-url') and raw.lower().removesuffix('@') in FULL_BINDINGS | set(full):
        new=raw
    elif attr in ('href','data-href','data-url') and BINDING.fullmatch(raw):new=raw
    elif CDN.match(raw):new=raw
    elif v.startswith(('#','?','/')) or SCHEME.match(v):return value
    elif v.startswith(('{{','${','<')) or v.lower().startswith(('var(','linear-gradient(','radial-gradient(','conic-gradient(')) or v.lower()=='none':return value  # foreign template syntax; do not corrupt it
    else:
        new=v.replace('\\','/') if v.startswith('\\') else v
        if new.startswith(('./','../')):
            # Output pages are root-level BC files, including on rewritten routes.
            path,sep,suffix=re.match(r'^([^?#]*)([?#]?)(.*)$',new,re.S).groups()
            new=posixpath.normpath('/'+path)+('/' if path.endswith('/') and posixpath.normpath('/'+path)!='/' else '')+sep+suffix
        elif not new.startswith('/'):new='/'+new
    return value[:len(value)-len(value.lstrip())]+new+value[len(value.rstrip()):]

def srcset(value,full):
    # URL is the first non-space token of each candidate; data URLs may contain commas.
    edits=[];i=0;n=len(value)
    while i<n:
        while i<n and (value[i].isspace() or value[i]==','):i+=1
        start=i
        while i<n and not value[i].isspace():i+=1
        end=i
        while end>start and value[end-1]==',':end-=1
        if end>start:
            old=value[start:end];new=normalize(old,'src',full)
            if old!=new:edits.append((start,end,new))
        if end<i:continue
        depth=0
        while i<n:
            c=value[i];i+=1
            if c=='(':depth+=1
            elif c==')':depth=max(0,depth-1)
            elif c==',' and depth==0:break
    for a,b,v in reversed(edits):value=value[:a]+v+value[b:]
    return value

def css(value,full):
    def sub(m):
        idx=next(i for i in (1,2,3) if m[i] is not None)
        a,b=m.span(idx);a-=m.start();b-=m.start()
        v=m[idx]
        q=re.fullmatch(r'(&quot;|&#34;|&apos;|&#39;)(.*)\1',v,re.S|re.I)
        new=q[1]+normalize(q[2],'src',full)+q[1] if q else normalize(v,'src',full)
        return m[0][:a]+new+m[0][b:]
    return CSS_URL.sub(sub,value)

class Scanner(HTMLParser):
    def __init__(self,body,full=()):
        super().__init__(convert_charrefs=False);self.body=body;self.full=full;self.edits=[];self.lines=[0];self.template=False
        self.lines.extend(m.end() for m in re.finditer('\n',body));self.feed(body);self.close()
    def position(self):
        l,c=self.getpos();return self.lines[l-1]+c
    def handle_starttag(self,tag,attrs):
        text=self.get_starttag_text();base=self.position();head=TAG.match(text)
        if not head:return
        if tag=='script':self.template=dict(attrs).get('type','').lower()=='text/template'
        for m in ATTR.finditer(text,head.end()):
            k=m[1].lower();idx=next((i for i in (2,3,4) if m[i] is not None),None)
            if idx is None:continue
            v=m[idx];a,b=m.span(idx)
            if k in URL_ATTRS:
                if k in {'data-bg','data-background','data-background-image','data-image'} and not re.search(r'[/\\.@]|\[##|^data:',v,re.I):continue
                new=normalize(v,k,self.full)
            elif k in SRCSET_ATTRS:new=srcset(v,self.full)
            elif k=='style':new=css(v,self.full)
            else:continue
            if new!=v:self.edits.append((base+a,base+b,new,k,v))
    def handle_startendtag(self,tag,attrs):
        self.handle_starttag(tag,attrs)
        if tag=='script':self.template=False
    def handle_endtag(self,tag):
        if tag=='script':self.template=False
    def handle_data(self,data):
        if self.template:
            base=self.position()
            self.edits.extend((base+a,base+b,new,k,old) for a,b,new,k,old in Scanner(data,self.full).edits)

def reviewed_bindings(plan):
    bindings=plan.get('dev32',{}).get('fullUrlBindings',{})
    if not isinstance(bindings,dict):raise ValueError('fullUrlBindings must map exact @field to evidence')
    for key,reason in bindings.items():
        if not re.fullmatch(r'@[a-zA-Z_][\w]*',key) or not isinstance(reason,str) or not reason.strip():raise ValueError('Full URL binding requires exact field and evidence')
    return sorted(k.lower() for k in bindings)

def apply(outputs,plan):
    full=reviewed_bindings(plan);counts={}
    for name in sorted(outputs):
        body=outputs[name]; edits=Scanner(body,full).edits
        for a,b,new,k,old in sorted(edits,reverse=True):body=body[:a]+new+body[b:]
        outputs[name]=body;counts[name]=len(edits)
    verify(outputs,full)
    return {'policy':'root-relative-v1','fullUrlBindings':full,'normalizedByFile':counts,'total':sum(counts.values())}

def verify(code,full=()):
    for name,body in sorted(code.items()):
        edits=Scanner(body,full).edits
        if edits:
            _,_,new,k,old=edits[0];raise ValueError(f'URL policy violation: {name}: {k}={old!r}; expected {new!r}')
