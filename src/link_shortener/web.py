from flask import Flask, abort, redirect, request

from link_shortener.codes import make_code

app = Flask(__name__)

LINKS = {"abc123": "https://boot.dev", "banana": "https://google.com"}


@app.route("/")
def hello_world():
    return "<p>Hello, Worlds!</p>"


@app.route("/<code>")
def show_full_url(code):
    if code not in LINKS:
        abort(404)
    full_url = LINKS[code]
    return redirect(full_url)


def make_link(long_link):
    new_code = make_code()
    while new_code in LINKS:
        new_code = make_code()
    LINKS[new_code] = long_link
    return new_code


@app.route("/links", methods=["POST"])
def return_new_link():
    long_link = request.form["url"]
    new_code = make_link(long_link)
    return new_code
