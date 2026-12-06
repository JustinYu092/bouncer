# Thin but real pages flagged as js_shell

Measurement for `tasks/thin-pages.md`. No rules changed. Reproduce with
`python benchmarks/thin_pages.py crawl/ --sample 50 --seed 1 --labels docs/thin-pages.md`.

## Data

The `na-10k.txt` crawl from the "Collect pages" workflow, 2026-12-05. No single run
holds all 20 shards: run 47568005442 finished 18 shards (0 and 4 failed) and run
47568972188 redid shards 0 and 4. Both were downloaded into `crawl/` (not committed)
and read together, so every shard is counted once. Pages were re-checked with the
current rules, as `crawl.py summary` does.

## Counts

| | pages |
|---|---:|
| fetched | 8,961 |
| marked `js_shell` | 284 (3.2%) |
| `shell/script-heavy` | 196 |
| `generic/js-required` | 86 |
| `generic/unsupported-browser` | 2 |

All 284 are withheld from the LLM (confidence 0.8 to 0.9, threshold 0.7).

`shell/script-heavy` pages, by visible characters:

| visible chars | pages |
|---|---:|
| 0 | 51 |
| 1 to 49 | 28 |
| 50 to 99 | 44 |
| 100 to 199 | 73 |

Median 69 visible characters, median 1 link. 45 have `<main>`/`<article>`, 58 end on a
path other than `/`, 22 end on another host. Content-looking words in the visible text:
phone-like number 5, `menu` 7, `contact` 11, price 0; 17 pages have at least one.

## 50 random js_shell pages

Sample: `--sample 50 --seed 1` over all 284 `js_shell` pages (36 script-heavy, 13
js-required, 1 unsupported-browser). Read by hand from the visible-text preview and title.

- **thin but real**: the visible text is the site's own content, however short (what
  the place is, how to reach it, what it offers). Withholding it is a false positive.
- **empty shell**: nothing a reader could use: blank or loading, a login or role
  chooser, an error or outage, a language splash, or nav chrome with the body not
  rendered. Withholding it is right, even where another category would fit better.

| # | URL | label | reason |
|---|---|---|---|
| 1 | https://ccv-cvc.ca/ | empty shell | language splash, two links |
| 2 | https://applybasistx.schoolmint.com/ | empty shell | login form (js-required) |
| 3 | https://jdindustrial.com/ | empty shell | only a skip link rendered; 62 links in markup, no text |
| 4 | https://canadaconservation.ca/ | empty shell | bilingual language splash with a tagline (borderline) |
| 5 | https://www.chron.com/ | empty shell | client challenge page (js-required) |
| 6 | https://verify.mysgi.ca/ | empty shell | not-found page (js-required) |
| 7 | https://word.cloud.microsoft/ | empty shell | blank |
| 8 | https://registercard.us/ | empty shell | card-number entry portal, nav only |
| 9 | https://gmas.harvard.edu/ | empty shell | SSO sign-in (js-required) |
| 10 | https://boisestatecanvas.instructure.com/ | empty shell | login chooser |
| 11 | https://www.bedbathandbeyond.com/ | empty shell | request error, store not rendered |
| 12 | https://americas.bwh.hkclients.com/ | empty shell | SSO button only |
| 13 | https://sd63.onlinelearningbc.com/ | empty shell | ADFS sign-in (js-required) |
| 14 | https://timeguessr.com/ | thin but real | game home: lists modes and a contact address |
| 15 | http://www.thecrookeduncle.com/ | thin but real | bar and grill: phone, menu download, holding note |
| 16 | https://use1.brightpearlapp.com/ | empty shell | login form |
| 17 | https://learning.amplify.com/ | empty shell | login page, only footer rendered |
| 18 | https://hcr.healthlinkbc.ca/ | empty shell | loading / CSS error |
| 19 | https://brighton.illuminatehc.com/ | empty shell | staff/student role chooser |
| 20 | https://ocps.instructure.com/ | empty shell | login chooser |
| 21 | https://app-na2.hubspot.com/ | empty shell | login form (js-required) |
| 22 | https://alaskamls.mysolidearth.com/ | empty shell | blank |
| 23 | https://altavista.appfolio.com/ | empty shell | login form (js-required) |
| 24 | https://www.statcan.gc.ca/ | empty shell | blank in this capture |
| 25 | https://a16z.com/ | empty shell | tagline and footer only, body not rendered |
| 26 | https://restaurantlavilla.ca/ | thin but real | pizzeria: menu, contact, phone, online ordering |
| 27 | https://graph.org/ | empty shell | editor app chrome |
| 28 | https://swissport.moduurn.com/ | empty shell | service unavailable (js-required) |
| 29 | https://www.playhugelottos.com/ | empty shell | loading |
| 30 | https://h5-events.shorttv.live/ | empty shell | untranslated template keys |
| 31 | https://tracking.speedx.io/ | empty shell | nav only, tracking widget not rendered |
| 32 | https://zone52-student.renaissance-go.com/ | empty shell | error / session page |
| 33 | https://healthgateway.gov.bc.ca/ | empty shell | blank (js-required) |
| 34 | https://pgcps.instructure.com/ | empty shell | ADFS sign-in (js-required) |
| 35 | https://healthcare.meetelise.com/ | empty shell | login / sign-up buttons only |
| 36 | https://gwms.hyundaicdn.com/ | empty shell | blank |
| 37 | https://web.flock.com/ | empty shell | unsupported-browser page |
| 38 | https://mibc-fr-02.mailinblack.com/ | empty shell | blank |
| 39 | https://sonia.stmu.ca/ | empty shell | student portal login |
| 40 | https://brake-masters.shop-ware.com/ | empty shell | sign-in form (js-required) |
| 41 | https://etazo.tangosoftware.com/ | empty shell | sign-in chooser |
| 42 | https://mtroyal-accommodate.symplicity.com/ | empty shell | user-type chooser |
| 43 | https://candidates.makipeople.com/ | empty shell | blank |
| 44 | https://pay.proximityparking.com/ | empty shell | parking payment entry form |
| 45 | https://www.enma.lol/ | empty shell | blank video page |
| 46 | https://www.flexso.org/ | empty shell | login / register landing |
| 47 | https://extsa.qtcm.com/ | empty shell | blank, loading title |
| 48 | https://mychart.slhs.org/ | empty shell | redirect stub |
| 49 | https://mb34.atrieveerp.com/ | empty shell | blank |
| 50 | https://www.doubao.com/ | empty shell | region-restriction page |

