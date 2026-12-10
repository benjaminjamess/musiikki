"""music application"""

import re
import secrets
import sqlite3

from flask import Flask
from flask import abort, flash, redirect, render_template, request, session

import config
import db
import items
import users

app = Flask(__name__)
app.secret_key = config.SECRET_KEY

def check_csrf():
    """check for missing csrf token"""
    token = request.form.get("csrf_token")
    if not token or token != session.get("csrf_token"):
        abort(403)

def check_logged_in():
    """check if user is logged in"""
    if "user_id" not in session:
        session.clear()
        return False
    return True

@app.before_request
def ensure_csrf_token():
    """create token if user doesn't already have one"""
    if request.method == "GET" and "user_id" in session and "csrf_token" not in session:
        session["csrf_token"] = secrets.token_hex(16)

db.initialize()

@app.route("/")
def index():
    """shows music recommendations"""
    all_items = items.get_items()
    return render_template("index.html", items=all_items)

@app.route("/user/<int:user_id>")
def show_user(user_id):
    """displays user"""
    user = users.get_user(user_id)
    if not user:
        abort(404)
    user_items = users.get_items(user_id)
    return render_template("show_user.html", user=user, items=user_items)

@app.route("/find_item")
def find_item():
    """search for items"""
    query = request.args.get("query")
    if query:
        results = items.find_items(query)
    else:
        query = ""
        results = []
    return render_template("find_item.html", query = query, results = results)

@app.route("/item/<int:item_id>")
def show_item(item_id):
    """displays and item and its classes"""
    item = items.get_item(item_id)
    if not item:
        abort(404)
    classes = items.get_classes(item_id)
    replies = items.get_replies(item_id)
    return render_template("show_item.html", item=item, classes=classes, replies=replies)

@app.route("/new_item")
def new_item():
    """display form for adding a new music recommendation"""
    if not check_logged_in():
        return redirect("/login")
    classes = items.get_all_classes()
    return render_template("new_item.html", classes=classes)

@app.route("/create_item", methods = ["POST"])
def create_item():
    """creates new recommendation"""
    if not check_logged_in():
        return redirect("/login")
    check_csrf()

    title = request.form["title"]
    if not title or len(title) > 50:
        abort(403)
    artist = request.form["artist"]
    if not artist or len(artist) > 50:
        abort(403)
    rating = request.form["rating"]
    if not re.fullmatch(r"[1-5]", rating):
        abort(403)

    comment = request.form["comment"]
    if not comment or len(comment) > 1000:
        abort(403)
    user_id = session["user_id"]
    classes = []
    for entry in request.form.getlist("classes"):
        class_title, separator, value = entry.partition(":")
        if separator:
            classes.append((class_title, value))
    items.add_item(
        {"title": title, "artist": artist, "rating": rating, "comment": comment},
        user_id,
        classes,
    )

    return redirect("/")

@app.route("/create_reply", methods = ["POST"])
def create_reply():
    """creates new reply"""
    if not check_logged_in():
        return redirect("/login")
    check_csrf()

    item_id = request.form["item_id"]
    item = items.get_item(item_id)
    if not item:
        abort(404)
    reply = request.form["reply"]
    if not reply or len(reply) > 1000:
        abort(403)
    user_id = session["user_id"]
    items.add_reply(item_id, user_id, reply)
    return redirect("/item/" + str(item_id))

@app.route("/edit_item/<int:item_id>")
def edit_item(item_id):
    """shows edit form"""
    if not check_logged_in():
        return redirect("/login")
    item = items.get_item(item_id)
    if not item:
        abort(404)
    if item["user_id"] != session["user_id"]:
        abort(403)
    classes = items.get_all_classes()
    selected_classes = {
        class_item["title"]: class_item["value"]
        for class_item in items.get_classes(item_id)
    }
    return render_template(
        "edit_item.html",
        item=item,
        classes=classes,
        selected_classes=selected_classes,
    )

