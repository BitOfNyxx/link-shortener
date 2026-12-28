from flask import Flask, abort, redirect

app = Flask(__name__)

LINKS = {'abc123': 'https://boot.dev', 'banana': 'https://google.com'}

@app.route("/")
def hello_world():
    return "<p>Hello, Worlds!</p>"

@app.route('/<code>')
def show_full_url(code):
    if code not in LINKS:
        abort(404)
    full_url = LINKS[code]
    return redirect(full_url)
    
