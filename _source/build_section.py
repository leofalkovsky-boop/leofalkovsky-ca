#!/usr/bin/env python3
"""Builds a static, searchable content section of leofalkovsky.ca from markdown articles.

Usage: python3 _source/build_section.py <section-source-dir> <output-dir>
The section source dir holds section.py (CONFIG), articles/*.md and assets/ (calculator files).
Shared CSS and search script live in _source/shared/.
"""
import json, re, sys, html, math, shutil, runpy
from pathlib import Path
import markdown

ROOT = Path(__file__).parent
SITE = "https://leofalkovsky.ca"
SECTIONS = [("Reverse Mortgages", "reverse-mortgage"), ("Self-Employed", "self-employed")]


ICONS = {
    "home": "M10 20v-6h4v6h5v-8h3L12 3 2 12h3v8z",
    "trend": "M16 6l2.29 2.29-4.88 4.88-4-4L2 16.59 3.41 18l6-6 4 4 6.3-6.29L22 12V6z",
    "money": "M11.8 10.9c-2.27-.59-3-1.2-3-2.15 0-1.09 1.01-1.85 2.7-1.85 1.78 0 2.44.85 2.5 2.1h2.21c-.07-1.72-1.12-3.3-3.21-3.81V3h-3v2.16c-1.94.42-3.5 1.68-3.5 3.61 0 2.31 1.91 3.46 4.7 4.13 2.5.6 3 1.48 3 2.41 0 .69-.49 1.79-2.7 1.79-2.06 0-2.87-.92-2.98-2.1h-2.2c.12 2.19 1.76 3.42 3.68 3.83V21h3v-2.15c1.95-.37 3.5-1.5 3.5-3.55 0-2.84-2.43-3.81-4.7-4.4z",
    "hourglass": "M6 2v6h.01L6 8.01 10 12l-4 4 .01.01H6V22h12v-5.99h-.01L18 16l-4-4 4-3.99-.01-.01H18V2H6zm10 14.5V20H8v-3.5l4-4 4 4zm-4-5l-4-4V4h8v3.5l-4 4z",
    "bank": "M4 10v7h3v-7H4zm6 0v7h3v-7h-3zM2 22h19v-3H2v3zm14-12v7h3v-7h-3zm-4.5-9L2 6v2h19V6l-9.5-5z",
    "compare": "M9.01 14H2v2h7.01v3L13 15l-3.99-4v3zm5.98-1v-3H22V8h-7.01V5L11 9l3.99 4z",
    "doc": "M14 2H6c-1.1 0-1.99.9-1.99 2L4 20c0 1.1.89 2 1.99 2H18c1.1 0 2-.9 2-2V8l-6-6zm2 16H8v-2h8v2zm0-4H8v-2h8v2zm-3-5V3.5L18.5 9H13z",
    "work": "M20 6h-4V4c0-1.11-.89-2-2-2h-4c-1.11 0-2 .89-2 2v2H4c-1.11 0-1.99.89-1.99 2L2 19c0 1.11.89 2 2 2h16c1.11 0 2-.89 2-2V8c0-1.11-.89-2-2-2zm-6 0h-4V4h4v2z",
    "people": "M16 11c1.66 0 2.99-1.34 2.99-3S17.66 5 16 5c-1.66 0-3 1.34-3 3s1.34 3 3 3zm-8 0c1.66 0 2.99-1.34 2.99-3S9.66 5 8 5C6.34 5 5 6.34 5 8s1.34 3 3 3zm0 2c-2.33 0-7 1.17-7 3.5V19h14v-2.5c0-2.33-4.67-3.5-7-3.5zm8 0c-.29 0-.62.02-.97.05 1.16.84 1.97 1.97 1.97 3.45V19h6v-2.5c0-2.33-4.67-3.5-7-3.5z",
    "calc": "M19 3H5c-1.1 0-2 .9-2 2v14c0 1.1.9 2 2 2h14c1.1 0 2-.9 2-2V5c0-1.1-.9-2-2-2zm-5.97 4.06L14.09 6l1.41 1.41L16.91 6l1.06 1.06-1.41 1.41 1.41 1.41-1.06 1.06-1.41-1.4-1.41 1.41-1.06-1.06 1.41-1.41-1.41-1.42zM6.25 7.72h5v1.5h-5v-1.5zM11.5 16h-2v2H8v-2H6v-1.5h2v-2h1.5v2h2V16zm6.5 1.25h-5v-1.5h5v1.5zm0-2.5h-5v-1.5h5v1.5z",
}


def icon(name, cls="rm-ico"):
    return f'<span class="{cls}" aria-hidden="true"><svg viewBox="0 0 24 24"><path d="{ICONS.get(name, ICONS["doc"])}"/></svg></span>'


