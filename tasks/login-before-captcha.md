# Task: label login forms with a CAPTCHA widget as login_wall

Read AGENTS.md first and follow it.

## Problem
`generic/captcha` (confidence 0.9) matches the markup markers `g-recaptcha`,
`h-captcha` and `cf-turnstile`. Many ordinary sign-in pages embed one of those
widgets next to the password field, so a page that is really a login wall is
reported as `captcha`. In the 10k North America crawl this happened on dozens of
pages (theloop.rogers.com, id.atlassian.com, app.shiftkey.com login pages and
similar). Both are junk, but the category should be `login_wall`.

## Do
1. Split the three widget markers out of `generic/captcha.yaml` into their own
   rule (for example `generic/captcha-widget.yaml`) with confidence **below**
   `generic/login-form` (0.85), so a page that matches the login form rule wins.
   Keep the phrase markers ("verify you are human", ...) in `generic/captcha`.
2. Make sure a real challenge page that only has a widget (no password field)
   is still `captcha`. The corpus already has such samples; run eval to confirm.
3. Add two short, scrubbed samples to `corpus/bad/`: a sign-in form with a
   `g-recaptcha` div (expect `login_wall`) and a bare widget challenge page
   (expect `captcha`). Write them yourself; do not copy a real site's markup.
4. Add a test in `tests/` for the priority.

## Files
`src/bouncer/rules/generic/captcha.yaml`, a new `captcha-widget.yaml`,
`tests/test_rules*.py` or a new test file, `corpus/` (two samples + labels),
CHANGELOG line. Do not edit `core.py` or other rules.

## Done means
All checks in AGENTS.md pass with 0 false positives, and the corpus categories
are all right.
