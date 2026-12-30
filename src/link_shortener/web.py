import os
import secrets
from urllib.parse import urlsplit

from flask import Flask, abort, redirect, render_template, request, url_for
from werkzeug.middleware.proxy_fix import ProxyFix

from link_shortener.codes import make_code
from link_shortener.storage import get_link, save_link

MAX_LINK_LENGTH = 2048

app = Flask(__name__)
# Refuse requests far bigger than any real link
app.config["MAX_CONTENT_LENGTH"] = 16 * 1024
# Azure handles HTTPS and passes requests on over HTTP. This reads the header
# that says what the visitor used, so the short links start with https://
app.wsgi_app = ProxyFix(app.wsgi_app, x_for=0, x_proto=1)


@app.after_request
def add_security_headers(response):
    # Only load files from this site, and don't let other sites embed the pages
    response.headers["Content-Security-Policy"] = (
        "default-src 'none'; style-src 'self'; script-src 'self'; img-src 'self'; "
        "form-action 'self'; base-uri 'none'; frame-ancestors 'none'"
    )
    response.headers["X-Content-Type-Options"] = "nosniff"
    return response


@app.errorhandler(404)
def not_found(error):
    return render_template("404.html"), 404


def is_valid_key(key):
    expected = os.environ["API_KEY"]
    if not key or not expected:
        return False
    # compare_digest takes the same time however much of the key is right,
    # so the timing gives nothing away
    return secrets.compare_digest(key.encode(), expected.encode())


def is_valid_link(link):
    if len(link) > MAX_LINK_LENGTH:
        return False
    try:
        parts = urlsplit(link)
        return parts.scheme in ("http", "https") and bool(parts.hostname)
    except ValueError:
        return False


def make_link(long_link):
    new_code = make_code()
    while get_link(new_code) is not None:
        new_code = make_code()
    save_link(new_code, long_link)
    return new_code


@app.route("/")
def home():
    return render_template("index.html")


@app.route("/<code>")
def show_full_url(code):
    # Codes only contain letters and numbers, so don't look up anything else
    if not (code.isascii() and code.isalnum()):
        abort(404)
    link = get_link(code)
    if link is None:
        abort(404)
    return redirect(link)


@app.route("/new")
def show_new_link_form():
    return render_template("new.html")


@app.route("/new", methods=["POST"])
def create_link_from_form():
    long_link = request.form.get("url", "").strip()
    if not is_valid_key(request.form.get("key")):
        error = "That key isn't right."
        return render_template("new.html", error=error, long_link=long_link), 401
    if not is_valid_link(long_link):
        error = "That doesn't look like a link. It should start with https://"
        return render_template("new.html", error=error, long_link=long_link), 400
    new_code = make_link(long_link)
    short_link = url_for("show_full_url", code=new_code, _external=True)
    return render_template("new.html", short_link=short_link, saved_link=long_link)


@app.route("/links", methods=["POST"])
def return_new_link():
    if not is_valid_key(request.headers.get("X-API-Key")):
        abort(401)
    long_link = request.form["url"].strip()
    if not is_valid_link(long_link):
        abort(400)
    return make_link(long_link)
