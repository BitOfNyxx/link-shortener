import os

from flask import Flask, abort, redirect, request

from link_shortener.codes import make_code
from link_shortener.storage import get_link, save_link

app = Flask(__name__)


@app.route("/")
def hello_world():
    return "<p>Hello, Worlds!</p>"


@app.route("/<code>")
def show_full_url(code):
    link = get_link(code)
    if link is None:
        abort(404)
    return redirect(link)


def make_link(long_link):
    new_code = make_code()
    while get_link(new_code) is not None:
        new_code = make_code()
    save_link(new_code, long_link)
    return new_code


@app.route("/links", methods=["POST"])
def return_new_link():
    API_KEY = os.environ["API_KEY"]
    if request.headers.get("X-API-Key") != API_KEY:
        abort(401)
    long_link = request.form["url"]
    new_code = make_link(long_link)
    return new_code
