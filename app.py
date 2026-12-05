"""
Feed the Forgotten: run with  python app.py  and open http://127.0.0.1:5000

Every page talks to the FoodRescueFacade (Facade pattern). The admin page
goes through AdminServiceProxy (Proxy pattern).
"""
from functools import wraps

from flask import Flask, flash, g, redirect, render_template, request, session, url_for

import config
from patterns.builder_donation import FOOD_TYPES
from patterns.facade_rescue import FoodRescueFacade
from patterns.factory_user import UserFactory
from patterns.proxy_admin import AdminServiceProxy

app = Flask(__name__)
app.secret_key = config.SECRET_KEY
facade = FoodRescueFacade()


# ---------- Login helpers ----------

@app.before_request
def load_user():
    user_id = session.get("user_id")
    g.user = facade.get_user(user_id) if user_id else None
    if user_id and g.user is None:
        session.clear()


@app.context_processor
def inject_globals():
    unread = facade.unread_count(g.user) if g.get("user") else 0
    return {"user": g.get("user"), "unread": unread, "food_types": FOOD_TYPES}


def login_required(view):
    @wraps(view)
    def wrapper(*args, **kwargs):
        if g.user is None:
            flash("Please log in first.", "warning")
            return redirect(url_for("login", next=request.path))
        return view(*args, **kwargs)
    return wrapper


def run(action, success_message=None):
    """Runs a facade call and turns errors into a message on the page."""
    try:
        result = action()
        if success_message:
            flash(success_message, "success")
        return True, result
    except (ValueError, PermissionError) as error:
        flash(str(error), "danger")
        return False, None


# ---------- Home and search ----------

@app.route("/")
def home():
    keyword = request.args.get("q", "").strip()
    food_type = request.args.get("food_type", "")
    location = request.args.get("location", "").strip()
    donations = facade.search(keyword, food_type, location)
    return render_template("home.html", donations=donations,
                           q=keyword, food_type=food_type, location=location)


# ---------- Accounts and profile ----------

@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        f = request.form
        ok, _ = run(lambda: facade.register(f["name"], f["email"], f["password"], f.get("role", ""),
                                            f.get("phone", ""), f.get("address", "")),
                    "Account created. Please log in.")
        if ok:
            return redirect(url_for("login"))
    return render_template("register.html", roles=UserFactory.SIGNUP_ROLES)


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        ok, user = run(lambda: facade.login(request.form["email"], request.form["password"]))
        if ok:
            session.clear()
            session["user_id"] = user.id
            flash(f"Welcome back, {user.name}!", "success")
            next_page = request.args.get("next", "")
            if not next_page.startswith("/") or next_page.startswith("//"):
                next_page = url_for("dashboard")
            return redirect(next_page)
    return render_template("login.html")


@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("home"))


@app.route("/profile", methods=["GET", "POST"])
@login_required
def profile():
    if request.method == "POST":
        f = request.form
        ok, _ = run(lambda: facade.update_profile(g.user, f["name"], f.get("phone", ""),
                                                  f.get("address", "")),
                    "Profile updated.")
        if ok:
            return redirect(url_for("profile"))
    _, reviews, average = facade.public_profile(g.user.id)
    return render_template("profile.html", reviews=reviews, average=average)


@app.route("/users/<int:user_id>")
def user_page(user_id):
    ok, result = run(lambda: facade.public_profile(user_id))
    if not ok:
        return redirect(url_for("home"))
    person, reviews, average = result
    return render_template("user.html", person=person, reviews=reviews, average=average)


# ---------- Donations ----------

@app.route("/donations/new", methods=["GET", "POST"])
@login_required
def new_donation():
    if request.method == "POST":
        ok, donation_id = run(lambda: facade.post_donation(g.user, request.form),
                              "Your donation is posted.")
        if ok:
            return redirect(url_for("donation_page", donation_id=donation_id))
    return render_template("donation_form.html", donation=None, form=request.form)


@app.route("/donations/<int:donation_id>")
def donation_page(donation_id):
    ok, info = run(lambda: facade.donation_details(g.user, donation_id))
    if not ok:
        return redirect(url_for("home"))
    return render_template("donation.html", **info)


@app.route("/donations/<int:donation_id>/edit", methods=["GET", "POST"])
@login_required
def edit_donation(donation_id):
    ok, info = run(lambda: facade.donation_details(g.user, donation_id))
    if not ok:
        return redirect(url_for("home"))
    donation = info["donation"].data
    if request.method == "POST":
        ok, _ = run(lambda: facade.update_donation(g.user, donation_id, request.form),
                    "Donation updated.")
        if ok:
            return redirect(url_for("donation_page", donation_id=donation_id))
    elif donation["donor_id"] != g.user.id:
        flash("This is not your donation.", "danger")
        return redirect(url_for("donation_page", donation_id=donation_id))
    return render_template("donation_form.html", donation=donation, form=request.form)