Result: **3 thin but real, 47 empty shell** (6%; with 50 pages the 95% interval is
roughly 1% to 17%). All three are `shell/script-heavy` with 97 to 157 visible characters.

### Beyond the sample

To size the problem better, the 17 script-heavy pages with any content word were also
read. 6 look thin but real (the three above, two small grocery stores and a sushi
restaurant), 11 do not (login and self-service portals, an error page, a cruise line's
outage page with its phone number, nav-only pages, a game loader). No thin but real page
turned up without a content word, so a fair estimate is **about 6 to 10 of the 196
script-heavy pages (3 to 5%)**, nearly all small local businesses with 90 to 190
characters. The js-required and unsupported-browser rules had no thin but real page in
the sample.

## How well simple signals separate them

On the 50 labeled pages (3 real, 47 shells). "Real caught" is how many thin but real
pages a signal would pick out; "shells let through" is how many empty shells it would
also pick out, which would then reach the LLM.

| signal | real caught | shells let through | precision |
|---|---:|---:|---:|
| visible >= 50 | 3/3 | 30/47 | 9% |
| visible >= 100 | 2/3 | 21/47 | 9% |
| links >= 3 | 3/3 | 16/47 | 16% |
| links >= 5 | 2/3 | 10/47 | 17% |
| `<main>`/`<article>` | 0/3 | 14/47 | 0% |
| any content word | 3/3 | 3/47 | 50% |
| phone or price | 2/3 | 0/47 | 100% |
| visible >= 50 and links >= 3 | 3/3 | 14/47 | 18% |
| visible >= 50 and content word | 3/3 | 3/47 | 50% |
| links >= 3 and content word | 3/3 | 3/47 | 50% |

What this says:

- **Length alone does not separate them.** The real pages sit at 97 to 157 characters,
  but so do most login choosers and error pages (73 script-heavy pages are 100 to 199).
- **Links and `<main>`/`<article>` are noise.** Login portals and nav-only pages have as
  many links as the real pages; `<main>` shows up mostly on sign-in forms.
- **A phone-like number is the cleanest single signal.** In the sample it picks two of
  three real pages and no shell. Over all 196 script-heavy pages it fires on 5: four
  real (two restaurants, a sushi place, a grocery store) and one outage page.
- `menu` / `contact` words are weaker: they also hit portals ("Collapse Menu",
  "Contact Us | Log Out") and error pages ("contact the system admin").
- Side finding: close to half the script-heavy hits (16 of 36 in the sample) are really login pages or errors. The
  verdict is right (withhold) but the category is `js_shell` because no login or error
  rule matched first. Not in scope here.

Corpus coverage: only `bad/spa-shell.html` (0 visible characters) exercises
`shell/script-heavy`, and there is no good page near the 200-character line.

## Options

**A. Leave the rule as it is.** Cost: about 6 to 10 tiny real pages per 9,000 fetched
(0.1%) are withheld. They carry little text (a name, a phone number, "order online"),
so the loss to an LLM is small. No risk of letting shells through. Still worth adding a
good near-miss sample so a future change is measured.

**B. Narrow exemption: a phone-like number and at least 80 visible characters means
not a shell.** Over this crawl it would unflag 5 pages: 4 thin but real, 1 outage page
(a miss, which then passes because it is over the 50-character emptiness line). Small,
easy to explain, and the four it saves are exactly the restaurant-type case from the
brief. Weak spots: phone regex is North-American shaped; an error page that prints a
support number slips through; it saves about two thirds of the real pages found (the game
home and the store with only nav words stay flagged). Needs a good sample (restaurant
type) and a bad one (outage page with a phone number) in the corpus.

**C. Soften the 100 to 199 band to a warning (confidence under 0.7).** Unflags all 73
pages in that band from blocking, which saves every thin but real page found, but also
lets through some 60+ login choosers, error and nav-only pages unless other rules catch
them first. Fewer false positives, many more misses.

## Recommendation

**B**, if anything changes, together with the two corpus samples it needs. It turns the
clearest false positives (local businesses showing a phone number) into passes at a
cost of about one miss per 9,000 pages, and it is narrow enough to check against the
corpus and the external benchmarks with `--max-fp 0`. If the maintainer would rather
not trade any miss, **A** is reasonable: the measured false-positive rate is about 0.1%
of fetched pages and the pages lost are very thin. **C** is not recommended. Separately,
login-portal pages landing in `js_shell` may deserve their own task.
