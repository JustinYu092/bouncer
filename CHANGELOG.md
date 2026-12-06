# Changelog

## [Unreleased]

- `generic/captcha-widget` caps pages at 300 visible characters, so real pages with a CAPTCHA on a contact, search or payment form pass.
- `benchmarks/urls/intl7-5k.txt` (EC, VE, UY, BO, PY, CR, DO, GT, GH, TZ, DZ, TN) and `intl8-5k.txt` (SK, HR, RS, BG, LT, LV, EE, BD, LK, JO, QA, KW): 10,320 more homepages.
- `benchmarks/urls/intl9-4k.txt` (SI, BA, MK, AL, MD, GE, AM, AZ, UZ, MN, KH, NP, LB, OM) and `intl10-3k.txt` (ET, UG, RW, ZM, ZW, MZ, AO, CM, CI, SN, NI, HN, SV, PA, JM, TT): 7,740 more homepages.

## [0.2.5] - 2026-12-06

- 21 new labeled samples in the corpus, with the rules they needed.
- AGENTS.md, worktree setup scripts and `tasks/` briefs for running several coding agents in parallel (for example in Orca).
- Windows: the async adapter test no longer trips its own no-network guard, and the pre-commit hook prefers `.venv` Python and skips the Store `python3` stub.
- A sign-in form with a reCAPTCHA, hCaptcha or Turnstile widget is `login_wall`, not `captcha`; a bare widget page is still `captcha` (`generic/captcha-widget`).
- `generic/captcha-widget` matches only a visible reCAPTCHA checkbox, not the invisible badge or v3 field that ordinary pages carry; `generic/captcha` adds "confirm that you are a real user".
- Capped rules no longer read `<style>` bodies, and a new `skip_scripts` rule option (set on soft-404, rate-limit, login-wall and captcha-widget) keeps script strings from blocking ordinary pages.
- Login redirects also count `login.`/`sso.`/`auth.`/`signin.` hosts, `#/login` routes and Vietnamese, Turkish and Polish login paths; new `generic/store-password` rule; `site-closed` and `login-wall` gain "this school is offline" and "sign up to continue".
- Short pages that only load Cloudflare Turnstile are no longer blocked as challenges; new `generic/geo-restricted` rule for "IP address is not within the scope of our services" pages.
- `generic/login-form` recognizes sign-in forms in Polish, Czech, Russian, Turkish, Vietnamese, Indonesian, Italian, Dutch, Thai and Arabic.
- `benchmarks/crawl.py` saves open Shadow DOM content (msn.com-style web components no longer look empty) and records `shadow_roots`, `len_light` and `len`; `summary` counts pages recovered from Shadow DOM.
- `benchmarks/urls/global-10k.txt`: 8,943 worldwide CrUX homepages not in earlier lists.
- Removed four adult sites the older CrUX URL lists still had (caught by the current filter).
- `benchmarks/urls/intl-5k.txt`: 5,005 homepages popular in KR, JP, DE, FR, GB, BR, IN and ID; `make_url_list.py` retries a flaky first checkout from the CrUX clone.
- `benchmarks/urls/intl2-6k.txt`: 6,020 homepages popular in ES, IT, MX, RU, TR, VN, TH and PL.
- `benchmarks/urls/intl3-5k.txt` (AR, CL, CO, PE, NG, ZA, EG, SA, AE) and `intl4-6k.txt` (PH, MY, PK, UA, RO, CZ, NL, SE, AU): 11,180 more homepages.
- `benchmarks/urls/intl5-5k.txt` (TW, HK, SG, NZ, IL, GR, PT, HU, KZ) and `intl6-5k.txt` (BE, AT, CH, DK, NO, FI, IE, KE, MA): 10,320 more homepages.
- `generic/js-required` drops the Create React App `<noscript>` line, which stays on pages after they render.
- `generic/cloudflare-markers` counts `cf-browser-verification` only as an element id or class, not as a string in a site's own script.
- `generic/captcha` adds human-check wording in French, Spanish, Slovak, Czech and Russian plus two English variants, and skips script bodies.

## [0.2.4] - 2026-12-05

- 36 new labeled samples in the corpus, with the rules they needed.
- `benchmarks/crawl.py` and the "Collect pages" workflow: visit a URL list with headless Chromium in GitHub Actions (no API key, robots.txt honoured, adult pages dropped) and check every page. "Review collected pages" re-checks a past crawl with the current rules.
- `make_url_list.py` samples CrUX lists per country (`--country us ca`) from zakird/crux-top-lists.
- New rules from a 10,000-site US/Canada crawl: Incapsula/F5 "403 - Forbidden" variants, VPN and Shopify geo blocks, "We couldn't verify your browser", coming-soon and under-construction placeholders, IIS directory listings, WebLogic default pages, maintenance pages, short error and expired-session pages, redirect countdowns, and browser-deprecated titles.
- 22 samples from that crawl.
- Chinese hosting-panel default pages ("站点创建成功") count as `empty`; "An unexpected error occurred. Please refresh the page" counts as `http_error`.
- Login redirects also recognise `iniciar-sesion`, `anmelden` and `connexion` paths.
- 14 more real samples from a 140-site run.

