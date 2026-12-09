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

    nav_sections = "".join(
        f'<a href="{"index.html" if p == C["path"] else SITE + "/" + p + "/"}"{" aria-current=\"page\"" if p == C["path"] else ""}>{esc(n)}</a>'
        for n, p in SECTIONS)
    header = f"""<header class="rm-top">
  <div class="rm-wrap rm-top-in">
    <a class="rm-brand" href="{SITE}/">Leo Falkovsky<span>Mortgage Broker</span></a>
    <nav class="rm-nav" aria-label="Main">
      <a href="{SITE}/">Home</a>
      {nav_sections}
      <a href="calculator.html">{esc(C['calc_nav'])}</a>
      <a class="rm-btn rm-btn-sm" href="{SITE}/contact.html">Free Mortgage Review</a>
    </nav>
  </div>
</header>"""
    footer = f"""<footer class="rm-foot">
  <div class="rm-wrap">
    <div class="rm-foot-grid">
      <div>
        <strong>Leo Falkovsky</strong><br>Mortgage Broker, Barrie and the GTA<br>
        <a href="tel:+14163566968">(416) 356-6968</a> · <a href="mailto:leo@leofalkovsky.com">leo@leofalkovsky.com</a>
      </div>
      <div>
        <a href="{SITE}/">Home</a> · <a href="{SITE}/reverse-mortgage/">Reverse Mortgage Guide</a> · <a href="{SITE}/self-employed/">Self-Employed Guide</a> ·
        <a href="{SITE}/apply.html">Apply</a> · <a href="{SITE}/contact.html">Contact</a>
      </div>
    </div>
    <p class="rm-legal">Leo Falkovsky is a licensed Mortgage Broker in Ontario, regulated by FSRA. License #M09000003.
    Brokerage: 8Twelve Mortgage Corp. FSRA #13230 · 55 Renfrew Dr, Suite 201, Markham, ON L3R 8H3.</p>
    <p class="rm-legal">{esc(C['disclaimer'])} Last reviewed {reviewed}.</p>
  </div>
</footer>"""

    def page(title, description, canonical, body, extra_head="", scripts=""):
        return f"""<!DOCTYPE html>
<html lang="en-CA">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(title)}</title>
<meta name="description" content="{esc(description)}">
<link rel="canonical" href="{canonical}">
<meta property="og:type" content="article">
<meta property="og:title" content="{esc(title)}">
<meta property="og:description" content="{esc(description)}">
<meta property="og:url" content="{canonical}">
<meta name="twitter:card" content="summary">
<link rel="stylesheet" href="rm.css">
{extra_head}
</head>
<body>
<a class="rm-skip" href="#main">Skip to content</a>
{header}
<main id="main">
{body}
</main>
{footer}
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
        body = f"""<div class="rm-wrap">
<nav class="rm-crumbs" aria-label="Breadcrumb"><a href="{SITE}/">Home</a> › <a href="index.html">{esc(C['nav_label'])}</a> › <span>{esc(a['category'])}</span></nav>
{search_box('q', 'Search the ' + C['guide_name'])}
<div class="rm-article-grid">
<article class="rm-article">
  <p class="rm-kicker">{esc(a['category'])}</p>
  <h1>{esc(a['title'])}</h1>
  <p class="rm-meta">By Leo Falkovsky, Mortgage Broker · {a['mins']} min read · Reviewed {reviewed}</p>
  <div class="rm-body">{a['body_html']}</div>
  {article_cta}
</article>
<aside class="rm-side">
  <div class="rm-side-box"><h2>On this page</h2><ol>{toc_html}</ol></div>
  <div class="rm-side-box"><h2>Related</h2><ul>{rel_html}</ul></div>
  <div class="rm-side-box"><h2>Calculator</h2><p>{esc(C['calc_side'])}</p><a class="rm-btn rm-btn-sm" href="calculator.html">Open calculator</a></div>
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
            f'<a class="rm-card" href="{a["slug"]}.html"><h3>{esc(a["title"])}</h3><p>{esc(a["description"])}</p><span class="rm-card-meta">{a["mins"]} min read</span></a>'
            for a in items)
        sections += f'<section class="rm-cat" id="{slugify(cat)}"><h2>{esc(cat)}</h2><div class="rm-cards">{cards}</div></section>'
    H = C["hub"]
    faq_html = "".join(f"<details><summary>{esc(q)}</summary><p>{esc(ans)}</p></details>" for q, ans in H["faqs"])
    faq_schema = {"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [
        {"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": ans}} for q, ans in H["faqs"]]}
    cat_links = "".join(f'<a href="#{slugify(c)}">{esc(c)}</a>' for c in C["categories"])
    start = "".join(f'<li><a href="{h}">{esc(t)}</a></li>' for h, t in H["start"])
    hub = f"""<section class="rm-hero">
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
    calc = f"""<div class="rm-wrap">
<nav class="rm-crumbs" aria-label="Breadcrumb"><a href="{SITE}/">Home</a> › <a href="index.html">{esc(C['nav_label'])}</a> › <span>Calculator</span></nav>
{calc_body}
{cta("index.html", "Read the guide")}
</div>"""
    (out / "calculator.html").write_text(page(C["calc"]["page_title"], C["calc"]["description"], base_url + "calculator.html",
                                              calc, "", f'<script src="{C["calc"]["js"]}"></script>'))

    urls = [base_url, base_url + "calculator.html"] + [base_url + a["slug"] + ".html" for a in arts]
    sm = "".join(f"  <url><loc>{u}</loc><lastmod>{reviewed_iso}</lastmod></url>\n" for u in urls)
    (out / f"sitemap-{C['path']}.xml").write_text(
        '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' + sm + "</urlset>\n")
    print(f"{C['path']}: built {len(arts)} articles + hub + calculator into {out}")


if __name__ == "__main__":
    build(Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve())
