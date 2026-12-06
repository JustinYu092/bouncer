import json
from pathlib import Path

import pytest

import bouncer
from bouncer import RuleError, check, parse_rule


def test_clean_text_passes():
    v = check(
        "A normal paragraph about gardening, soil, water and the light tomatoes need to grow well."
    )
    assert v.ok and not v.flagged and v.category is None
    assert str(v) == "OK"


def test_empty_is_blocked():
    v = check("   ")
    assert not v.ok and v.category == "empty"


def test_none_content_is_empty():
    assert check(None).category == "empty"


def test_short_text_is_reported_but_not_blocked_by_default():
    v = check("Too short.")
    assert v.flagged and v.category == "empty"
    assert v.ok  # confidence 0.6 is below the default threshold of 0.7


def test_status_codes():
    assert check("x" * 100, status_code=429).category == "rate_limited"
    assert check("x" * 100, status_code=403).category == "blocked"
    assert check("x" * 100, status_code=404).category == "not_found"
    assert check("x" * 100, status_code=503).category == "http_error"
    assert check("x" * 100, status_code=200).ok


def test_cf_mitigated_header():
    v = check("x" * 100, headers={"CF-Mitigated": "challenge"})
    assert v.category == "blocked"


def test_warn_mode_never_blocks():
    v = check("", mode="warn")
    assert v.ok and v.flagged and v.category == "empty"


def test_bad_mode():
    with pytest.raises(ValueError):
        check("x", mode="nope")


def test_specific_rule_beats_empty():
    html = '<html><body><script src="https://ct.captcha-delivery.com/c.js"></script></body></html>'
    v = check(html)
    assert v.category == "captcha" and v.rule_id == "generic/datadome"
    assert any(f.category == "empty" for f in v.findings)


def test_off_site_redirect_warns_but_does_not_block():
    from bouncer.detectors.redirect import site

    assert site("https://shop.example.co.uk/a") == "example.co.uk"
    assert site("https://www.example.com/") == "example.com"
    text = "A real store page with plenty of products and descriptions to read. " * 10
    v = check(
        text, url="https://manga.example/", final_url="https://www.bigstore.example.com/deals"
    )
    assert v.ok and v.flagged and v.category == "redirected"
    same = check(text, url="http://example.com/", final_url="https://www.example.com/home")
    assert not same.flagged


def test_cjk_access_denied():
    assert check("ERROR GREEからのｱｸｾｽでないため､ ｱｸｾｽできません｡").category == "blocked"
    assert check("접근이 거부되었습니다. 관리자에게 문의하세요.").category == "blocked"


def test_access_denied_sentence_with_a_line_break_is_blocked():
    v = check("Access to this page\nhas been denied.")
    assert not v.ok and v.category == "blocked" and v.rule_id == "generic/access-denied"


def test_kasada_style_sentence_blocks_instead_of_empty_warning():
    # No status code. Emptiness still notices the page is short, but the
    # access-denied rule is what blocks it.
    v = check("Access to this page has been denied.")
    assert not v.ok
    assert v.category == "blocked"
    assert v.rule_id == "generic/access-denied"
    assert v.confidence >= 0.7
    assert any(f.category == "empty" and f.confidence < 0.7 for f in v.findings)


@pytest.mark.parametrize(
    "text",
    [
        "Access to this website has been denied.",
        "Access to this page was denied.",
        "Access to the requested resource has been denied.",
        "You have been denied access to this page.",
        "You've been denied access.",
        "Your access to this site has been limited.",
        "You have been blocked.",
        "Your request has been blocked.",
        "This request was blocked.",
        "Pardon Our Interruption",
        "The requested URL was rejected. Please consult with your administrator.",
    ],
)
def test_short_english_bot_block_pages(text):
    v = check(text)
    assert not v.ok and v.category == "blocked" and v.rule_id == "generic/access-denied"


@pytest.mark.parametrize(
    "text",
    [
        "The motion has been denied. The court hears the revised filing on Monday morning.",
        "You have been booked on the 9:40 tour. Meet at the west gate with your ticket.",
        "Access to the reading room is open on weekdays. Bags stay at the desk.",
        "Your access code has been sent. The gallery request was approved.",
        "Too short.",
    ],
)
def test_short_legitimate_pages_are_not_blocked(text):
    assert check(text).ok


def test_long_article_quoting_block_sentence_is_not_blocked():
    text = (
        "Operators sometimes see access to this page has been denied. "
        "The notes also mention that you have been blocked and that your request has been blocked. "
    ) * 6
    v = check(text)
    assert len(text) > 300
    assert v.ok and not v.flagged


