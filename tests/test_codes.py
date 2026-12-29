from link_shortener.codes import make_code
from link_shortener.web import app, make_link


def test_code_is_six_characters():
    code = make_code()
    assert len(code) == 6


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
