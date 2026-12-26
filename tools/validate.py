#!/usr/bin/env python3
import argparse,json,os,re,sys,xml.etree.ElementTree as ET
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ap=argparse.ArgumentParser();ap.add_argument("--mode",choices=["staging","production"],default="staging");ap.add_argument("--as-of",default="9999-12-31");args=ap.parse_args()
SITE=os.path.join(ROOT,"site-staging" if args.mode=="staging" else "site-production")
data=json.load(open(os.path.join(ROOT,"articles.json")));checks=[];fails=[]
def check(n,c,d=""):
 checks.append((n,bool(c)))
 if not c:fails.append(n+" "+d)
PH=["staging placeholder","to be inserted","lorem ipsum"]
def is_ph(a):return any(m in (a.get("bodyHtml") or "").lower() for m in PH)
included=[a for a in data["articles"] if args.mode=="staging" or (a.get("status")=="published" and a.get("publishDate","9999")<=args.as_of and not is_ph(a))]
inc={a["slug"] for a in included};excluded=[a for a in data["articles"] if a["slug"] not in inc]
alltext=""
for dp,_,fs in os.walk(SITE):
 for f in fs:
  if f.endswith((".html",".xml",".txt",".js",".css")):alltext+=open(os.path.join(dp,f),errors="ignore").read()+"\n"
if args.mode=="production":
 for m in PH+["Staging preview","noindex"]:check("prod free of "+m,m.lower() not in alltext.lower())
 for a in excluded:check("prod excludes "+a["slug"],a["slug"] not in alltext)
check("article-specific assets",os.path.exists(os.path.join(SITE,"assets/articles.css")) and os.path.exists(os.path.join(SITE,"assets/articles.js")) and "assets/site.css" not in alltext and "assets/site.js" not in alltext)
for a in included:
 p=os.path.join(SITE,"articles",a["slug"]+".html");t=open(p).read() if os.path.exists(p) else ""
 check(a["slug"]+" exists",bool(t));check(a["slug"]+" title",f"<title>{a['metaTitle']}</title>" in t)
 check(a["slug"]+" meta len",100<=len(a["metaDescription"])<=170)
 check(a["slug"]+" canonical",f'rel="canonical" href="https://ledgerwren.com/articles/{a["slug"]}.html"' in t)
 check(a["slug"]+" og",'property="og:title"' in t and "twitter:card" in t)
 m=re.search(r'application/ld\+json">(.+?)</script>',t);art=(json.loads(m.group(1)) if m else {}).get("@graph",[{}])[0]
 check(a["slug"]+" jsonld dates",art.get("datePublished")==a["datePublished"] and art.get("dateModified")==a["dateModified"])
 body=t.split("</head>")[1] if "</head>" in t else ""; check(a["slug"]+" no visible pub date",a["datePublished"] not in body or ("Last reviewed "+a["datePublished"]) in body)
 check(a["slug"]+" goatcounter","ledgerwren.goatcounter.com/count" in t and "articles.js" in t)
 check(a["slug"]+" image alt",f'alt="{a["imageAlt"]}"' in t and os.path.exists(os.path.join(SITE,"assets/images/articles",a["slug"]+".png")))
 check(a["slug"]+" one h1",t.count("<h1>")==1)
 check(a["slug"]+" ctas",a["paidCta"]["href"] in t and a["freeCta"]["href"] in t and "$" in a["paidCta"]["label"])
 for r in a["related"]:
  slug=r["href"].split("/")[-1][:-5] if r["href"].startswith("/articles/") and r["href"].endswith(".html") else None
  check(a["slug"]+" related "+r["href"],(r["href"] not in t) if slug and slug not in inc else (r["href"] in t))
 check(a["slug"]+" nav",all(x in t for x in ["By Role","Learning Library","Grant Finder","Access your purchases","Pricing"]))
 check(a["slug"]+" robots meta",("noindex" in t and "Staging preview" in t) if args.mode=="staging" else "index,follow" in t)
 for href in re.findall(r'href="(/[^"#]+)"',t):
  if href.startswith(("/articles/","/assets/")):
   local=os.path.join(SITE,href.lstrip("/"))
   if href.endswith("/"):local=os.path.join(local,"index.html")
   check("local "+href,os.path.exists(local))
idx=os.path.join(SITE,"articles","index.html")
if included:
 it=open(idx).read() if os.path.exists(idx) else ""
 check("index only included",bool(it) and all(a["slug"] in it for a in included) and all(a["slug"] not in it for a in excluded))
else:check("no index when none published",not os.path.exists(idx))
ns={"s":"http://www.sitemaps.org/schemas/sitemap/0.9"};locs=[e.text for e in ET.parse(os.path.join(SITE,"sitemap.xml")).getroot().findall("s:url/s:loc",ns)]
check("sitemap domain",all(u.startswith("https://ledgerwren.com/") and "www." not in u and "#" not in u for u in locs))
for p in ["/","/pricing.html","/grant-assistant.html"]:check("sitemap core "+p,"https://ledgerwren.com"+p in locs)
check("sitemap articles match",sorted(u for u in locs if "/articles/" in u and u.endswith(".html"))==sorted(f"https://ledgerwren.com/articles/{a['slug']}.html" for a in included))
check("sitemap index iff included",("https://ledgerwren.com/articles/" in locs)==bool(included))
robots=open(os.path.join(SITE,"robots.txt")).read();check("robots","Allow: /" in robots and "Sitemap: https://ledgerwren.com/sitemap.xml" in robots)
sn=open(os.path.join(SITE,"hash-map-snippet.html")).read()
check("hash 22 guarded",len(data["legacyHashMap"])==22 and all(f'"{k}"' in sn for k in data["legacyHashMap"]) and "ENABLED" in sn)
css=open(os.path.join(SITE,"assets/articles.css")).read()
check("responsive","@media(max-width:720px)" in css and "min-height:48px" in css and "max-width:760px" in css and "clamp(" in css and not re.search(r"body\{[^}]*width:\d+px",css))
print(f"{args.mode} as-of {args.as_of}: {sum(1 for _,ok in checks if ok)}/{len(checks)} passed; included={sorted(inc)}")
for f in fails:print("FAIL",f)
sys.exit(1 if fails else 0)
