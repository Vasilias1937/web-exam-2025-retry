from flask import render_template, request, redirect, url_for, flash
from flask_login import login_user, logout_user, login_required, current_user
from . import auth_bp
from ..models import User
from ..extensions import db
from werkzeug.security import check_password_hash


@auth_bp.route("/login", methods=["GET", "POST"])
def login():
	if current_user.is_authenticated:
		return redirect(url_for("recipes.index"))
	if request.method == "POST":
		login_value = request.form.get("login")
		password = request.form.get("password")
		remember = bool(request.form.get("remember"))
		user = User.query.filter_by(login=login_value).first()
		if not user or not check_password_hash(user.password_hash, password):
			flash("Невозможно аутентифицироваться с указанными логином и паролем", "danger")
			return render_template("auth/login.html")
		login_user(user, remember=remember)
		next_url = request.args.get("next")
		return redirect(next_url or url_for("recipes.index"))
	return render_template("auth/login.html")


@auth_bp.route("/logout")
@login_required
def logout():
	logout_user()
	flash("Вы вышли из системы", "info")
	return redirect(request.referrer or url_for("recipes.index")) 