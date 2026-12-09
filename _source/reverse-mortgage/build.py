#!/usr/bin/env python3
"""Builds the /reverse-mortgage/ section of leofalkovsky.ca from markdown articles."""
import json, re, sys, html, math, shutil
from pathlib import Path
import markdown

SRC = Path(__file__).parent
OUT = Path(sys.argv[1]) if len(sys.argv) > 1 else SRC / "out"
SITE = "https://leofalkovsky.ca"
BASE = SITE + "/reverse-mortgage/"
REVIEWED = "December 2026"
REVIEWED_ISO = "2026-12-08"

CATEGORIES = ["The Basics", "Using Your Equity", "Costs and Money", "Repayment and Estate",
              "Lenders and Products", "Compare Your Options", "Getting Started"]

def parse(path):
    text = path.read_text()
    m = re.match(r"^---\n(.*?)\n---\n(.*)$", text, re.S)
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

def slugify(s):
    return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")

def render_md(md_text):
    md = markdown.Markdown(extensions=["tables", "toc"], extension_configs={"toc": {"slugify": lambda v, sep: slugify(v)}})
    body = md.convert(md_text)
    body = body.replace('href="/', 'href="' + SITE + '/')
    body = body.replace("<table>", '<div class="table-wrap"><table>').replace("</table>", "</table></div>")
    toc = [(t["id"], t["name"]) for t in md.toc_tokens if t["level"] == 2]
    return body, toc

def plain(md_text):
    t = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", md_text)
    t = re.sub(r"[*_#|>`]", " ", t)
    t = re.sub(r"-{3,}", " ", t)
    return re.sub(r"\s+", " ", t).strip()

def esc(s):
    return html.escape(s, quote=True)

HEADER = """<header class="rm-top">
  <div class="rm-wrap rm-top-in">
    <a class="rm-brand" href="{site}/">Leo Falkovsky<span>Mortgage Broker</span></a>
    <nav class="rm-nav" aria-label="Main">
      <a href="{site}/">Home</a>
      <a href="index.html">Reverse Mortgages</a>
      <a href="calculator.html">Calculator</a>
      <a href="{site}/faq.html">FAQ</a>
      <a class="rm-btn rm-btn-sm" href="{site}/contact.html">Free Mortgage Review</a>
    </nav>
  </div>
</header>"""

FOOTER = """<footer class="rm-foot">
  <div class="rm-wrap">
    <div class="rm-foot-grid">
      <div>
        <strong>Leo Falkovsky</strong><br>Mortgage Broker, Barrie and the GTA<br>
        <a href="tel:+14163566968">(416) 356-6968</a> · <a href="mailto:leo@leofalkovsky.com">leo@leofalkovsky.com</a>
      </div>
      <div>
        <a href="{site}/">Home</a> · <a href="index.html">Reverse Mortgage Guide</a> · <a href="calculator.html">Calculator</a> ·
        <a href="{site}/apply.html">Apply</a> · <a href="{site}/contact.html">Contact</a>
      </div>
    </div>
    <p class="rm-legal">Leo Falkovsky is a licensed Mortgage Broker in Ontario, regulated by FSRA. License #M09000003.
    Brokerage: 8Twelve Mortgage Corp. FSRA #13230 · 55 Renfrew Dr, Suite 201, Markham, ON L3R 8H3.</p>
    <p class="rm-legal">The information in this guide is general education, not financial, legal or tax advice. Reverse mortgage products, rates, fees and lending areas change and vary by lender; all loans are subject to lender approval. Confirm current terms with the lender and get independent legal advice before signing. Last reviewed {reviewed}.</p>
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
{HEADER.format(site=SITE)}
<main id="main">
{body}
</main>
{FOOTER.format(site=SITE, reviewed=REVIEWED)}
{scripts}
</body>
</html>
"""

SEARCH_BOX = """<form class="rm-search" action="index.html" method="get" role="search">
  <label class="rm-sr" for="{id}">Search the reverse mortgage guide</label>
  <input id="{id}" name="q" type="search" placeholder="{ph}" autocomplete="off">
  <button class="rm-btn" type="submit">Search</button>
</form>"""

CTA = f"""<aside class="rm-cta">
  <h2>See your real numbers</h2>
  <p>I'll compare every reverse mortgage lender that serves your address, side by side, plus alternatives like a HELOC or downsizing. No cost, no pressure.</p>
  <div class="rm-cta-btns"><a class="rm-btn" href="{SITE}/contact.html">Book a free mortgage review</a>
  <a class="rm-btn rm-btn-ghost" href="calculator.html">Try the calculator</a></div>
</aside>"""

