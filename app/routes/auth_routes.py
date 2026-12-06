"""Authentication routes for registration, login, and logout."""

from urllib.parse import urlparse

from flask import Blueprint, flash, jsonify, redirect, render_template, request, session, url_for
from flask_login import current_user, login_user, logout_user
from flask_wtf import FlaskForm
from wtforms import BooleanField, PasswordField, StringField, SubmitField
from wtforms.validators import DataRequired, Email, EqualTo, Length

from app.routes._helpers import get_payload, wants_json
from app.services import (
    DuplicateEmailError,
    ValidationError,
    authenticate_user,
    register_customer,
)

auth_bp = Blueprint("auth", __name__)


class LoginForm(FlaskForm):
    """Login form with email and password validation."""

    email = StringField(
        "Email Address",
        validators=[DataRequired(), Email(message="Enter a valid email address.")],
    )
    password = PasswordField("Password", validators=[DataRequired()])
    remember = BooleanField("Remember me")
    submit = SubmitField("Sign In")


class RegisterForm(FlaskForm):
    """Registration form for creating a new customer account."""

    full_name = StringField(
        "Full Name",
        validators=[DataRequired(), Length(min=2, max=120)],
    )
    email = StringField(
        "Email Address",
        validators=[DataRequired(), Email(message="Enter a valid email address.")],
    )
    password = PasswordField(
        "Password",
        validators=[
            DataRequired(),
            Length(min=6, message="Password must be at least 6 characters."),
        ],
    )
    confirm_password = PasswordField(
        "Confirm Password",
        validators=[
            DataRequired(),
            EqualTo("password", message="Passwords must match."),
        ],
    )
    submit = SubmitField("Create Account")


def _is_safe_next_url(target: str) -> bool:
    """Allow relative redirects only to prevent open-redirect vulnerabilities."""
    if not target:
        return False
    parsed = urlparse(target)
    return not parsed.scheme and not parsed.netloc and target.startswith("/")


def _set_auth_session(user, remember: bool = False) -> None:
    """Persist user identity and role in Flask session and Flask-Login."""
    session["user_id"] = user.user_id
    session["role"] = user.role
    session["full_name"] = user.full_name
    login_user(user, remember=remember)


@auth_bp.route("/register", methods=["GET", "POST"])
@auth_bp.route("/auth/register", methods=["GET", "POST"])
def register():
    """Register a new customer account with a hashed password."""
    if request.method == "POST" and wants_json():
        payload = get_payload()
        try:
            user = register_customer(
                full_name=payload.get("full_name", ""),
                email=payload.get("email", ""),
                password=payload.get("password", ""),
            )
        except DuplicateEmailError as exc:
            return jsonify({"error": str(exc)}), 409
        except ValidationError as exc:
            return jsonify({"error": str(exc)}), 400
        return jsonify({"message": "Account created successfully.", "user": user.to_dict()}), 201

    if current_user.is_authenticated:
        return redirect(url_for("main.index"))

    form = RegisterForm()
    if form.validate_on_submit():
        try:
            register_customer(
                full_name=form.full_name.data,
                email=form.email.data,
                password=form.password.data,
            )
        except DuplicateEmailError as exc:
            flash(str(exc), "warning")
        except ValidationError as exc:
            flash(str(exc), "danger")
        else:
            flash("Customer account created. Please sign in with your credentials.", "success")
            return redirect(url_for("auth.login"))

    return render_template("auth/register.html", form=form)


@auth_bp.route("/login", methods=["GET", "POST"])
@auth_bp.route("/auth/login", methods=["GET", "POST"])
def login():
    """Authenticate a user and store user_id and role in session."""
    if request.method == "POST" and wants_json():
        payload = get_payload()
        user = authenticate_user(payload.get("email", ""), payload.get("password", ""))
        if user is None:
            return jsonify({"error": "Invalid email or password."}), 401
        _set_auth_session(user, remember=bool(payload.get("remember", False)))
        return jsonify({"message": "Login successful.", "user": user.to_dict()}), 200

    if current_user.is_authenticated:
        if current_user.is_admin:
            return redirect(url_for("admin.dashboard"))
        return redirect(url_for("main.index"))

    form = LoginForm()
    if form.validate_on_submit():
        user = authenticate_user(form.email.data, form.password.data)
        if user is None:
            flash("Invalid email or password. Please try again.", "danger")
        else:
            _set_auth_session(user, remember=form.remember.data)
            flash(f"Welcome back, {user.full_name}!", "success")
            next_page = request.args.get("next", "")
            if _is_safe_next_url(next_page):
                return redirect(next_page)
            if user.is_admin:
                return redirect(url_for("admin.dashboard"))
            return redirect(url_for("main.index"))

    return render_template("auth/login.html", form=form)


@auth_bp.route("/logout")
@auth_bp.route("/auth/logout")
def logout():
    """Clear the authenticated session and log out the user."""
    logout_user()
    session.clear()
    if wants_json():
        return jsonify({"message": "Logged out successfully."}), 200
    flash("You have been signed out.", "info")
    return redirect(url_for("main.index"))
