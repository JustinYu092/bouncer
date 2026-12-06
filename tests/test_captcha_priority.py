from bouncer import check

LOGIN_WITH_RECAPTCHA = """<html><body><h1>Sign in</h1>
<form><input type="email" name="email"><input type="password" name="password">
<div class="g-recaptcha" data-sitekey="test"></div><button>Sign in</button></form>
<a href="/reset">Forgot password?</a></body></html>"""

BARE_WIDGET = """<html><body><h2>One moment</h2><p>Tick the box to continue.</p>
<form><div class="cf-turnstile" data-sitekey="test"></div><button>Go</button></form>
</body></html>"""


def test_login_form_with_captcha_widget_is_login_wall():
    v = check(LOGIN_WITH_RECAPTCHA, status_code=200)
    assert v.category == "login_wall"
    assert v.rule_id == "generic/login-form"


def test_bare_captcha_widget_is_captcha():
    v = check(BARE_WIDGET, status_code=200)
    assert v.category == "captcha"
    assert v.rule_id == "generic/captcha-widget"


def test_captcha_phrase_still_beats_login_form():
    page = LOGIN_WITH_RECAPTCHA.replace("<h1>Sign in</h1>", "<h1>Verify you are human</h1>")
    assert check(page, status_code=200).category == "captcha"