@app.route("/update_item", methods = ["POST"])
def update_item():
    """save updates to recommendation"""
    if not check_logged_in():
        return redirect("/login")
    check_csrf()
    item_id = request.form["item_id"]
    item = items.get_item(item_id)
    if not item:
        abort(404)
    if item["user_id"] != session["user_id"]:
        abort(403)
    title = request.form["title"]
    if not title or len(title) > 50:
        abort(403)
    artist = request.form["artist"]
    if not artist or len(artist) > 50:
        abort(403)
    rating = request.form["rating"]
    if not re.fullmatch(r"[1-5]", rating):
        abort(400)
    comment = request.form["comment"]
    if not comment or len(comment) > 1000:
        abort(403)

    items.update_item(item_id, title, artist, rating, comment)
    classes = []
    for entry in request.form.getlist("classes"):
        class_title, separator, value = entry.partition(":")
        if separator:
            classes.append((class_title, value))
    items.update_classes(item_id, classes)
    return redirect("/item/" + str(item_id))

@app.route("/remove_item/<int:item_id>", methods = ["GET", "POST"])
def remove_item(item_id):
    """delete recommendation"""
    if not check_logged_in():
        return redirect("/login")
    item = items.get_item(item_id)
    if not item:
        abort(404)
    if item["user_id"] != session["user_id"]:
        abort(403)
    if request.method == "GET":
        item = items.get_item(item_id)
        return render_template("remove_item.html", item = item)
    check_csrf()
    if "remove" in request.form:
        items.remove_item(item_id)
        return redirect("/")
    return redirect("/item/" + str(item_id))

@app.route("/register")
def register():
    """displays registration"""
    return render_template("register.html")

@app.route("/create", methods = ["POST"])
def create():
    """create account"""
    username = request.form.get("username", "").strip()
    password1 = request.form.get("password1", "")
    password2 = request.form.get("password2", "")
    if not username:
        return render_template(
            "register.html",
            error="Tunnus on pakollinen.",
            username=username,
        )
    if len(username) > 50:
        return render_template(
            "register.html",
            error="Tunnus saa olla enintään 50 merkkiä pitkä.",
            username=username,
        )
    if len(password1) < 8:
        return render_template(
            "register.html",
            error="Salasanan on oltava vähintään 8 merkkiä pitkä.",
            username=username,
        )
    if len(password1) > 128:
        return render_template(
            "register.html",
            error="Salasana saa olla enintään 128 merkkiä pitkä.",
            username=username,
        )
    if not password1.strip():
        return render_template(
            "register.html",
            error="Salasana ei saa koostua vain välilyönneistä.",
            username=username,
        )
    if password1 != password2:
        return render_template(
            "register.html",
            error="Salasanat eivät ole samat.",
            username=username,
        )

    try:
        users.create_user(username, password1)
    except sqlite3.IntegrityError:
        return render_template(
            "register.html",
            error=f"Tunnus '{username}' on jo käytössä.",
            username=username,
        )

    flash("Tunnus luotu onnistuneesti.")
    return redirect("/")

@app.route("/login", methods = ["GET", "POST"])
def login():
    """show login form"""
    if request.method == "GET":
        return render_template("login.html")
    username = request.form.get("username", "").strip()
    password = request.form.get("password", "")
    if not username:
        return render_template(
            "login.html",
            error="Anna tunnus.",
        )
    if not password:
        return render_template(
            "login.html",
            error="Anna salasana.",
            username=username,
        )
    user_id = users.check_login(username, password)
    if not user_id:
        return render_template(
            "login.html",
            error="Tunnus tai salasana on väärin.",
            username=username,
        )
    session["user_id"] = user_id
    session["username"] = username
    session["csrf_token"] = secrets.token_hex(16)
    return redirect("/")

@app.route("/logout")
def logout():
    """logout of application"""
    session.clear()
    return redirect("/")
