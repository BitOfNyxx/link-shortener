from link_shortener.web import app, make_link


def test_is_code_invalid():
    code = "/nope"

    test_client = app.test_client()
    response = test_client.get(code)
    assert response.status_code == 404


def test_is_code_valid():
    code = "/abc123"

    test_client = app.test_client()
    response = test_client.get(code)
    assert response.status_code == 302
    assert response.location == "https://boot.dev"


def test_new_code_given():
    new_code = make_link("https://rhea.dev")
    test_client = app.test_client()
    response = test_client.get("/" + new_code)
    assert response.status_code == 302
    assert response.location == "https://rhea.dev"


def test_new_code_post(monkeypatch):
    monkeypatch.setenv("API_KEY", "test123")
    long_link = "https://example.com"
    test_client = app.test_client()
    response = test_client.post(
        "/links", headers={"X-API-Key": "test123"}, data={"url": long_link}
    )
    assert response.status_code == 200
    assert len(response.text) == 6
    redirect_test = test_client.get(f"/{response.text}")
    assert redirect_test.status_code == 302
    assert redirect_test.location == "https://example.com"


def test_invalid_api_key_on_post(monkeypatch):
    monkeypatch.setenv("API_KEY", "test123")
    long_link = "https://example.com"
    test_client = app.test_client()
    response = test_client.post(
        "/links", headers={"X-API-Key": "wrong"}, data={"url": long_link}
    )
    assert response.status_code == 401