def build():
    arts = sorted((parse(p) for p in (SRC / "articles").glob("*.md")), key=lambda a: a["order"])
    if OUT.exists():
        shutil.rmtree(OUT)
    OUT.mkdir(parents=True)
    shutil.copy(SRC / "assets/rm.css", OUT / "rm.css")
    shutil.copy(SRC / "assets/rm-search.js", OUT / "rm-search.js")
    shutil.copy(SRC / "assets/rm-calc.js", OUT / "rm-calc.js")

    index = []
    for a in arts:
        body_html, toc = render_md(a["md"])
        words = len(plain(a["md"]).split())
        a["mins"] = max(2, math.ceil(words / 220))
        a["toc"] = toc
        a["body_html"] = body_html
        index.append({
            "u": a["slug"] + ".html", "t": a["title"], "d": a["description"], "c": a["category"],
            "h": [n for _, n in toc], "b": plain(a["md"]), "m": a["mins"],
        })
    index.append({"u": "calculator.html", "t": "Reverse Mortgage Calculator: Estimate How Much You Could Borrow",
                  "d": "Estimate your reverse mortgage amount by age and home value, and see how the balance and your remaining equity could change over time.",
                  "c": "Tools", "h": ["Estimate", "Projection"],
                  "b": "calculator estimate borrow how much age home value existing mortgage interest rate growth equity balance projection over time",
                  "m": 2})
    (OUT / "rm-index.js").write_text("window.RM_INDEX=" + json.dumps(index, ensure_ascii=False, separators=(",", ":")) + ";\n")

    for a in arts:
        related = [b for b in arts if b["category"] == a["category"] and b is not a][:3]
        if len(related) < 3:
            related += [b for b in arts if b is not a and b not in related][: 3 - len(related)]
        toc_html = "".join(f'<li><a href="#{i}">{esc(n)}</a></li>' for i, n in a["toc"])
        rel_html = "".join(f'<li><a href="{b["slug"]}.html">{esc(b["title"])}</a></li>' for b in related)
        canonical = BASE + a["slug"] + ".html"
        schema = {
            "@context": "https://schema.org", "@type": "Article", "headline": a["title"],
            "description": a["description"], "dateModified": REVIEWED_ISO, "mainEntityOfPage": canonical,
            "author": {"@type": "Person", "name": "Leo Falkovsky", "url": SITE + "/"},
            "publisher": {"@type": "Organization", "name": "Leo Falkovsky, Mortgage Broker", "url": SITE + "/"},
        }
        crumbs = {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": "Home", "item": SITE + "/"},
            {"@type": "ListItem", "position": 2, "name": "Reverse Mortgages", "item": BASE},
            {"@type": "ListItem", "position": 3, "name": a["title"], "item": canonical}]}
        head = ('<script type="application/ld+json">' + json.dumps(schema) + "</script>\n"
                '<script type="application/ld+json">' + json.dumps(crumbs) + "</script>")
        body = f"""<div class="rm-wrap">
<nav class="rm-crumbs" aria-label="Breadcrumb"><a href="{SITE}/">Home</a> › <a href="index.html">Reverse Mortgages</a> › <span>{esc(a['category'])}</span></nav>
{SEARCH_BOX.format(id='q', ph='Search the reverse mortgage guide')}
<div class="rm-article-grid">
<article class="rm-article">
  <p class="rm-kicker">{esc(a['category'])}</p>
  <h1>{esc(a['title'])}</h1>
  <p class="rm-meta">By Leo Falkovsky, Mortgage Broker · {a['mins']} min read · Reviewed {REVIEWED}</p>
  <div class="rm-body">{a['body_html']}</div>
  {CTA}
</article>
<aside class="rm-side">
  <div class="rm-side-box"><h2>On this page</h2><ol>{toc_html}</ol></div>
  <div class="rm-side-box"><h2>Related</h2><ul>{rel_html}</ul></div>
  <div class="rm-side-box"><h2>Calculator</h2><p>Estimate how much you could borrow and how it changes over time.</p><a class="rm-btn rm-btn-sm" href="calculator.html">Open calculator</a></div>
</aside>
</div>
</div>"""
        (OUT / f"{a['slug']}.html").write_text(page(a["title"] + " | Leo Falkovsky", a["description"], canonical, body, head))

    # Hub page
    sections = ""
    for cat in CATEGORIES:
        items = [a for a in arts if a["category"] == cat]
        if not items:
            continue
        cards = "".join(
            f'<a class="rm-card" href="{a["slug"]}.html"><h3>{esc(a["title"])}</h3><p>{esc(a["description"])}</p><span class="rm-card-meta">{a["mins"]} min read</span></a>'
            for a in items)
        sections += f'<section class="rm-cat" id="{slugify(cat)}"><h2>{esc(cat)}</h2><div class="rm-cards">{cards}</div></section>'
    faqs = [
        ("Who can get a reverse mortgage in Canada?", "Homeowners aged 55 or older (everyone on title) who live in the home as their principal residence and have enough equity. Income isn't the main test."),
        ("How much can I borrow?", "Usually up to 55% of your home's appraised value. The exact amount depends mostly on the youngest borrower's age, plus the home's value, type and location."),
        ("Do I have to make monthly payments?", "No. Interest is added to the loan balance. You still pay property taxes and insurance and keep the home in good repair."),
        ("Can I lose my home?", "You keep ownership and can't be forced to leave because the balance grows. The loan is repaid when you sell, move out permanently, the last borrower passes away, or if you default on basic obligations."),
        ("Will my children inherit debt?", "With the major Canadian lenders, as long as you've met your obligations, the amount owed won't exceed the home's fair market value when it's sold."),
        ("Is reverse mortgage money taxable?", "No. It's a loan, not income, so it isn't taxed and doesn't affect OAS or GIS."),
    ]
    faq_html = "".join(f"<details><summary>{esc(q)}</summary><p>{esc(ans)}</p></details>" for q, ans in faqs)
    faq_schema = {"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [
        {"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": ans}} for q, ans in faqs]}
    cat_links = "".join(f'<a href="#{slugify(c)}">{esc(c)}</a>' for c in CATEGORIES)
    hub = f"""<section class="rm-hero">
  <div class="rm-wrap">
    <p class="rm-kicker">Reverse Mortgage Guide for Canadians 55+</p>
    <h1>Reverse mortgages, explained in plain English</h1>
    <p class="rm-lead">{len(arts)} articles covering how reverse mortgages work, what they cost, how they affect your estate, and how Canada's lenders compare, written by a licensed Ontario mortgage broker.</p>
    {SEARCH_BOX.format(id='rm-q', ph='Try "OAS", "heirs", "CHIP", "HELOC" or "how much"')}
    <div id="rm-results" class="rm-results" aria-live="polite"></div>
  </div>
</section>
<div class="rm-wrap" id="rm-browse">
  <nav class="rm-chips" aria-label="Topics">{cat_links}<a href="calculator.html">Calculator</a></nav>
  <section class="rm-start">
    <div><h2>New to reverse mortgages?</h2><p>Start with these four, in order.</p></div>
    <ol><li><a href="what-is-a-reverse-mortgage.html">What is a reverse mortgage?</a></li>
    <li><a href="ways-to-use-a-reverse-mortgage.html">15 ways Canadians use a reverse mortgage</a></li>
    <li><a href="pros-and-cons.html">The honest pros and cons</a></li>
    <li><a href="calculator.html">Estimate your numbers</a></li></ol>
  </section>
  {sections}
  <section class="rm-faq"><h2>Quick answers</h2>{faq_html}</section>
  {CTA}
</div>"""
    head = '<script type="application/ld+json">' + json.dumps(faq_schema) + "</script>"
    scripts = '<script src="rm-index.js"></script><script src="rm-search.js"></script>'
    (OUT / "index.html").write_text(page("Reverse Mortgages in Canada: The Complete Guide | Leo Falkovsky",
        "Everything Canadian homeowners 55+ need to know about reverse mortgages: how they work, costs, eligibility, taxes, estates and lenders compared. Searchable guide by a licensed Ontario mortgage broker.",
        BASE, hub, head, scripts))

    # Calculator page
    calc = (SRC / "assets/calculator-body.html").read_text()
    calc = f"""<div class="rm-wrap">
<nav class="rm-crumbs" aria-label="Breadcrumb"><a href="{SITE}/">Home</a> › <a href="index.html">Reverse Mortgages</a> › <span>Calculator</span></nav>
{calc}
{CTA.replace('<a class="rm-btn rm-btn-ghost" href="calculator.html">Try the calculator</a>','<a class="rm-btn rm-btn-ghost" href="index.html">Read the guide</a>')}
</div>"""
    (OUT / "calculator.html").write_text(page("Reverse Mortgage Calculator (Canada) | Leo Falkovsky",
        "Estimate how much you could borrow with a reverse mortgage in Canada, and see how the balance and your remaining home equity could change over 5 to 20 years.",
        BASE + "calculator.html", calc, "", '<script src="rm-calc.js"></script>'))

    # Sitemap snippet
    urls = [BASE, BASE + "calculator.html"] + [BASE + a["slug"] + ".html" for a in arts]
    sm = "".join(f"  <url><loc>{u}</loc><lastmod>{REVIEWED_ISO}</lastmod></url>\n" for u in urls)
    (OUT / "sitemap-reverse-mortgage.xml").write_text(
        '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' + sm + "</urlset>\n")
    print(f"Built {len(arts)} articles + hub + calculator into {OUT}")

if __name__ == "__main__":
    build()
