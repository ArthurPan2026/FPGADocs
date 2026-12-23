"""Build versioned technical manuals from Markdown without executing embedded markup."""
import argparse, csv, hashlib, io, json, re, tomllib
from pathlib import Path
from markdown_it import MarkdownIt
import pymupdf, typst

def digest(data):
    return hashlib.sha256(data).hexdigest()

def q(value):
    return json.dumps(str(value), ensure_ascii=False)

def wrap(s):
    return re.sub(r'[^\s\u3000-\u9fff]{17,}',lambda m:'\u200b'.join(re.findall('.{1,14}',m[0])),s)

def inline(token):
    out = []
    opened = []
    for t in token.children:
        if t.type == "link_open":
            url = t.attrGet("href")
            opened.append(url.startswith(("https://","http://")))
            if opened[-1]:
                out.append("#link("+q(url)+")[")
        elif t.type == "link_close":
            if opened.pop():
                out.append("]")
        elif t.type in ("strong_open","em_open"):
            out.append("#strong[")
        elif t.type in ("strong_close","em_close"):
            out.append("]")
        elif t.type in ("hardbreak","softbreak"):
            out.append(" ")
        elif t.type == "code_inline":
            out.append("#text(fill:teal,size:0.93em,"+q(wrap(t.content))+")")
        elif t.type == "image":
            raise ValueError("Use a reviewed figure directive for images")
        else:
            out.append("#text("+q(wrap(t.content))+")")
    return ''.join(out)

def render(md, root, inputs):
    tokens=MarkdownIt("commonmark",{"html":False}).enable("table").parse(md)
    out=[]
    mode=None
    for i,t in enumerate(tokens):
        if t.type=="table_open":
            mode="table"
            cells=[]
            cols=0
        elif t.type=="th_open":
            cols+=1
        elif t.type=="table_close":
            out.append(f"#matrix({cols},("+','.join(cells)+',))')
            mode=None
        elif t.type=="inline":
            prev=tokens[i-1]
            if mode=="table":
                cells.append("["+inline(t)+"]")
            elif prev.type=="heading_open":
                out.append(("#chapter" if prev.tag=="h1" else "#heading(level:2)")+"["+inline(t)+"]")
            elif t.content.startswith("::figure "):
                name,caption=t.content[9:].split(" | ",1)
                read(root,name,inputs)
                path=(root/name).resolve().relative_to(root.resolve()).as_posix()
                out.append("#figure(image("+q("/"+path)+",width:100%),caption:"+q(caption)+")")
            elif prev.type=="paragraph_open" and i>=2 and tokens[i-2].type=="list_item_open":
                out.append("•  "+inline(t))
            elif prev.type=="paragraph_open" and i>=2 and tokens[i-2].type=="blockquote_open":
                out.append("#note["+inline(t)+"]")
            else:
                out.append(inline(t))
        elif t.type in ("fence","code_block"):
            out.append("#sample("+q(wrap(t.content.rstrip()))+")")
    return '\n\n'.join(out)

def read(root,name,inputs):
    p=(root/name).resolve()
    if not p.is_relative_to(root.resolve()):
        raise ValueError(name)
    data=p.read_bytes()
    inputs[name]=digest(data)
    return data

def expand(md,root,inputs,facts):
    def measurements(m):
        rows=list(csv.reader(io.StringIO(read(root,m[1],inputs).decode("utf-8-sig"))))
        if not rows or not rows[0] or any(len(r)!=len(rows[0]) for r in rows):
            raise ValueError("Invalid measurement table")
        def line(row):
            return "| "+" | ".join(s.replace("|",r"\|").replace("\n"," ") for s in row)+" |"
        return "\n".join([line(rows[0]),line(["---"]*len(rows[0])),*map(line,rows[1:])])
    md=re.sub(r"(?m)^::csv (.+)$",measurements,md)
    def section(m):
        path,heading=m.groups()
        source=read(root,path,inputs).decode("utf8").replace("\r\n","\n")
        parts=re.split(r"(?m)^## ",source)
        hits=[x.partition("\n")[2] for x in parts[1:] if x.splitlines()[0].strip()==heading]
        if len(hits)!=1:
            raise ValueError(m[0])
        return re.sub(r'(?m)^(?:!\[.*\]|\[(?:图源|Source|Diagram source)\])\(.*\)\s*$','',hits[0]).strip()
    md=re.sub(r"(?m)^::include (.+?) \| (.+)$",section,md)
    if re.search(r"(?m)^(?:@@|::include)",md):
        raise ValueError("Unresolved section reference")
    def fact(m):
        obj=facts
        for key in m[1].split('.'):
            obj=obj[key]
        return str(obj)
    result=re.sub(r'\{\{([\w.]+)\}\}',fact,md)
    if "{{" in result or "}}" in result:
        raise ValueError("Unresolved data binding")
    return result

