import secrets
import string

CHARACTERS = string.ascii_letters + string.digits


def make_code():
    link_code = ""
    for _ in range(6):
        char = secrets.choice(CHARACTERS)
        link_code += char
    return link_code
