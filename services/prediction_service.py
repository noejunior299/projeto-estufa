"""
services/prediction_service.py - Serviço de previsão de dados ambientais.

Implementa algoritmos simples de previsão usando:
- Média móvel simples (SMA)
- Regressão linear simples

Usado para prever tendências de temperatura, humidade e luminosidade.
"""

import logging
from models.sensor_model import SensorModel
import config

logger = logging.getLogger(__name__)


def _moving_average(values: list[float], window: int = 5) -> float | None:
    """
    Calcula a média móvel simples dos últimos N valores.

    Args:
        values: Lista de valores numéricos.
        window: Tamanho da janela da média móvel.

    Returns:
        Valor da média móvel ou None se dados insuficientes.
    """
    if len(values) < window:
        return None
    return sum(values[-window:]) / window


def _linear_regression(values: list[float]) -> tuple[float, float] | None:
    """
    Calcula regressão linear simples (y = a + b*x).

    Args:
        values: Lista de valores numéricos (y), com x como índice.

    Returns:
        Tupla (intercepto, inclinação) ou None se dados insuficientes.
    """
    n = len(values)
    if n < 3:
        return None

    # x = índices (0, 1, 2, ..., n-1)
    x_mean = (n - 1) / 2
    y_mean = sum(values) / n

    # Calcular inclinação (b)
    numerator = sum((i - x_mean) * (values[i] - y_mean) for i in range(n))
    denominator = sum((i - x_mean) ** 2 for i in range(n))

    if denominator == 0:
        return None

    slope = numerator / denominator
    intercept = y_mean - slope * x_mean

    return (intercept, slope)


def _predict_next(values: list[float], steps: int = 3) -> list[float]:
    """
    Prevê os próximos valores usando regressão linear.

    Args:
        values: Lista de valores históricos.
        steps: Número de passos futuros a prever.

    Returns:
        Lista com os valores previstos.
    """
    result = _linear_regression(values)
    if result is None:
        # Fallback para média móvel
        avg = _moving_average(values)
        if avg is not None:
            return [round(avg, 1)] * steps
        return []

    intercept, slope = result
    n = len(values)
    predictions = []

    for i in range(steps):
        predicted = intercept + slope * (n + i)
        predictions.append(round(predicted, 1))

    return predictions


def get_predictions() -> dict:
    """
    Gera previsões de temperatura, humidade e luminosidade.

    Usa as leituras recentes para calcular tendências e prever
    os próximos valores. Retorna também a tendência (subindo/descendo/estável).

    Returns:
        Dicionário com previsões e tendências para cada grandeza.
    """
    try:
        readings = SensorModel.get_recent_readings(config.PREDICTION_WINDOW)

        if len(readings) < 3:
            logger.info("Dados insuficientes para previsao.")
            return {
                "status": "insufficient_data",
                "message": "Sao necessarias pelo menos 3 leituras para gerar previsoes.",
                "temperature": {"predictions": [], "trend": "unknown", "moving_avg": None},
                "humidity": {"predictions": [], "trend": "unknown", "moving_avg": None},
                "luminosity": {"predictions": [], "trend": "unknown", "moving_avg": None},
            }

        # Extrair séries de valores
        temps = [r["temperature"] for r in readings]
        hums = [r["humidity"] for r in readings]
        lums = [r["luminosity"] for r in readings]

        # Gerar previsões (próximos 3 intervalos)
        temp_predictions = _predict_next(temps, 3)
        hum_predictions = _predict_next(hums, 3)
        lum_predictions = _predict_next(lums, 3)

        # Calcular médias móveis
        temp_ma = _moving_average(temps)
        hum_ma = _moving_average(hums)
        lum_ma = _moving_average(lums)

        # Determinar tendências
        temp_trend = _get_trend(temps)
        hum_trend = _get_trend(hums)
        lum_trend = _get_trend(lums)

        result = {
            "status": "ok",
            "data_points": len(readings),
            "temperature": {
                "predictions": temp_predictions,
                "trend": temp_trend,
                "moving_avg": round(temp_ma, 1) if temp_ma else None,
                "current": temps[-1] if temps else None,
            },
            "humidity": {
                "predictions": hum_predictions,
                "trend": hum_trend,
                "moving_avg": round(hum_ma, 1) if hum_ma else None,
                "current": hums[-1] if hums else None,
            },
            "luminosity": {
                "predictions": lum_predictions,
                "trend": lum_trend,
                "moving_avg": round(lum_ma, 1) if lum_ma else None,
                "current": lums[-1] if lums else None,
            },
        }

        logger.info(
            f"Previsao gerada: T={temp_trend}, H={hum_trend}, L={lum_trend}"
        )
        return result

    except Exception as e:
        logger.error(f"Erro ao gerar previsao: {e}")
        return {
            "status": "error",
            "message": str(e),
            "temperature": {"predictions": [], "trend": "unknown", "moving_avg": None},
            "humidity": {"predictions": [], "trend": "unknown", "moving_avg": None},
            "luminosity": {"predictions": [], "trend": "unknown", "moving_avg": None},
        }


def _get_trend(values: list[float]) -> str:
    """
    Determina a tendência de uma série de valores.

    Args:
        values: Lista de valores numéricos.

    Returns:
        String: 'rising' (subindo), 'falling' (descendo), ou 'stable' (estável).
    """
    if len(values) < 3:
        return "unknown"

    result = _linear_regression(values)
    if result is None:
        return "stable"

    _, slope = result

    # Limites para considerar estável
    threshold = 0.1

    if slope > threshold:
        return "rising"
    elif slope < -threshold:
        return "falling"
    else:
        return "stable"