def test_hidden_elements_do_not_count_as_visible_text():
    from bouncer.text import visible_text

    html = (
        '<html><body><p>Shown</p><div style="display: none">'
        + "x" * 5000
        + '<input type="hidden" value="1"><span>still hidden</span></div>'
        "<div hidden>also hidden</div><p>Shown again</p></body></html>"
    )
    text, _ = visible_text(html)
    assert text == "Shown Shown again"


def test_long_page_mentioning_captcha_is_not_blocked():
    text = (
        "This article explains how CAPTCHA works and why sites ask you to verify you are human. "
        * 20
    )
    assert check(text).ok


def test_site_rule_only_applies_to_its_site():
    text = "Join LinkedIn to see the full profile. Already a member? Sign in."
    assert check(text, url="https://www.linkedin.com/in/x").category == "login_wall"
    assert check(text, url="https://example.com/").ok


def test_custom_rules():
    rule = parse_rule(
        {
            "id": "custom/maintenance",
            "category": "http_error",
            "max_length": 300,
            "match": {"any": [{"contains": "down for maintenance"}]},
        }
    )
    v = check("We are down for maintenance. Back soon, thanks for your patience!", rules=[rule])
    assert not v.ok and v.rule_id == "custom/maintenance"


def test_unbounded_marker_ignores_length_and_a_cap_still_applies():
    strong = parse_rule(
        {
            "id": "custom/strong",
            "category": "blocked",
            "unbounded": True,
            "match": {"any": [{"contains": "cf-chl"}]},
        }
    )
    assert strong.unbounded and strong.max_length is None
    padded = "cf-chl-widget " + ("ordinary sentence about the market. " * 400)
    assert not check(padded, rules=[strong]).ok
    assert check("ordinary sentence about the market. " * 400, rules=[strong]).ok

    capped = parse_rule(
        {
            "id": "custom/capped",
            "category": "blocked",
            "unbounded": False,
            "max_length": 40,
            "match": {"any": [{"contains": "cf-chl"}]},
        }
    )
    assert check(padded, rules=[capped]).ok
    assert not check("cf-chl-widget", rules=[capped]).ok


def test_capped_rules_ignore_style_bodies():
    rule = parse_rule(
        {
            "id": "custom/forgot",
            "category": "login_wall",
            "max_length": 400,
            "match": {"all": [{"contains": "password"}, {"contains": "forgot"}]},
        }
    )
    css = "<style>input[type=password]{border:0}.forgot_password a{color:#666}</style>"
    assert check(
        f"<html><head>{css}</head><body><p>Our menu and opening hours.</p></body></html>",
        rules=[rule],
    ).ok
    form = "<form><input type=password> <a href=/r>Forgot password?</a></form>"
    assert not check(f"<html><body>{form}</body></html>", rules=[rule]).ok


def test_skip_scripts_ignores_script_bodies_only_when_set():
    data = {
        "id": "custom/404",
        "category": "not_found",
        "max_length": 300,
        "match": {"any": [{"contains": "page not found"}]},
    }
    text = "Roll one number each day and see where it lands on the daily leaderboard."
    page = f'<html><body><p>{text}</p><script>t={{"404":"Page not found"}}</script></body></html>'
    first = check(page, rules=[parse_rule(data)])
    assert not first.ok and first.rule_id == "custom/404"
    skipping = parse_rule({**data, "skip_scripts": True})
    assert skipping.skip_scripts
    assert check(page, rules=[skipping]).ok
    assert not check("<html><body><h1>Page not found</h1></body></html>", rules=[skipping]).ok


def test_skip_scripts_is_not_for_unbounded_rules():
    with pytest.raises(RuleError):
        parse_rule(
            {
                "id": "custom/bad",
                "category": "blocked",
                "unbounded": True,
                "skip_scripts": True,
                "match": {"any": [{"contains": "cf-chl"}]},
            }
        )
    with pytest.raises(RuleError):
        parse_rule(
            {
                "id": "custom/bad",
                "category": "blocked",
                "skip_scripts": "yes",
                "match": {"any": [{"contains": "x"}]},
            }
        )


def test_structural_markers_are_unbounded():
    rules = {r.id: r for r in bouncer.load_rules()}
    for rule_id in (
        "generic/cloudflare-markers",
        "generic/datadome",
        "generic/perimeterx-markers",
        "generic/akamai-edgesuite",
    ):
        assert rules[rule_id].unbounded
        assert rules[rule_id].max_length is None
    # The English phrase stays length-capped; only the widget id is unbounded.
    assert rules["generic/perimeterx"].max_length == 600
    assert not rules["generic/perimeterx"].unbounded