## [0.2.3] - 2026-12-05

- 20 new labeled samples in the corpus, with the rules they needed.
- Unbounded vendor markers stop at 15,000 visible characters (`UNBOUNDED_MAX`). allegro.pl served a full listings page with a DataDome overlay at the end and was blocked as `captcha`; it now passes.
- New rules from a second 500-site Firecrawl run: short sign-in-only pages (password field plus forgot-password link, several languages), "example.com is for sale" titles, nginx/Apache default pages, Shopee's Portuguese puzzle check, and Spanish IP-blacklist notices.

## [0.2.2] - 2026-12-05

- 27 new labeled samples in the corpus, with the rules they needed.
- Landing on a sign-in page after a redirect (`/login`, `/Account/Login`, `/v3/signin`, `login.microsoftonline.com`, ...) is `login_wall` when the page is short. Asking for a login page directly still passes.
- A page title an adapter puts back no longer counts as page text, so a Firecrawl result with a title and no content is `empty`.
- New rules from a 510-site Firecrawl run: BytePlus and Spanish reCAPTCHA security checks, ShieldSquare CAPTCHA, law-enforcement domain seizures, Namecheap parked pages, bare "Index of /" listings, Google "That's an error." pages, "Something went wrong. Wait a moment and try again", and "If you are not automatically redirected" stubs.
- 20 new real samples in the corpus.
- Unambiguous block markers match at any page length. A rule with `unbounded: true` skips `max_length` and must not set one. Cloudflare's challenge `orchestrate` script under `/cdn-cgi/challenge-platform/` (the `scripts/jsd` beacon and rendered Turnstile widgets on ordinary pages do not match), and a title element whose whole text is `Just a moment...` or `Attention Required! | Cloudflare`, now block a challenge page after filler pushes it past the old caps. The same flag covers DataDome's `captcha-delivery.com` host, PerimeterX's `px-captcha` markup, and Akamai's `errors.edgesuite.net` block page. A long page that only mentions those vendors, or that uses "Just a moment..." in a sentence, still passes.
- httpx and requests adapters: `bouncer.adapters.httpx.check_response` and `bouncer.adapters.requests.check_response`. One call passes the status code, response headers, the URL you asked for and the final URL after redirects into `check()`. Sync and async httpx share one response type. Both clients are optional extras; pass the response object you already have.
- `@guard` awaits async tools and checks the value they return. `@guard` and `@guard(...)` both work, and the wrapped signature is preserved.
- `@guard(structured=True)` checks Firecrawl-style documents and search-hit lists (opt-in; other non-string results pass through unchanged by default). `content_getter=` extracts text from a custom shape (`None` skips the check).
- URL detection also looks past the first positional argument and at other keyword arguments.

## [0.2.1] - 2026-12-04

- 22 new labeled samples in the corpus, with the rules they needed.
- The secrets history scan skips GitHub's synthetic pull-request merge commit (`Merge <sha> into <sha>`). That commit is not on the branch; `actions/checkout` fetches it during pull_request runs and records the account that opened the PR.
- Short English access-denied and bot-block pages are blocked. A page whose only text is "Access to this page has been denied." used to pass as `WARN empty (0.60)`: that wording is not the substring "access denied", and the emptiness score sits under the default 0.7 threshold. `generic/access-denied` now matches those short English wordings (and the same kind of "you have been blocked" / "request has been blocked" walls) without flagging a longer page that only quotes them.

## [0.2.0] - 2026-12-04

- MCP server (`bouncer-mcp`): `check_content`, `check_file`, `list_rules`; one-line setup with `claude mcp add`
- Claude plugin now starts the MCP server too; skills install with `npx skills add JustinYu092/bouncer`
- Benchmark runner: rejects garbled API keys, never logs the key, saves `summary.txt`; Windows one-click script
- README "Get started" section

## [0.1.0] - 2026-12-04

First release.

- `check()` with status-code, YAML-rule, app-shell and empty-page detectors; 17 built-in rules
- `@guard` decorator, Firecrawl and Tavily adapters, `bouncer report` cost summary
- Hidden elements (`display:none`, `hidden`) no longer count as visible text
- Benchmarks: hand-labeled corpus, real pages from other open-source projects (22/22 block pages caught, 0/131 real pages blocked), and a random CrUX URL sample for `run_urls.py`
- Claude plugin with two skills
