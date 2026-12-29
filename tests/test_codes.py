from link_shortener.codes import make_code


def test_code_is_six_characters():
    code = make_code()
    assert len(code) == 6