def test_padded_cloudflare_samples_are_blocked_and_prose_is_not():
    from bouncer.detectors import Response

    root = Path(__file__).resolve().parents[1]
    long_page = (root / "corpus/bad/cloudflare-padded.html").read_text(encoding="utf-8")
    short_page = (root / "corpus/bad/cloudflare-cf-chl.html").read_text(encoding="utf-8")
    prose = (root / "corpus/good/article-quotes-just-a-moment.md").read_text(encoding="utf-8")
    turnstile = (root / "corpus/good/long-page-with-turnstile.html").read_text(encoding="utf-8")

    assert Response(long_page, None, None, {}).visible_len > 8000
    long_hit = check(long_page)
    assert not long_hit.ok and long_hit.rule_id == "generic/cloudflare-markers"

    short = Response(short_page, None, None, {})
    assert 600 < short.visible_len < 8000
    assert "<title" not in short_page.lower()
    assert "cf_chl_opt" not in short_page.lower()
    short_hit = check(short_page)
    assert not short_hit.ok and short_hit.rule_id == "generic/cloudflare-markers"

    assert "/cdn-cgi/challenge-platform/scripts/jsd/main.js" in turnstile
    assert check(prose).ok
    assert check(turnstile).ok
    # A title that only mentions the phrase is not the challenge title.
    mentioned = turnstile.replace(
        "Why the interstitial says Just a moment...",
        "Just a moment... please read this guide",
        1,
    )
    assert "<title>Just a moment... please read this guide</title>" in mentioned
    assert check(mentioned).ok

    exact = (
        '<html><head><title lang="en">Just a moment...</title></head><body>'
        + ("notes from the neighbourhood guide. " * 400)
        + "</body></html>"
    )
    assert Response(exact, None, None, {}).visible_len > 8000
    assert check(exact).rule_id == "generic/cloudflare-markers"
    # A one-character ellipsis is not the challenge title.
    other = exact.replace("Just a moment...", "Just a moment\u2026", 1)
    assert check(other).ok


@pytest.mark.parametrize(
    "bad",
    [
        {"id": "x", "category": "nope", "match": {"any": [{"contains": "a"}]}},
        {"id": "x", "category": "blocked", "match": {}},
        {"id": "x", "category": "blocked", "match": {"any": [{"regex": "("}]}},
        {"id": "x", "category": "blocked", "match": {"any": [{"startswith": "a"}]}},
        {"category": "blocked", "match": {"any": [{"contains": "a"}]}},
        {
            "id": "x",
            "category": "blocked",
            "unbounded": "yes",
            "match": {"any": [{"contains": "a"}]},
        },
        {
            "id": "x",
            "category": "blocked",
            "unbounded": True,
            "max_length": 20,
            "match": {"any": [{"contains": "a"}]},
        },
    ],
)
def test_invalid_rules_raise(bad):
    with pytest.raises(RuleError):
        parse_rule(bad)


def test_builtin_rules_load_and_have_unique_ids():
    rules = bouncer.load_rules()
    assert len(rules) >= 10
    assert len({r.id for r in rules}) == len(rules)
    # site-specific rules are tried first
    first_generic = next(i for i, r in enumerate(rules) if not r.site_specific)
    assert all(not r.site_specific for r in rules[first_generic:])


def test_logging_writes_metadata_only(tmp_path):
    log = tmp_path / "b.jsonl"
    bouncer.configure(str(log))
    try:
        check("secret page body " * 10, url="https://example.com/a", source="test")
        check("", url="https://example.com/b", source="test")
    finally:
        bouncer.configure(None)
    rows = [json.loads(line) for line in log.read_text().splitlines()]
    assert len(rows) == 2
    assert rows[1]["category"] == "empty" and rows[1]["domain"] == "example.com"
    assert "secret" not in log.read_text()


@pytest.mark.parametrize(
    "extra",
    [
        # Rendered Turnstile widget on an ordinary form.
        '<form><input type="hidden" name="cf-turnstile-response"'
        ' id="cf-chl-widget-a1b2c_response"></form>',
        # Cloudflare bot-management beacon, h/b/ variant.
        "<script>a.src='/cdn-cgi/challenge-platform/h/b/scripts/jsd/13c98df4ef2d/main.js'</script>",
        "<script>a.src='/cdn-cgi/challenge-platform/scripts/jsd/main.js'</script>",
    ],
)
def test_long_page_with_ordinary_cloudflare_markup_is_not_blocked(extra):
    article = "<p>" + "A long, ordinary article about city budgets and transit. " * 60 + "</p>"
    assert check(f"<html><body>{article}{extra}</body></html>").ok


def test_unbounded_marker_stops_on_very_long_pages():
    from bouncer.rules import UNBOUNDED_MAX

    marker = '<img src="https://static.captcha-delivery.com/captcha/logo.png">'
    short = "<html><body><p>" + "x " * 600 + "</p>" + marker + "</body></html>"
    long = "<html><body><p>" + "word " * (UNBOUNDED_MAX // 4) + "</p>" + marker + "</body></html>"
    assert check(short).category == "captcha"
    assert check(long).ok
