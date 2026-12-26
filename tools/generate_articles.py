#!/usr/bin/env python3
"""Generate Ledger Wren static article pages from articles.json (single source of truth).
Staging Phase 1. No live deployment. Run: python3 tools/generate_articles.py
Outputs site/articles/*.html, site/articles/index.html, site/assets/*,
site/sitemap.xml, site/robots.txt, site/hash-map-snippet.html
"""
import json, html, os, textwrap, argparse, sys, shutil, datetime
from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = json.load(open(os.path.join(ROOT, "articles.json")))
SITE = DATA["site"]; ORIGIN = SITE["origin"]
MODE="staging"; INCLUDED=set()

CSS = """:root{--bg:#f2f5ee;--surface:#fff;--surface2:#e9efe2;--ink:#17231e;--muted:#5b6a61;--green:#173f33;--green2:#1f5c48;--gold:#b97f26;--rust:#b84a2b;--line:#d8e0d2;--sage:#cfe0cf;--shadow:0 18px 45px rgba(23,63,51,.13);--radius:20px}
@media(prefers-color-scheme:dark){:root{--bg:#0f1713;--surface:#18231d;--surface2:#1e2d24;--ink:#eef4ec;--muted:#a9bab0;--green:#9fd3b8;--green2:#7fc7a5;--gold:#e0aa4e;--rust:#ef8a68;--line:#2c3d33;--sage:#24382c}}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--ink);font-family:"Public Sans",system-ui,sans-serif;line-height:1.55}
a{color:var(--green2)}.wrap{max-width:1180px;margin:0 auto;padding:0 20px}
.skip{position:absolute;left:-9999px}.skip:focus{left:12px;top:12px;background:var(--surface);padding:10px;z-index:99}
header{position:sticky;top:0;z-index:40;background:var(--bg);border-bottom:1px solid var(--line)}
.nav{display:flex;align-items:center;gap:18px;min-height:64px;flex-wrap:wrap}
.brand{text-decoration:none;color:var(--ink);font-weight:800;line-height:1.05;padding:10px 0}
.brand small{display:block;font-weight:600;color:var(--muted);font-size:12px}
.nav-links{margin-left:auto;display:flex;gap:4px;flex-wrap:wrap;justify-content:flex-end}
.nav-links a{color:var(--ink);text-decoration:none;font-weight:600;font-size:14px;padding:12px 10px;border-radius:999px;min-height:48px;display:inline-flex;align-items:center}
.nav-links a:hover,.nav-links a.active{background:var(--surface2)}
main{padding:36px 0 56px}.article{max-width:760px;margin:0 auto}
.crumbs{font-size:14px;color:var(--muted);margin-bottom:18px}.crumbs a{color:var(--muted)}
.kicker{font-weight:800;color:var(--rust);letter-spacing:.08em;text-transform:uppercase;font-size:12px}
h1,h2,h3{font-family:Newsreader,Georgia,serif;line-height:1.08}
h1{font-size:clamp(34px,5vw,54px);margin:10px 0 14px;font-weight:600}
.dek{font-size:19px;color:var(--muted)}.byline{color:var(--muted);font-size:14px;margin:16px 0 24px}
.hero{width:100%;height:auto;border-radius:var(--radius);border:1px solid var(--line);box-shadow:var(--shadow)}
.body{font-size:17px;line-height:1.7}.body h2{font-size:30px;margin:34px 0 10px}.body h3{font-size:23px;margin:26px 0 8px}
.cta{background:var(--surface);border:1px solid var(--line);border-radius:var(--radius);padding:22px;margin:28px 0}
.btn{display:inline-flex;align-items:center;justify-content:center;border:1px solid var(--green);background:var(--green);color:#fff;text-decoration:none;font-weight:700;border-radius:999px;padding:11px 18px;min-height:46px;margin:6px 8px 6px 0}
@media(prefers-color-scheme:dark){.btn{background:#245c47;color:#fff}}
.btn.ghost{background:transparent;color:var(--ink);border-color:var(--line)}
.inline-img{margin:28px 0}.inline-img img{width:100%;height:auto;border-radius:var(--radius);border:1px solid var(--line)}.related{margin:32px 0}.related li{margin:8px 0;min-height:32px}
.reviewed{color:var(--muted);font-size:13px;border-top:1px solid var(--line);padding-top:14px;margin-top:36px}
footer{border-top:1px solid var(--line);padding:28px 0;color:var(--muted);font-size:14px}
footer a{color:var(--muted);margin-right:14px;display:inline-flex;min-height:44px;align-items:center}
.cards{display:grid;grid-template-columns:repeat(auto-fill,minmax(280px,1fr));gap:18px}
.card{background:var(--surface);border:1px solid var(--line);border-radius:var(--radius);padding:20px}
.card img{width:100%;height:auto;border-radius:12px}
a:focus-visible{outline:3px solid var(--gold);outline-offset:2px}
@media(max-width:720px){.nav-links{margin-left:0;justify-content:flex-start}.nav-links a{font-size:13.5px;padding:10px 7px}main{padding:24px 0 44px}}
"""

