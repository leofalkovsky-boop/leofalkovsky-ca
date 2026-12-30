# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Commands

```bash
# Preview the static HTML site locally (fixes file:// navigation issues)
python3 -m http.server 8080
# → open http://localhost:8080

# Next.js development server
npm run dev       # http://localhost:3000

# Build Next.js for production (static export → out/)
npm run build

# Lint
npm run lint
```

## Architecture: Two Coexisting Site Layers

This repo has **two parallel site implementations** serving `leofalkovsky.ca` via GitHub Pages:

### 1. Static HTML (canonical, deployed)
The live site is pure HTML/CSS/JS. These files are served directly by GitHub Pages:
- Root pages: `index.html`, `about.html`, `apply.html`, `barrie.html`, `calculators.html`, `contact.html`, etc.
- Blog posts: `blog/index.html` + individual `blog/*.html` files
- Webinars: `webinars/index.html` + individual `webinar/*.html` files
- Shared styles: `css/style.css` — single stylesheet for the entire HTML site
- Shared JS: `js/main.js`

HTML pages use relative paths for CSS/JS (`css/style.css`, not `/css/style.css`), except blog posts which use `../css/style.css`.

### 2. Next.js 15 App Router (in-development layer)
The `app/` directory contains a Next.js rebuild of the site that is **not yet deployed**. It uses:
- `next.config.ts` with `output: 'export'` (static export mode — no server-side runtime)
- `components/Nav.tsx` and `components/Footer.tsx` as shared layout components
- `app/layout.tsx` references `/css/style.css` and `/js/main.js` from `public/` — these are copies of the HTML site's CSS/JS
- `content/posts/*.mdoc` — Markdoc source files for blog posts, read by `app/blog/page.tsx` using `gray-matter`

### Blog: Two Parallel Systems
Each blog post exists in both forms:
- `blog/<slug>.html` — the live version, self-contained with inline `<style>` overrides and gate modal JS
- `content/posts/<slug>.mdoc` — the Next.js/Keystatic source (frontmatter + Markdoc content)

When editing blog content, **update both files** to keep them in sync.

### Lead Magnet Gate
Several blog posts and `blog/index.html` include a gate modal for "The Smart Buy Playbook (2026 Edition)". When the user submits their email, a 2-second delay fires then redirects to `https://breakingbank.media/signup/` in a new tab. The gate is implemented as inline HTML + JS in each `.html` file (no shared component — copy the pattern from any existing gated post).

### Keystatic CMS
`keystatic.config.ts` defines a GitHub-backed CMS for `content/posts/`. It is configured for the `leofalkovsky-boop/leofalkovsky-ca` repo with branch prefix `content/`. The CMS is only accessible when the Next.js dev server is running (not available on the static HTML site).

## Deployment

The site deploys to GitHub Pages at `leofalkovsky.ca` via:
- Remote: `https://github.com/leofalkovsky-boop/leofalkovsky-ca`
- `CNAME` file contains `leofalkovsky.ca`
- Push `main` branch → GitHub Pages serves the repo root automatically
- HTTPS certificate from GitHub may take up to 24h after domain change; enable "Enforce HTTPS" at `github.com/leofalkovsky-boop/leofalkovsky-ca/settings/pages`

To deploy changes: `git add <files> && git commit -m "..." && git push origin main`

## Guide sections: `reverse-mortgage/` and `self-employed/`

Two searchable guide sections (hub with client-side search, articles, a calculator), linked from the Resources menu. Their HTML is **generated**, so don't hand-edit it:

- Source: `_source/<section>/articles/*.md` (front matter: slug, title, description, category, order), `_source/<section>/section.py` (hub copy, FAQs, categories), `_source/<section>/assets/` (calculator).
- Shared: `_source/shared/rm.css` and `rm-search.js`, plus `_source/shared/site-chrome/` (head, nav and footer copied from the live site). If the site nav or footer changes, update `site-chrome/` and rebuild.
- Build: `python3 _source/build_section.py _source/<section> <section>` (needs the `markdown` package). It also writes `_source/sitemap-<section>.xml`; add any new URLs to `sitemap.xml`.

## Russian section (`ru/`)

