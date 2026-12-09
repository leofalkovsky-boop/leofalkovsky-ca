# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Repository

This is the `leofalkovsky-ca` repository, which appears to be a personal website project (leofalkovsky.ca). The repository is currently empty — no framework, build tooling, or source files have been committed yet.

**Update this file** once the project stack is chosen and initial code is committed, covering: build/dev/test commands, project architecture, and any conventions to follow.

## Reverse mortgage section

`reverse-mortgage/` is a self-contained static section (hub with client-side search, 22 articles, calculator) meant to live at leofalkovsky.ca/reverse-mortgage/. It is generated from `_source/reverse-mortgage/`: edit the markdown in `articles/` or the files in `assets/`, then run `python3 _source/reverse-mortgage/build.py reverse-mortgage` (needs the `markdown` package). Merge `reverse-mortgage/sitemap-reverse-mortgage.xml` into the main sitemap.
