"""
routes/sensor_routes.py - Rotas da API interna do sensor.

Endpoints REST que retornam dados em JSON:
- /api/sensor/latest   → Última leitura do sensor
- /api/sensor/history  → Histórico de leituras
- /api/sensor/status   → Estado do sensor
- /api/prediction      → Previsões de temperatura/humidade/luminosidade
- /api/alerts          → Alertas recentes
- /api/sensor/daily    → Média do dia
"""

import logging
from flask import Blueprint, jsonify, request
import config
from models.sensor_model import SensorModel, AlertModel
from services.sensor_service import get_sensor_status
from services.prediction_service import get_predictions
from routes.auth_routes import login_required

logger = logging.getLogger(__name__)

sensor_bp = Blueprint("sensor", __name__)


@sensor_bp.route("/api/sensor/latest")
@login_required
def api_sensor_latest():
    """
    Retorna a leitura mais recente do sensor.

    Response JSON:
        {
            "status": "ok",
            "data": { "id": 1, "temperature": 25.5, ... },
            "sensor_status": { "status": "ONLINE", ... }
        }
    """
    try:
        readings = SensorModel.get_latest(1)
        status = get_sensor_status()

        if readings:
            return jsonify({
                "status": "ok",
                "data": readings[0],
                "sensor_status": status
            })
        else:
            return jsonify({
                "status": "no_data",
                "data": None,
                "sensor_status": status,
                "message": "Nenhuma leitura disponível."
            })
    except Exception as e:
        logger.error(f"Erro na API /api/sensor/latest: {e}")
        return jsonify({"status": "error", "message": str(e)}), 500


@sensor_bp.route("/api/sensor/history")
@login_required
def api_sensor_history():
    """
    Retorna o histórico de leituras do sensor.

    Query params:
        hours (int): Número de horas de histórico (padrão: 24).

    Response JSON:
        {
            "status": "ok",
            "data": [ { "id": 1, ... }, ... ],
            "count": 100
        }
    """
    try:
        hours = request.args.get("hours", 24, type=int)
        hours = max(1, min(168, hours))  # Limitar entre 1h e 7 dias

        readings = SensorModel.get_history(hours)

        return jsonify({
            "status": "ok",
            "data": readings,
            "count": len(readings),
            "hours": hours
        })
    except Exception as e:
        logger.error(f"Erro na API /api/sensor/history: {e}")
        return jsonify({"status": "error", "message": str(e)}), 500


@sensor_bp.route("/api/sensor/status")
@login_required
def api_sensor_status():
    """
    Retorna o estado atual do sensor.

    Response JSON:
        {
            "status": "ok",
            "sensor_status": { "status": "ONLINE", ... }
        }
    """
    try:
        status = get_sensor_status()
        return jsonify({
            "status": "ok",
            "sensor_status": status,
            "cultura": config.CULTURA,
            "limites": {
                "temperatura": {
                    "min": config.TEMP_MIN,
                    "ideal_min": config.TEMP_IDEAL_MIN,
                    "ideal_max": config.TEMP_IDEAL_MAX,
                    "max": config.TEMP_MAX,
                },
                "humidade": {
                    "min": config.HUMIDITY_MIN,
                    "ideal_min": config.HUMIDITY_IDEAL_MIN,
                    "ideal_max": config.HUMIDITY_IDEAL_MAX,
                    "max": config.HUMIDITY_MAX,
                },
                "luminosidade": {
                    "min": config.LUMINOSITY_MIN,
                    "ideal_min": config.LUMINOSITY_IDEAL_MIN,
                    "ideal_max": config.LUMINOSITY_IDEAL_MAX,
                    "max": config.LUMINOSITY_MAX,
                },
            },
        })
    except Exception as e:
        logger.error(f"Erro na API /api/sensor/status: {e}")
        return jsonify({"status": "error", "message": str(e)}), 500


@sensor_bp.route("/api/sensor/daily")
@login_required
def api_sensor_daily():
    """
    Retorna a média do dia para todas as grandezas.

    Response JSON:
        {
            "status": "ok",
            "data": { "avg_temperature": 25.5, ... }
        }
    """
    try:
        daily = SensorModel.get_daily_average()
        return jsonify({"status": "ok", "data": daily})
    except Exception as e:
        logger.error(f"Erro na API /api/sensor/daily: {e}")
        return jsonify({"status": "error", "message": str(e)}), 500


@sensor_bp.route("/api/prediction")
@login_required
def api_prediction():
    """
    Retorna previsões de temperatura, humidade e luminosidade.

    Response JSON:
        {
            "status": "ok",
            "predictions": { "temperature": {...}, "humidity": {...}, ... }
        }
    """
    try:
        predictions = get_predictions()
        return jsonify(predictions)
    except Exception as e:
        logger.error(f"Erro na API /api/prediction: {e}")
        return jsonify({"status": "error", "message": str(e)}), 500


@sensor_bp.route("/api/alerts")
@login_required
def api_alerts():
    """
    Retorna os alertas recentes do sistema.

    Query params:
        limit (int): Número máximo de alertas (padrão: 20).

    Response JSON:
        {
            "status": "ok",
            "data": [ { "id": 1, "message": "...", ... }, ... ],
            "count": 5
        }
    """
    try:
        limit = request.args.get("limit", 20, type=int)
        limit = max(1, min(100, limit))

        alerts = AlertModel.get_recent_alerts(limit)
        return jsonify({
            "status": "ok",
            "data": alerts,
            "count": len(alerts)
        })
    except Exception as e:
        logger.error(f"Erro na API /api/alerts: {e}")
        return jsonify({"status": "error", "message": str(e)}), 500
