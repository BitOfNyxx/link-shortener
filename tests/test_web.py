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