JS = """(function(){
  function track(path,title){if(window.goatcounter&&typeof window.goatcounter.count==='function'){window.goatcounter.count({path:path,title:title,event:true});}}
  document.addEventListener('click',function(e){
    var a=e.target.closest('a'); if(!a) return;
    var href=a.getAttribute('href')||'', slug=document.body.getAttribute('data-article-slug')||'articles-index';
    if(/gumroad\\.com/.test(href)&&!/gumroad\\.com\\/library/.test(href)){track('event-article-'+slug+'-gumroad','Article Gumroad CTA: '+slug);}
    else if(/downloads\\//.test(href)||/\\.(pdf|docx|xlsx|zip)($|[?#])/i.test(href)){track('event-article-'+slug+'-download','Article download: '+slug);}
    else if(/gumroad\\.com\\/library/.test(href)){track('event-access-purchases','Access your purchases click');}
  },true);
})();
"""

NAV = [("Home","/#home"),("By Role","/#by-role"),("Downloads","/#downloads"),("Learning Library","/#learning-library"),("Grant Fit Check","/#find-grants"),("Grant Finder","/#grant-finder"),("Tools","/#tools"),("Articles","/articles/"),("Bundles","/#bundles"),("What's New","/#whats-new"),("Pricing","/pricing.html"),("Join the List","/#join-list"),("Access your purchases","https://gumroad.com/library")]

def nav(active="Articles"):
    links="".join(f'<a href="{h}"{" class=active aria-current=page" if n==active else ""}>{html.escape(n)}</a>' for n,h in NAV)
    return f'<header><div class="wrap nav"><a class="brand" href="/">Ledger Wren<small>for Nonprofits</small></a><nav class="nav-links" aria-label="Main">{links}</nav></div></header>'

FOOTER = '<footer><div class="wrap"><nav aria-label="Footer"><a href="/">Home</a><a href="/articles/">Articles</a><a href="/pricing.html">Pricing</a><a href="/#join-list">Join the List</a><a href="https://gumroad.com/library">Access your purchases</a></nav><p>Ledger Wren for Nonprofits — Created by a nonprofit leader, for nonprofit leaders.</p></div></footer>'

def head(title, desc, canonical, image=None, jsonld=None):
    og = ""
    if image:
        og = f'<meta property="og:image" content="{image}"><meta property="og:image:width" content="1200"><meta property="og:image:height" content="630"><meta name="twitter:card" content="summary_large_image"><meta name="twitter:image" content="{image}">'
    ld = f'<script type="application/ld+json">{json.dumps(jsonld)}</script>' if jsonld else ""
    return f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<meta name="color-scheme" content="light dark">
<title>{html.escape(title)}</title>
<meta name="description" content="{html.escape(desc)}">
<link rel="canonical" href="{canonical}">
<meta name="robots" content="{"index,follow" if MODE=="production" else "noindex,nofollow"}">
<meta property="og:type" content="article"><meta property="og:site_name" content="{SITE['name']}">
<meta property="og:title" content="{html.escape(title)}"><meta property="og:description" content="{html.escape(desc)}">
<meta property="og:url" content="{canonical}">{og}
<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Newsreader:opsz,wght@6..72,500;6..72,600;6..72,700&family=Public+Sans:wght@400;500;600;700;800&display=swap" rel="stylesheet">
<link rel="stylesheet" href="/assets/articles.css">{ld}
<script data-goatcounter="{SITE['goatcounter']}" async src="//gc.zgo.at/count.js"></script>
</head>"""

def make_image(article, path):
    img = Image.new("RGB",(1200,630),(23,63,51)); d=ImageDraw.Draw(img)
    d.rectangle([0,560,1200,630],fill=(185,127,38))
    try: f1=ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf",64); f2=ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",30)
    except Exception: f1=f2=ImageFont.load_default()
    y=120
    for line in textwrap.wrap(article["title"],width=26)[:4]:
        d.text((80,y),line,font=f1,fill=(242,245,238)); y+=78
    d.text((80,500),"Ledger Wren for Nonprofits",font=f2,fill=(207,224,207))
    img.save(path,"PNG")

def article_page(a):
    canonical=f"{ORIGIN}/articles/{a['slug']}.html"
    image=f"{ORIGIN}/assets/images/articles/{a['slug']}.png"
    jsonld={"@context":"https://schema.org","@graph":[
      {"@type":"Article","headline":a["title"],"description":a["metaDescription"],
       "author":{"@type":"Organization","name":SITE["name"]},
       "publisher":{"@type":"Organization","name":SITE["name"],"url":ORIGIN+"/"},
       "datePublished":a["datePublished"],"dateModified":a["dateModified"],
       "mainEntityOfPage":canonical,"image":image,"articleSection":a["tag"],"inLanguage":"en-US"},
      {"@type":"BreadcrumbList","itemListElement":[
        {"@type":"ListItem","position":1,"name":"Home","item":ORIGIN+"/"},
        {"@type":"ListItem","position":2,"name":"Articles","item":ORIGIN+"/articles/"},
        {"@type":"ListItem","position":3,"name":a["title"],"item":canonical}]}]}
    if a.get("faq"):
        jsonld["@graph"].append({"@type":"FAQPage","mainEntity":[{"@type":"Question","name":f["q"],"acceptedAnswer":{"@type":"Answer","text":f["a"]}} for f in a["faq"]]})
    related="".join(f'<li><a href="{r["href"]}">{html.escape(r["label"])}</a></li>' for r in a["related"] if not (r["href"].startswith("/articles/") and r["href"].endswith(".html") and r["href"].split("/")[-1][:-5] not in INCLUDED))
    reviewed = f'<p class="reviewed">Last reviewed {a["lastReviewed"]}.</p>' if a.get("lastReviewed") else ""
    mins = f' · {a["mins"]} min read' if a.get("mins") else ""
    return head(a["metaTitle"],a["metaDescription"],canonical,image,jsonld)+f"""
