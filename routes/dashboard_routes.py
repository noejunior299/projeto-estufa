"""
routes/dashboard_routes.py - Rotas do dashboard e landing page.

Gerencia as páginas principais do sistema:
- Landing page (página inicial pública)
- Dashboard (protegido por autenticação)
"""

import logging
from flask import Blueprint, render_template, session
from routes.auth_routes import login_required
from models.sensor_model import SensorModel
from services.sensor_service import get_sensor_status

logger = logging.getLogger(__name__)

dashboard_bp = Blueprint("dashboard", __name__)


@dashboard_bp.route("/")
def index():
    """
    Landing page - página inicial pública.
    Se o utilizador já está logado, redireciona para o dashboard.
    """
    if "user_id" in session:
        return render_template("dashboard.html",
                               user_name=session.get("user_name", "Utilizador"))
    return render_template("index.html")


@dashboard_bp.route("/dashboard")
@login_required
def dashboard():
    """
    Dashboard principal - exige autenticação.

    Renderiza o template do dashboard com dados iniciais do sensor.
    Os dados em tempo real são carregados via AJAX/JavaScript.
    """
    user_name = session.get("user_name", "Utilizador")
    sensor = get_sensor_status()

    # Dados iniciais para renderização server-side
    latest = SensorModel.get_latest(1)
    daily = SensorModel.get_daily_average()

    return render_template(
        "dashboard.html",
        user_name=user_name,
        sensor_status=sensor,
        latest_reading=latest[0] if latest else None,
        daily_average=daily,
    )
