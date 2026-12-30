import pytest

from link_shortener.web import app


def test_invalid_code(monkeypatch):
    code = "/nope"

    def fake_get_link(code):
        return None

    monkeypatch.setattr("link_shortener.web.get_link", fake_get_link)

    test_client = app.test_client()
    response = test_client.get(code)
    assert response.status_code == 404


def test_valid_code(monkeypatch):
    code = "/abc123"

    def fake_get_link(code):
        return "https://example.com"

    monkeypatch.setattr("link_shortener.web.get_link", fake_get_link)

    test_client = app.test_client()
    response = test_client.get(code)
    assert response.status_code == 302
    assert response.location == "https://example.com"


def test_create_link_in_db(monkeypatch):
    saved = {}

    def fake_get_link(code):
        return None

    def fake_save_link(code, long_link):
        saved[code] = long_link

    monkeypatch.setattr("link_shortener.web.get_link", fake_get_link)
    monkeypatch.setattr("link_shortener.web.save_link", fake_save_link)

    monkeypatch.setenv("API_KEY", "test123")
    long_link = "https://example.com"
    test_client = app.test_client()
    response = test_client.post(
        "/links", headers={"X-API-Key": "test123"}, data={"url": long_link}
    )

    assert saved[response.text] == long_link


def test_invalid_api_key_on_post(monkeypatch):
    monkeypatch.setenv("API_KEY", "test123")
    long_link = "https://example.com"
    test_client = app.test_client()
    response = test_client.post(
        "/links", headers={"X-API-Key": "wrong"}, data={"url": long_link}
    )
    assert response.status_code == 401


def use_fake_storage(monkeypatch):
    saved = {}

    def fake_save_link(code, long_link):
        saved[code] = long_link

    monkeypatch.setattr("link_shortener.web.get_link", saved.get)
    monkeypatch.setattr("link_shortener.web.save_link", fake_save_link)
    monkeypatch.setenv("API_KEY", "test123")
    return saved


def test_home_page():
    response = app.test_client().get("/")
    assert response.status_code == 200
    assert "personal link shortener" in response.text


@pytest.mark.parametrize("path", ["/favicon.ico", "/a'b", "/caf%C3%A9"])
def test_impossible_codes_are_not_looked_up(monkeypatch, path):
    def fail_if_called(code):
        raise AssertionError("The storage should not be used")

    monkeypatch.setattr("link_shortener.web.get_link", fail_if_called)
    assert app.test_client().get(path).status_code == 404


def test_form_creates_link(monkeypatch):
    saved = use_fake_storage(monkeypatch)
    response = app.test_client().post(
        "/new",
        data={"url": " https://example.com ", "key": "test123"},
        headers={"X-Forwarded-Proto": "https", "Host": "go.bitofnyxx.me"},
    )
    assert response.status_code == 200
    [(code, long_link)] = saved.items()
    assert long_link == "https://example.com"
    assert f"https://go.bitofnyxx.me/{code}" in response.text


@pytest.mark.parametrize("key", ["wrong", "", "caf\u00e9"])
def test_form_refuses_wrong_key(monkeypatch, key):
    saved = use_fake_storage(monkeypatch)
    response = app.test_client().post(
        "/new", data={"url": "https://example.com", "key": key}
    )
    assert response.status_code == 401
    assert saved == {}
    # The link is kept so it doesn't have to be typed again
    assert "https://example.com" in response.text


def test_empty_api_key_setting_lets_nobody_in(monkeypatch):
    saved = use_fake_storage(monkeypatch)
    monkeypatch.setenv("API_KEY", "")
    response = app.test_client().post(
        "/new", data={"url": "https://example.com", "key": ""}
    )
    assert response.status_code == 401
    assert saved == {}


@pytest.mark.parametrize(
    "bad_link",
    [
        "",
        "example.com",
        "javascript:alert(1)",
        "https://",
        "https://[oops",
        "https://example.com/" + "a" * 2048,
    ],
)
def test_bad_links_are_refused(monkeypatch, bad_link):
    saved = use_fake_storage(monkeypatch)
    test_client = app.test_client()
    form = test_client.post("/new", data={"url": bad_link, "key": "test123"})
    api = test_client.post(
        "/links", headers={"X-API-Key": "test123"}, data={"url": bad_link}
    )
    assert form.status_code == 400
    assert api.status_code == 400
    assert saved == {}


def test_html_in_a_link_is_escaped(monkeypatch):
    use_fake_storage(monkeypatch)
    response = app.test_client().post(
        "/new", data={"url": '"><script>alert(1)</script>', "key": "test123"}
    )
    assert "<script>alert" not in response.text


def test_security_headers():
    response = app.test_client().get("/new")
    assert "frame-ancestors 'none'" in response.headers["Content-Security-Policy"]
    assert response.headers["X-Content-Type-Options"] == "nosniff"