<body data-article-slug="{a['slug']}"><a class="skip" href="#main">Skip to content</a>{nav()}
<main id="main"><div class="wrap"><article class="article">
<nav class="crumbs" aria-label="Breadcrumb"><a href="/">Home</a> / <a href="/articles/">Articles</a> / {html.escape(a['tag'])}</nav>
<p class="kicker">{html.escape(a['tag'])}</p><h1>{html.escape(a['title'])}</h1>
<p class="dek">{html.escape(a['dek'])}</p>
<p class="byline">Ledger Wren for Nonprofits{mins}</p>
<img class="hero" src="/assets/images/articles/{a['slug']}.png" alt="{html.escape(a['imageAlt'])}" width="1200" height="630">
{"" if MODE=="production" else '<p class="kicker">Staging preview — not for publication</p>'}<div class="body">{a['bodyHtml']}</div>
<section class="cta" aria-label="Next steps"><h2>Put this into practice</h2>
<a class="btn ghost" href="{a['freeCta']['href']}">{html.escape(a['freeCta']['label'])}</a>
<a class="btn" href="{a['paidCta']['href']}">{html.escape(a['paidCta']['label'])}</a>
<p><a href="/#join-list">Join the list for the free starter kit</a> · <a href="/pricing.html">Compare memberships and bundles</a></p></section>
<section class="related"><h2>Related reading</h2><ul>{related}</ul></section>
{reviewed}
</article></div></main>{FOOTER}
<script src="/assets/articles.js"></script></body></html>"""

def index_page(articles):
    canonical=ORIGIN+"/articles/"
    cards="".join(f'<article class="card"><img src="/assets/images/articles/{a["slug"]}.png" alt="{html.escape(a["imageAlt"])}" width="1200" height="630" loading="lazy"><p class="kicker">{html.escape(a["tag"])}</p><h2><a href="/articles/{a["slug"]}.html">{html.escape(a["title"])}</a></h2><p>{html.escape(a["dek"])}</p></article>' for a in articles)
    return head("Articles | Ledger Wren for Nonprofits","Plain-English articles on nonprofit finance, board governance, grants, and leadership for small nonprofit teams.",canonical)+f"""
