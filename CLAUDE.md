# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Repository

This is the `leofalkovsky-ca` repository, which appears to be a personal website project (leofalkovsky.ca). The repository is currently empty — no framework, build tooling, or source files have been committed yet.

**Update this file** once the project stack is chosen and initial code is committed, covering: build/dev/test commands, project architecture, and any conventions to follow.

## Content sections (reverse mortgage, self-employed)

`reverse-mortgage/` and `self-employed/` are self-contained static sections (hub page with client-side search, articles, a calculator) meant to live at leofalkovsky.ca/reverse-mortgage/ and leofalkovsky.ca/self-employed/. They are generated, so don't hand-edit the HTML:

- Source: `_source/<section>/articles/*.md` (front matter: slug, title, description, category, order), `_source/<section>/section.py` (hub copy, FAQs, categories), `_source/<section>/assets/` (calculator), and `_source/shared/` (CSS and search script used by both).
- Build: `python3 _source/build_section.py _source/<section> <section>` (needs the `markdown` package).
- Each build writes `sitemap-<section>.xml`; merge it into the main sitemap.
