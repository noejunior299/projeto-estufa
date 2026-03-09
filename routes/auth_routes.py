"""
routes/auth_routes.py - Rotas de autenticação (login, registo, logout, recuperação).

Gerencia todo o fluxo de autenticação do sistema, incluindo:
- Registo de novos utilizadores
- Login com validação de credenciais
- Logout e limpeza de sessão
- Recuperação simples de senha
"""

import re
import logging
from functools import wraps
from flask import (
    Blueprint, render_template, request, redirect,
    url_for, session, flash
)
from models.user_model import UserModel

logger = logging.getLogger(__name__)

auth_bp = Blueprint("auth", __name__)


# ──────────────────────────────────────────────
# Decorator para proteger rotas autenticadas
# ──────────────────────────────────────────────
def login_required(f):
    """
    Decorator que protege rotas que exigem autenticação.
    Redireciona para login se o utilizador não estiver autenticado.
    """
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if "user_id" not in session:
            flash("Por favor, faca login para acessar esta pagina.", "warning")
            return redirect(url_for("auth.login"))
        return f(*args, **kwargs)
    return decorated_function


# ──────────────────────────────────────────────
# Validação de dados
# ──────────────────────────────────────────────
def _validate_email(email: str) -> bool:
    """Valida formato do e-mail."""
    pattern = r"^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$"
    return re.match(pattern, email) is not None


def _validate_password(password: str) -> tuple[bool, str]:
    """Valida a força da senha."""
    if len(password) < 6:
        return False, "A senha deve ter pelo menos 6 caracteres."
    if not re.search(r"[a-zA-Z]", password):
        return False, "A senha deve conter pelo menos uma letra."
    if not re.search(r"\d", password):
        return False, "A senha deve conter pelo menos um numero."
    return True, ""


def _validate_name(name: str) -> tuple[bool, str]:
    """Valida o nome do utilizador."""
    if len(name.strip()) < 2:
        return False, "O nome deve ter pelo menos 2 caracteres."
    if len(name.strip()) > 100:
        return False, "O nome nao pode ter mais de 100 caracteres."
    return True, ""


# ──────────────────────────────────────────────
# Rotas
# ──────────────────────────────────────────────
@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    """Rota de login."""
    # Se já está logado, redireciona para dashboard
    if "user_id" in session:
        return redirect(url_for("dashboard.dashboard"))

    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")

        # Validação básica
        if not email or not password:
            flash("Por favor, preencha todos os campos.", "error")
            return render_template("login.html", email=email)

        if not _validate_email(email):
            flash("Formato de e-mail invalido.", "error")
            return render_template("login.html", email=email)

        # Autenticar utilizador
        user = UserModel.authenticate(email, password)
        if user:
            session["user_id"] = user["id"]
            session["user_name"] = user["name"]
            session["user_email"] = user["email"]

            logger.info(f"Login bem-sucedido: {email}")
            flash(f"Bem-vindo, {user['name']}!", "success")
            return redirect(url_for("dashboard.dashboard"))
        else:
            logger.warning(f"Tentativa de login falhada: {email}")
            flash("E-mail ou senha incorretos.", "error")
            return render_template("login.html", email=email)

    return render_template("login.html")


@auth_bp.route("/register", methods=["GET", "POST"])
def register():
    """Rota de registo de novo utilizador."""
    if "user_id" in session:
        return redirect(url_for("dashboard.dashboard"))

    if request.method == "POST":
        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        confirm_password = request.form.get("confirm_password", "")

        # Validações
        valid_name, name_msg = _validate_name(name)
        if not valid_name:
            flash(name_msg, "error")
            return render_template("register.html", name=name, email=email)

        if not _validate_email(email):
            flash("Formato de e-mail invalido.", "error")
            return render_template("register.html", name=name, email=email)

        valid_pw, pw_msg = _validate_password(password)
        if not valid_pw:
            flash(pw_msg, "error")
            return render_template("register.html", name=name, email=email)

        if password != confirm_password:
            flash("As senhas nao coincidem.", "error")
            return render_template("register.html", name=name, email=email)

        # Verificar se e-mail ja existe
        if UserModel.email_exists(email):
            flash("Este e-mail ja esta registado.", "error")
            return render_template("register.html", name=name, email=email)

        # Criar utilizador
        user = UserModel.create_user(name, email, password)
        if user:
            logger.info(f"Novo utilizador registado: {email}")
            flash("Conta criada com sucesso! Faca login para continuar.", "success")
            return redirect(url_for("auth.login"))
        else:
            flash("Erro ao criar conta. Tente novamente.", "error")
            return render_template("register.html", name=name, email=email)

    return render_template("register.html")


@auth_bp.route("/logout")
def logout():
    """Rota de logout - limpa a sessão."""
    user_email = session.get("user_email", "desconhecido")
    session.clear()
    logger.info(f"Logout: {user_email}")
    flash("Sessao encerrada com sucesso.", "info")
    return redirect(url_for("auth.login"))


@auth_bp.route("/recover", methods=["GET", "POST"])
def recover_password():
    """Rota de recuperação simples de senha."""
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        new_password = request.form.get("new_password", "")
        confirm_password = request.form.get("confirm_password", "")

        if not _validate_email(email):
            flash("Formato de e-mail invalido.", "error")
            return render_template("recover.html", email=email)

        if not UserModel.email_exists(email):
            flash("E-mail nao encontrado no sistema.", "error")
            return render_template("recover.html", email=email)

        valid_pw, pw_msg = _validate_password(new_password)
        if not valid_pw:
            flash(pw_msg, "error")
            return render_template("recover.html", email=email)

        if new_password != confirm_password:
            flash("As senhas nao coincidem.", "error")
            return render_template("recover.html", email=email)

        if UserModel.update_password(email, new_password):
            logger.info(f"Senha recuperada para: {email}")
            flash("Senha atualizada com sucesso! Faca login.", "success")
            return redirect(url_for("auth.login"))
        else:
            flash("Erro ao atualizar a senha. Tente novamente.", "error")

    return render_template("recover.html")