<body data-article-slug="articles-index"><a class="skip" href="#main">Skip to content</a>{nav()}
<main id="main"><div class="wrap"><p class="kicker">Articles</p><h1>Plain-English guidance for nonprofit leaders</h1>
<p class="dek">Finance, governance, grants, and leadership — written for small teams carrying many jobs at once.</p>
<div class="cards">{cards}</div></div></main>{FOOTER}
<script src="/assets/articles.js"></script></body></html>"""

PLACEHOLDER_MARKERS=["staging placeholder","placeholder —","placeholder -","to be inserted","lorem ipsum"]
def is_placeholder(a):
    b=(a.get("bodyHtml") or "").lower()
    return any(m in b for m in PLACEHOLDER_MARKERS)
def publishable(a, as_of):
    return a.get("status")=="published" and a.get("publishDate","9999")<=as_of and not is_placeholder(a)
def check_publish_ready(a):
    errs=[]
    for f in ["title","metaTitle","metaDescription","dek","bodyHtml","imageAlt","datePublished","dateModified","publishDate"]:
        if not a.get(f): errs.append(f"{a.get('slug')}: missing {f}")
    if is_placeholder(a): errs.append(f"{a.get('slug')}: placeholder body cannot publish")
    if a.get("datePublished")!=a.get("publishDate"): errs.append(f"{a.get('slug')}: datePublished must equal genuine publishDate")
    if a.get("dateModified","")<a.get("datePublished",""): errs.append(f"{a.get('slug')}: dateModified before datePublished")
    if a.get("lastReviewed") and a["lastReviewed"]<a.get("datePublished",""): errs.append(f"{a.get('slug')}: lastReviewed before publication")
    for c in ["freeCta","paidCta"]:
        if not (a.get(c) or {}).get("href") or not (a.get(c) or {}).get("label"): errs.append(f"{a.get('slug')}: missing {c} href/label")
    return errs
def main():
    global MODE, INCLUDED
    ap=argparse.ArgumentParser(); ap.add_argument("--mode",choices=["staging","production"],default="staging")
    ap.add_argument("--as-of",default=datetime.date.today().isoformat(),help="production cutoff YYYY-MM-DD; articles with later publishDate are excluded")
    ap.add_argument("--only",help="build only this slug (plus index/sitemap); still status/date gated in production")
    args=ap.parse_args(); MODE=args.mode
    if MODE=="production":
        errs=[]
        for a in DATA["articles"]:
            if a.get("status")=="published" and a.get("publishDate","9999")<=args.as_of: errs+=check_publish_ready(a)
        if errs: print("PRODUCTION BUILD REFUSED:"); [print(" -",e) for e in errs]; sys.exit(2)
        included=[a for a in DATA["articles"] if publishable(a,args.as_of)]
    else:
        included=list(DATA["articles"])
    if args.only: included=[a for a in included if a["slug"]==args.only]
    INCLUDED={a["slug"] for a in included}
    out=os.path.join(ROOT,"site-staging" if MODE=="staging" else "site-production")
    if os.path.isdir(out): shutil.rmtree(out)
    os.makedirs(os.path.join(out,"articles"),exist_ok=True)
    os.makedirs(os.path.join(out,"assets","images","articles"),exist_ok=True)
    open(os.path.join(out,"assets","articles.css"),"w").write(CSS)
    open(os.path.join(out,"assets","articles.js"),"w").write(JS)
    inline_src=os.path.join(ROOT,"inline-images")
    if os.path.isdir(inline_src):
        for fn in os.listdir(inline_src):
            if any(fn.startswith(a["slug"]+"-") for a in included):
                shutil.copy(os.path.join(inline_src,fn),os.path.join(out,"assets","images","articles",fn))
    for a in included:
        make_image(a, os.path.join(out,"assets","images","articles",a["slug"]+".png"))
        open(os.path.join(out,"articles",a["slug"]+".html"),"w").write(article_page(a))
    if included:
        open(os.path.join(out,"articles","index.html"),"w").write(index_page(included))
    core=[p for p in DATA["corePages"] if p["path"]!="/articles/" or included]
    urls=[(ORIGIN+p["path"],p["lastmod"]) for p in core]
    urls+=[(f"{ORIGIN}/articles/{a['slug']}.html",a["dateModified"]) for a in included]
    sm='<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
    sm+="".join(f"  <url><loc>{u}</loc><lastmod>{d}</lastmod></url>\n" for u,d in urls)+"</urlset>\n"
    open(os.path.join(out,"sitemap.xml"),"w").write(sm)
    open(os.path.join(out,"robots.txt"),"w").write("User-agent: *\nAllow: /\n\nSitemap: "+ORIGIN+"/sitemap.xml\n")
    enabled={k:DATA["legacyHashMap"][k] for k in DATA["legacyHashRedirectEnabled"]}
    snippet=f"""<!-- Ledger Wren legacy article hash mapping. Insert before </body> on index.html.
     Only IDs in ENABLED redirect; add each legacy ID when its /articles/<slug>.html page is live (January migration).
     Hash fragments never reach the server, so GitHub Pages cannot redirect these server-side. -->
<script>
(function(){{
  var MAP={json.dumps(DATA['legacyHashMap'])};
  var ENABLED={json.dumps(enabled)};
  function go(){{var m=location.hash.match(/^#article-(a\d+)$/);if(m&&ENABLED[m[1]]){{location.replace('/articles/'+ENABLED[m[1]]+'.html');}}}}
  window.addEventListener('hashchange',go);go();
}})();
</script>
"""
    open(os.path.join(out,"hash-map-snippet.html"),"w").write(snippet)
    print(f"{MODE} build as-of {args.as_of}: {len(included)} article(s) {sorted(INCLUDED)}, sitemap {len(urls)} urls -> {out}")
if __name__=="__main__": main()
