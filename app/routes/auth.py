"""Authentication routes and Flask-WTF forms (mock session auth)."""

from urllib.parse import urlparse

from flask import Blueprint, flash, redirect, render_template, request, url_for
from flask_login import current_user, login_required, login_user, logout_user
from flask_wtf import FlaskForm
from wtforms import BooleanField, PasswordField, StringField, SubmitField
from wtforms.validators import DataRequired, Email, EqualTo, Length

from app.services.mock_data import authenticate_user, get_user_by_email, register_user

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
    """Registration form for creating a new mock user account."""

    full_name = StringField(
        "Full Name",
        validators=[DataRequired(), Length(min=2, max=80)],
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


@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    """Authenticate a user and route admins to the admin dashboard."""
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
            login_user(user, remember=form.remember.data)
            flash(f"Welcome back, {user.full_name}!", "success")
            next_page = request.args.get("next", "")
            if _is_safe_next_url(next_page):
                return redirect(next_page)
            if user.is_admin:
                return redirect(url_for("admin.dashboard"))
            return redirect(url_for("main.index"))

    return render_template("auth/login.html", form=form)


@auth_bp.route("/register", methods=["GET", "POST"])
def register():
    """Register a new mock account (emails starting with 'admin' receive admin role)."""
    if current_user.is_authenticated:
        return redirect(url_for("main.index"))

    form = RegisterForm()
    if form.validate_on_submit():
        if get_user_by_email(form.email.data) is not None:
            flash("An account with that email already exists.", "warning")
        else:
            user = register_user(
                full_name=form.full_name.data,
                email=form.email.data,
                password=form.password.data,
            )
            role_label = "Administrator" if user.is_admin else "Standard User"
            flash(
                f"Account created ({role_label}). Please sign in with your credentials.",
                "success",
            )
            return redirect(url_for("auth.login"))

    return render_template("auth/register.html", form=form)


@auth_bp.route("/logout")
@login_required
def logout():
    """Log out the current user and return to the home page."""
    logout_user()
    flash("You have been signed out.", "info")
    return redirect(url_for("main.index"))