Leo is a Russian-speaking broker, and the site has a Russian section for Russian-speaking clients in Ontario:
- `ru/index.html`: Russian landing page (services, "Переезд в Онтарио" newcomers section with foreign-buyer rules, articles, contact form).
- `ru/blog/<slug>.html`: Russian translations of English posts, using the **same slug** as `blog/<slug>.html`.
- Each Russian page has `lang="ru"`, a canonical tag and `hreflang` ru/en/x-default links. The English twin of every translated page must carry the matching `hreflang` links and a "Читать на русском →" link at the top of its `.post-body`. Keep both sides in sync when adding or removing a translation.
- All Russian pages use absolute paths (`/css/style.css`, `/js/main.js`, `/images/...`). The Russian nav and footer are simplified and translated.
- Russian forms use `data-sending`, `data-retry`, `data-error` and `data-conn-error` attributes, which `js/main.js` reads for Russian wording, plus a hidden `language` field so leads show the language. The cookie banner in `main.js` switches to Russian when `<html lang="ru">`.
- Every footer has a `.footer-lang` line ("English & Russian spoken · Говорю по-русски") linking to `/ru/`. New pages should copy it.
- Russian pages use Leo's brand theme (dark blue #0c2336, ice blue #b9cdd8, slate #45606f, cool grey #f0f3f4, Lato + Playfair Display) via `ru/ru-brand.css`, loaded after `/css/style.css`. Their footers add a Google-review band and a Paycheque to Abundance community band.
- `ru/kursy/<slug>.html`: branded Russian landing pages for Leo's six free My Strategy Hub mini-courses (Rental Cash Damming, Smith Manoeuvre, Reverse Mortgage, First-Time Buyer, HELOC RateLock, RESP vs Rental). Course links keep his partner code (`SQF_PARTNER=Leonid_Falkovsky`); Smith Manoeuvre uses leofalkovsky.smithman.ca.
- Add new Russian URLs to `sitemap.xml` under the "Russian section" comment.
- Leo reviews all Russian copy before it goes live. Keep the newcomers section's legal facts (federal foreign buyer ban, Ontario 25% NRST) dated and current.
- IndexNow: the key file `800a6bd5d7aaeabe3ba335d416bbc3cf.txt` sits at the repo root (used by Yandex and Bing). After new pages go live, notify `https://yandex.com/indexnow?url=<url>&key=800a6bd5d7aaeabe3ba335d416bbc3cf`.

## Ukrainian, Polish and Hebrew sections (`uk/`, `pl/`, `he/`)

Leo also speaks Ukrainian, Polish and Hebrew. Each has a home page (`uk/index.html`, `pl/index.html`, `he/index.html`) with the same structure and brand theme as `/ru/` (it reuses `ru/ru-brand.css` and the `/ru/` page styles). `he/` is right-to-left (`<html dir="rtl">`, with RTL overrides inline); wrap phone numbers in `dir="ltr"`.
- All five home pages (`/`, `/ru/`, `/uk/`, `/pl/`, `/he/`) carry the full set of `hreflang` alternates. Keep them in sync if a language is added.
- These pages link to English articles for now. If a post is translated, add it under `<lang>/blog/<slug>.html` and pair it with `hreflang` like the Russian posts.
- `js/main.js` picks cookie-banner and bottom-nav wording by `<html lang>` (ru, uk, pl, he). Forms use the same `data-*` wording attributes and a hidden `language` field.
- The `.footer-lang` line on English pages reads "English, Russian, Ukrainian, Polish & Hebrew spoken" with links to each section.
- Leo reviews all copy in each language before it goes live.

## Brand colours (Leo, 2026-12-29: dark blue and ice blue, matching leofalkovskyrealestate.ca)

Dark blue #0c2336 (dark bands, footer, photo fades; Leo chose this over near-black), #1d4766 (second blue in gradients), ice blue #b9cdd8 (main buttons with dark text, rules, accents on dark), near-black #17191c (headings and text on white), slate #45606f (links and small labels on white; ice blue is too pale to read there), pale ice #dbe6ec, cool greys #f0f3f4 / #e1e7ea / #d0d8dc. The CSS variables in `css/style.css` keep their old names (`--navy`, `--gold`, `--cream`). Illustrations for the site are in `images/deep-blue/` (`images/onyx/` is the near-black set); the originals stay in `images/brand/` and `images/email/` because emails already sent link to them.