@app.route("/donations/<int:donation_id>/delete", methods=["POST"])
@login_required
def delete_donation(donation_id):
    ok, _ = run(lambda: facade.delete_donation(g.user, donation_id), "Donation removed.")
    return redirect(url_for("dashboard") if ok else url_for("donation_page", donation_id=donation_id))


@app.route("/donations/<int:donation_id>/request", methods=["POST"])
@login_required
def request_food(donation_id):
    run(lambda: facade.request_food(g.user, donation_id, request.form.get("quantity"),
                                     request.form.get("message", "")),
        "Request sent. The donor will be notified.")
    return redirect(url_for("donation_page", donation_id=donation_id))


@app.route("/donations/<int:donation_id>/report", methods=["POST"])
@login_required
def report_donation(donation_id):
    run(lambda: facade.report_donation(g.user, donation_id, request.form.get("reason", "")),
        "Thanks. An admin will look at your report.")
    return redirect(url_for("donation_page", donation_id=donation_id))


# ---------- Requests and pickups ----------

@app.route("/requests/<int:request_id>/approve", methods=["POST"])
@login_required
def approve_request(request_id):
    run(lambda: facade.approve_request(g.user, request_id, request.form.get("pickup_time")),
        "Request approved and pickup scheduled.")
    return redirect(request.referrer or url_for("dashboard"))


@app.route("/requests/<int:request_id>/reject", methods=["POST"])
@login_required
def reject_request(request_id):
    run(lambda: facade.reject_request(g.user, request_id), "Request declined.")
    return redirect(request.referrer or url_for("dashboard"))


@app.route("/requests/<int:request_id>/complete", methods=["POST"])
@login_required
def complete_pickup(request_id):
    run(lambda: facade.complete_pickup(g.user, request_id), "Marked as picked up.")
    return redirect(url_for("dashboard"))


@app.route("/pickups")
@login_required
def pickups():
    return render_template("pickups.html", pickups=facade.open_pickups())


@app.route("/pickups/<int:pickup_id>/take", methods=["POST"])
@login_required
def take_pickup(pickup_id):
    run(lambda: facade.take_pickup(g.user, pickup_id), "You are now delivering this pickup.")
    return redirect(url_for("dashboard"))


# ---------- Reviews ----------

@app.route("/requests/<int:request_id>/review", methods=["GET", "POST"])
@login_required
def review(request_id):
    if request.method == "POST":
        ok, _ = run(lambda: facade.add_review(g.user, request_id, request.form.get("rating"),
                                              request.form.get("comment", "")),
                    "Thanks for your review.")
        if ok:
            return redirect(url_for("history"))
    ok, target = run(lambda: facade.review_target(g.user, request_id))
    if not ok:
        return redirect(url_for("history"))
    req, _, other_name = target
    return render_template("review.html", req=req, other_name=other_name)


# ---------- Dashboard, notifications, history ----------

@app.route("/dashboard")
@login_required
def dashboard():
    if g.user.is_admin:
        return redirect(url_for("admin"))
    return render_template("dashboard.html", **facade.dashboard(g.user))


@app.route("/notifications")
@login_required
def notifications():
    return render_template("notifications.html", notifications=facade.notifications(g.user))


@app.route("/history")
@login_required
def history():
    return render_template("history.html", **facade.history(g.user))


# ---------- Admin (through the Proxy) ----------

@app.route("/admin")
@login_required
def admin():
    proxy = AdminServiceProxy(g.user)
    ok, data = run(lambda: {
        "stats": proxy.stats(),
        "users": proxy.all_users(),
        "donations": proxy.all_donations(),
        "reports": proxy.all_reports(),
    })
    if not ok:
        return redirect(url_for("home"))
    return render_template("admin.html", **data)


@app.route("/admin/users/<int:user_id>/<action>", methods=["POST"])
@login_required
def admin_user(user_id, action):
    run(lambda: AdminServiceProxy(g.user).set_user_active(user_id, action == "activate"),
        "User updated.")
    return redirect(url_for("admin"))


@app.route("/admin/donations/<int:donation_id>/delete", methods=["POST"])
@login_required
def admin_delete_donation(donation_id):
    run(lambda: AdminServiceProxy(g.user).delete_donation(donation_id), "Donation deleted.")
    return redirect(url_for("admin"))


@app.route("/admin/reports/<int:report_id>/resolve", methods=["POST"])
@login_required
def admin_resolve_report(report_id):
    run(lambda: AdminServiceProxy(g.user).resolve_report(report_id), "Report resolved.")
    return redirect(url_for("admin"))


if __name__ == "__main__":
    app.run(debug=True)
