# Task: read Shadow DOM in the crawler

Read AGENTS.md first and follow it.

## Problem
`benchmarks/crawl.py` saves `await page.content()`. Sites that render their body
inside web components (open shadow roots), such as msn.com, come back with 0
visible characters, so bouncer marks them empty even though a person sees a full
page. That inflates our junk numbers with crawler failures.

## Do
1. After the page settles, get HTML that includes **open** shadow roots. Prefer
   Chromium's `document.documentElement.getHTML({serializableShadowRoots: true,
   shadowRoots: [...all open roots, found recursively]})`; fall back to the plain
   `page.content()` if that throws. Closed roots can't be read: leave them.
2. Make sure `bouncer.text.visible_text` counts text inside the emitted
   `<template shadowrootmode="open">` content. If it doesn't, fix that in the
   crawler output (for example, flatten each template into its host) rather than
   changing `src/bouncer/`. If a core change is truly needed, stop and explain why
   instead of making it.
3. Record per page: `shadow_roots` (count), `len_light` (visible chars without
   shadow content) and `len` (with it). Add a line to `summary` that reports how
   many pages had `len_light == 0` but `len > 0` ("recovered from Shadow DOM").
4. Keep `run`, `summary` and `show` working on crawl files written before this
   change (fields may be missing).

## Files
`benchmarks/crawl.py` only (plus a CHANGELOG line).

## Check
- Write a tiny local HTML file with a custom element that attaches an open shadow
  root containing a paragraph, serve it with `python -m http.server`, run
  `python benchmarks/crawl.py run <list with that URL> --out /tmp/c` and confirm the
  paragraph text is in the saved HTML and `len > 0`.
- All checks in AGENTS.md.

## Done means
Diff limited to the file above, checks pass, and a short note on what you
verified and anything you couldn't.