def esc(s):
    return html.escape(s, quote=True)


def slugify(s):
    return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")


def parse(path):
    m = re.match(r"^---\n(.*?)\n---\n(.*)$", path.read_text(), re.S)
    meta = {}
    for line in m.group(1).splitlines():
        k, v = line.split(":", 1)
        v = v.strip()
        if v.startswith('"') and v.endswith('"'):
            v = json.loads(v)
        meta[k.strip()] = v
    meta["order"] = int(meta["order"])
    meta["md"] = m.group(2).strip()
    return meta


def render_md(md_text):
    md = markdown.Markdown(extensions=["tables", "toc"], extension_configs={"toc": {"slugify": lambda v, sep: slugify(v)}})
    body = md.convert(md_text).replace('href="/', 'href="' + SITE + '/')
    body = body.replace("<table>", '<div class="table-wrap"><table>').replace("</table>", "</table></div>")
    return body, [(t["id"], t["name"]) for t in md.toc_tokens if t["level"] == 2]


def plain(md_text):
    t = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", md_text)
    t = re.sub(r"[*_#|>`]", " ", t)
    t = re.sub(r"-{3,}", " ", t)
    return re.sub(r"\s+", " ", t).strip()


def build(src, out):
    C = runpy.run_path(str(src / "section.py"))["CONFIG"]
    base_url = f"{SITE}/{C['path']}/"
    reviewed, reviewed_iso = C["reviewed"], C["reviewed_iso"]

    chrome = ROOT / "shared" / "site-chrome"
    site_head = (chrome / "head.html").read_text()
    site_nav = (chrome / "nav.html").read_text()
    site_footer = (chrome / "footer.html").read_text()
    hero_css = f"""<style>
  .rm-photo{{position:relative;overflow:hidden;background:#121417;color:#fff}}
  .rm-photo::before{{content:'';position:absolute;inset:-7%;z-index:0;
    background:linear-gradient(rgba(18,20,23,.20),rgba(18,20,23,.20)),
      linear-gradient(160deg,rgba(18,20,23,.38) 0%,rgba(18,20,23,.14) 45%,rgba(18,20,23,.42) 100%),
      linear-gradient(90deg,rgba(18,20,23,.25) 0%,rgba(255,255,255,0) 60%,rgba(18,20,23,.14) 100%),
      url('{C["hero_image"]}') {C["hero_pos"]}/cover no-repeat;
    animation:rmKenBurns 28s ease-in-out infinite alternate;filter:saturate(1.05) brightness(1.2)}}
  .rm-photo::after{{content:'';position:absolute;inset:0;z-index:0;background:linear-gradient(to right,rgba(18,20,23,.88) 0%,rgba(18,20,23,.72) 50%,rgba(18,20,23,.2) 90%)}}
  .rm-photo>.rm-wrap{{position:relative;z-index:1}}
  @keyframes rmKenBurns{{0%{{transform:scale(1.07) translate(1%,0)}}50%{{transform:scale(1.12) translate(-1%,-1%)}}100%{{transform:scale(1.06) translate(0,1%)}}}}
  @media (prefers-reduced-motion:reduce){{.rm-photo::before{{animation:none}}}}
</style>"""
    banner = '<div id="vip-banner" style="width:100%;line-height:0;"><img src="../images/2160x720.png" alt="Leo Falkovsky — Mortgage Broker &amp; Real Estate Agent | 8Twelve Mortgage | RE/MAX Hallmark Chay Realty" style="width:100%;height:auto;display:block;" loading="lazy" /></div>'
    disclaimer = f'<div class="rm-wrap rm-disclaimer"><p>{esc(C["disclaimer"])} Last reviewed {reviewed}.</p></div>'

    def page(title, description, canonical, body, extra_head="", scripts=""):
        return f"""<!DOCTYPE html>
<html lang="en-CA">
<head>
  <meta charset="UTF-8" /><meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>{esc(title)}</title>
  <meta name="description" content="{esc(description)}" />
  <link rel="canonical" href="{canonical}" />
  <meta property="og:title" content="{esc(title)}" />
  <meta property="og:description" content="{esc(description)}" />
  <meta property="og:url" content="{canonical}" />
  <meta property="og:type" content="article" />
  <meta property="og:image" content="https://leofalkovsky.ca/images/41-redmond.jpg" />
  <meta name="twitter:card" content="summary_large_image" />
{site_head}
{hero_css}
{extra_head}
</head>
<body>
{site_nav}
<main id="main" class="rm-page">
{body}
{disclaimer}
</main>
{banner}
{site_footer}
{scripts}
</body>
</html>
"""

    def search_box(i, ph):
        return f"""<form class="rm-search" action="index.html" method="get" role="search">
  <label class="rm-sr" for="{i}">Search the {esc(C['guide_name'])}</label>
  <input id="{i}" name="q" type="search" placeholder="{esc(ph)}" autocomplete="off">
  <button class="rm-btn" type="submit">Search</button>
</form>"""

    def cta(second_href, second_text):
        return f"""<aside class="rm-cta">
  <h2>{esc(C['cta_title'])}</h2>
  <p>{esc(C['cta_text'])}</p>
  <div class="rm-cta-btns"><a class="rm-btn" href="{SITE}/contact.html">Book a free mortgage review</a>
  <a class="rm-btn rm-btn-ghost" href="{second_href}">{esc(second_text)}</a></div>
</aside>"""

    arts = sorted((parse(p) for p in (src / "articles").glob("*.md")), key=lambda a: a["order"])
    if out.exists():
        shutil.rmtree(out)
    out.mkdir(parents=True)
    for f in ("rm.css", "rm-search.js"):
        shutil.copy(ROOT / "shared" / f, out / f)
    shutil.copy(src / "assets" / C["calc"]["js"], out / C["calc"]["js"])

    index = []
    for a in arts:
        a["body_html"], a["toc"] = render_md(a["md"])
        a["mins"] = max(2, math.ceil(len(plain(a["md"]).split()) / 220))
        index.append({"u": a["slug"] + ".html", "t": a["title"], "d": a["description"], "c": a["category"],
                      "h": [n for _, n in a["toc"]], "b": plain(a["md"]), "m": a["mins"]})
    index.append({"u": "calculator.html", "t": C["calc"]["title"], "d": C["calc"]["description"], "c": "Tools",
                  "h": [], "b": C["calc"]["keywords"], "m": 2})
    (out / "rm-index.js").write_text("window.RM_INDEX=" + json.dumps(index, ensure_ascii=False, separators=(",", ":")) + ";\n")

    article_cta = cta("calculator.html", C["calc_cta"])
    for a in arts:
        related = [b for b in arts if b["category"] == a["category"] and b is not a][:3]
        if len(related) < 3:
            related += [b for b in arts if b is not a and b not in related][: 3 - len(related)]
        toc_html = "".join(f'<li><a href="#{i}">{esc(n)}</a></li>' for i, n in a["toc"])
        rel_html = "".join(f'<li><a href="{b["slug"]}.html">{esc(b["title"])}</a></li>' for b in related)
        canonical = base_url + a["slug"] + ".html"
        schema = {"@context": "https://schema.org", "@type": "Article", "headline": a["title"],
                  "description": a["description"], "dateModified": reviewed_iso, "mainEntityOfPage": canonical,
                  "author": {"@type": "Person", "name": "Leo Falkovsky", "url": SITE + "/"},
                  "publisher": {"@type": "Organization", "name": "Leo Falkovsky, Mortgage Broker", "url": SITE + "/"}}
        crumbs = {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": "Home", "item": SITE + "/"},
            {"@type": "ListItem", "position": 2, "name": C["nav_label"], "item": base_url},
            {"@type": "ListItem", "position": 3, "name": a["title"], "item": canonical}]}
        head = ('<script type="application/ld+json">' + json.dumps(schema) + "</script>\n"
                '<script type="application/ld+json">' + json.dumps(crumbs) + "</script>")
        body = f"""<section class="rm-photo rm-band">
<div class="rm-wrap">
<nav class="rm-crumbs" aria-label="Breadcrumb"><a href="{SITE}/">Home</a> › <a href="index.html">{esc(C['nav_label'])}</a> › <span>{esc(a['category'])}</span></nav>
  <p class="rm-kicker">{icon(C['icons'].get(a['category'], 'doc'), 'rm-ico rm-ico-sm')}{esc(a['category'])}</p>
  <h1>{esc(a['title'])}</h1>
  <p class="rm-meta">By Leo Falkovsky, Mortgage Broker · {a['mins']} min read · Reviewed {reviewed}</p>
</div>
</section>
<div class="rm-wrap">
{search_box('q', 'Search the ' + C['guide_name'])}
<div class="rm-article-grid">
<article class="rm-article">
  <div class="rm-body">{a['body_html']}</div>
  {article_cta}
</article>
<aside class="rm-side">
  <div class="rm-side-box"><h2>On this page</h2><ol>{toc_html}</ol></div>
  <div class="rm-side-box"><h2>Related</h2><ul>{rel_html}</ul></div>
  <div class="rm-side-box rm-side-calc">{icon('calc')}<h2>Calculator</h2><p>{esc(C['calc_side'])}</p><a class="rm-btn rm-btn-sm" href="calculator.html">Open calculator</a></div>
</aside>
</div>
</div>"""
        (out / f"{a['slug']}.html").write_text(page(a["title"] + " | Leo Falkovsky", a["description"], canonical, body, head))

    # Hub
    sections = ""
    for cat in C["categories"]:
        items = [a for a in arts if a["category"] == cat]
        if not items:
            continue
        cards = "".join(
            f'<a class="rm-card" href="{a["slug"]}.html">{icon(C["icons"].get(cat, "doc"))}<h3>{esc(a["title"])}</h3><p>{esc(a["description"])}</p><span class="rm-card-meta">{a["mins"]} min read</span></a>'
            for a in items)
        sections += f'<section class="rm-cat" id="{slugify(cat)}"><h2>{icon(C["icons"].get(cat, "doc"), "rm-ico rm-ico-h")}{esc(cat)}</h2><div class="rm-cards">{cards}</div></section>'
    H = C["hub"]
    faq_html = "".join(f"<details><summary>{esc(q)}</summary><p>{esc(ans)}</p></details>" for q, ans in H["faqs"])
    faq_schema = {"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [
        {"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": ans}} for q, ans in H["faqs"]]}
    cat_links = "".join(f'<a href="#{slugify(c)}">{icon(C["icons"].get(c, "doc"), "rm-ico rm-ico-xs")}{esc(c)}</a>' for c in C["categories"])
    start = "".join(f'<li><a href="{h}">{esc(t)}</a></li>' for h, t in H["start"])
    hub = f"""<section class="rm-hero rm-photo">
  <div class="rm-wrap">
    <p class="rm-kicker">{esc(H['kicker'])}</p>
    <h1>{esc(H['h1'])}</h1>
    <p class="rm-lead">{esc(H['lead'].format(n=len(arts)))}</p>
    {search_box('rm-q', H['placeholder'])}
    <div id="rm-results" class="rm-results" aria-live="polite"></div>
  </div>
</section>
<div class="rm-wrap" id="rm-browse">
  <nav class="rm-chips" aria-label="Topics">{cat_links}<a href="calculator.html">{esc(C['calc_nav'])}</a></nav>
  <section class="rm-start">
    <div><h2>{esc(H['start_title'])}</h2><p>{esc(H['start_sub'])}</p></div>
    <ol>{start}</ol>
  </section>
  {sections}
  <section class="rm-faq"><h2>Quick answers</h2>{faq_html}</section>
  {article_cta}
</div>"""
    (out / "index.html").write_text(page(H["title"], H["description"], base_url, hub,
        '<script type="application/ld+json">' + json.dumps(faq_schema) + "</script>",
        '<script src="rm-index.js"></script><script src="rm-search.js"></script>'))

    # Calculator page
    calc_body = (src / "assets" / C["calc"]["body"]).read_text()
    m = re.match(r'\s*<p class="rm-kicker"[^>]*>(.*?)</p>\s*<h1[^>]*>(.*?)</h1>\s*<p[^>]*>(.*?)</p>(.*)$', calc_body, re.S)
    kick, h1, intro, rest = m.groups()
    calc = f"""<section class="rm-photo rm-band">
<div class="rm-wrap">
<nav class="rm-crumbs" aria-label="Breadcrumb"><a href="{SITE}/">Home</a> › <a href="index.html">{esc(C['nav_label'])}</a> › <span>Calculator</span></nav>
  <p class="rm-kicker">{icon('calc', 'rm-ico rm-ico-sm')}{kick}</p>
  <h1>{h1}</h1>
  <p class="rm-meta" style="max-width:760px">{intro}</p>
</div>
</section>
<div class="rm-wrap" style="padding-top:28px">
{rest}
{cta("index.html", "Read the guide")}
</div>"""
    (out / "calculator.html").write_text(page(C["calc"]["page_title"], C["calc"]["description"], base_url + "calculator.html",
                                              calc, "", f'<script src="{C["calc"]["js"]}"></script>'))

    urls = [base_url, base_url + "calculator.html"] + [base_url + a["slug"] + ".html" for a in arts]
    sm = "".join(f"  <url><loc>{u}</loc><lastmod>{reviewed_iso}</lastmod></url>\n" for u in urls)
    (ROOT / f"sitemap-{C['path']}.xml").write_text(
        '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' + sm + "</urlset>\n")
    print(f"{C['path']}: built {len(arts)} articles + hub + calculator into {out}")


if __name__ == "__main__":
    build(Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve())
