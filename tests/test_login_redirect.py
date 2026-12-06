import pytest

from bouncer import check
from bouncer.adapters.firecrawl import check_document

SIGNIN = "Sign in\n\nEmail or phone\n\nForgot email?\n\nNext\n\nCreate account"


def test_redirect_to_signin_is_login_wall():
    v = check(
        SIGNIN,
        url="https://docs.example.com/",
        final_url="https://accounts.example.com/v3/signin/identifier",
    )
    assert not v.ok and v.category == "login_wall"


def test_microsoft_login_host():
    v = check(
        SIGNIN, url="https://lms.example.ca/", final_url="https://login.microsoftonline.com/x/saml2"
    )
    assert v.category == "login_wall"


def test_asking_for_login_page_is_fine():
    v = check(
        SIGNIN * 3,
        url="https://app.example.com/login",
        final_url="https://app.example.com/login?next=/",
    )
    assert v.ok


def test_no_redirect_no_login_finding():
    v = check(SIGNIN * 3, url="https://app.example.com/login")
    assert v.ok


def test_long_page_through_login_url_passes():
    v = check(
        "Real article text. " * 200,
        url="https://news.example.com/",
        final_url="https://news.example.com/login-done/article",
    )
    assert v.ok


def test_word_inside_path_is_not_login():
    v = check(
        "Blog post about plugins and logging. " * 5,
        url="https://example.com/",
        final_url="https://example.com/blog/plugins-catalog",
    )
    assert v.ok


def test_title_only_markdown_is_empty():
    v = check_document(
        {"markdown": "", "metadata": {"title": "Stream TV", "sourceURL": "https://a.example/"}}
    )
    assert not v.ok and v.category == "empty"


def test_login_word_boundaries():
    from bouncer.detectors.login import _is_login

    for u in (
        "https://a.example/designing",
        "https://a.example/blogin/x",
        "https://a.example/catalogon",
    ):
        assert not _is_login(u), u
    for u in (
        "https://a.example/login",
        "https://a.example/Account/Login",
        "https://a.example/logon/LogonPoint/tmindex.html",
        "https://a.example/en_us/login-wall",
        "https://a.example/signin.html",
        "https://a.example/v3/signin/identifier",
    ):
        assert _is_login(u), u


@pytest.mark.parametrize(
    "final",
    [
        "https://login.example.com/?returnURL=https%3a%2f%2fmail.example.com%2f",
        "https://sso.example.edu/",
        "https://auth.example.com/realms/x/protocol/openid-connect/auth?client_id=app",
        "https://app.example.com/#/login",
        "https://portal.example.com/#!/access/login",
        "https://his.example.vn/web_his/dangnhap",
        "https://b2b.example.com.tr/Giris",
        "https://app.example.pl/logowanie",
    ],
)
def test_more_sign_in_destinations(final):
    v = check(SIGNIN, url="https://www.example.com/", final_url=final)
    assert v.category == "login_wall" and v.rule_id == "login/redirect"


@pytest.mark.parametrize(
    "final",
    [
        "https://www.example.com/designing",
        "https://www.example.com/#/catalog",
        "https://authors.example.com/",
        "https://www.example.com/blog/girisim",
    ],
)
def test_lookalike_destinations_are_not_sign_in(final):
    v = check("Real article text. " * 20, url="https://www.example.com/", final_url=final)
    assert v.ok