def check(pdf):
    with pymupdf.open(pdf) as doc:
        if not doc.get_toc():
            raise ValueError("Missing bookmarks")
        for p in doc:
            if abs(p.rect.width-595)>1 or abs(p.rect.height-842)>1:
                raise ValueError("Expected A4 portrait")
            if not p.get_text().strip() or "\ufffd" in p.get_text():
                raise ValueError(f"Invalid text on page {p.number+1}")
            for w in p.get_text("words"):
                if w[0]<0 or w[2]>p.rect.width+1:
                    raise ValueError(f"Horizontal overflow on page {p.number+1}")
        return len(doc)

def build(config,out,release=False):
    root=config.resolve().parent
    cfg=tomllib.loads(config.read_text(encoding="utf8"))
    common={}
    facts=json.loads(read(root,cfg["facts"],common)) if "facts" in cfg else {}
    if cfg.get("version_key") and cfg["version"]!=facts[cfg["version_key"]]["version"]:
        raise ValueError("Evidence version mismatch")
    if release and (cfg.get("pending")!=[] or cfg.get("approved") is not True):
        raise ValueError("Release blocked pending review")
    if release:
        for code in {b["code"] for b in cfg["books"]}:
            editions=[b for b in cfg["books"] if b["code"]==code]
            if {b["lang"] for b in editions}!=set(cfg["languages"]) or len({b["revision"] for b in editions})!=1:
                raise ValueError("Edition mismatch: "+code)
    out.mkdir(parents=True,exist_ok=True)
    template=Path(__file__).with_name("book.typ").read_text(encoding="utf8")
    records={}
    for book in cfg["books"]:
        inputs=common.copy()
        md=expand(read(root,book["source"],inputs).decode("utf8").replace("\r\n","\n"),root,inputs,facts)
        lang=book["lang"]
        status=("正式版" if release else "审阅稿") if lang=="zh-CN" else ("Published" if release else "Review")
        args=[cfg["project"],book["title"],book["code"],"v"+cfg["version"],book["revision"],status,lang.split("-")[0]]
        name="-".join([args[0],args[3],args[2],args[4],lang,"release" if release else "review"])
        if not re.fullmatch(r'[\w.-]+',name) or name in records:
            raise ValueError(name)
        src=template+"\n#publication("+','.join(map(q,args))+")[\n"+render(md,root,inputs)+"\n]"
        target=out/(name+".pdf")
        cache=out/(name+".json")
        key=digest((src+json.dumps(inputs,sort_keys=True)).encode())
        old=json.loads(cache.read_text()) if cache.exists() else {}
        if not target.exists() or key!=old.get("key") or digest(target.read_bytes())!=old.get("sha256"):
            data=typst.compile(src.encode(),root=str(root),timestamp=0)
            tmp=target.with_suffix(".tmp.pdf")
            tmp.write_bytes(data)
            check(tmp)
            tmp.replace(target)
        item=dict(key=key,inputs=inputs,sha256=digest(target.read_bytes()),pages=check(target))
        cache.write_text(json.dumps(item,indent=2),encoding="utf8")
        records[name]=item
        print(name,item["pages"])
    return records

def main():
    p=argparse.ArgumentParser()
    p.add_argument("manifest",type=Path)
    p.add_argument("--out",type=Path,default=Path("out"))
    p.add_argument("--release",action="store_true")
    a=p.parse_args()
    build(a.manifest,a.out,a.release)
