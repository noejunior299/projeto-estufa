"""
models/sensor_model.py - Modelo de dados para leituras do sensor e alertas.

Gerencia operações CRUD para as tabelas 'sensor_data' e 'alerts'.
"""

import logging
from database import get_db_connection

logger = logging.getLogger(__name__)


class SensorModel:
    """Classe para operações relacionadas a dados do sensor."""

    @staticmethod
    def save_reading(temperature: float, humidity: float, luminosity: float) -> int | None:
        """
        Salva uma leitura do sensor no banco de dados.

        Args:
            temperature: Temperatura em °C.
            humidity: Humidade em %.
            luminosity: Luminosidade (valor analógico 0-1023).

        Returns:
            ID da leitura inserida ou None em caso de erro.
        """
        conn = get_db_connection()
        try:
            cursor = conn.execute(
                "INSERT INTO sensor_data (temperature, humidity, luminosity) VALUES (?, ?, ?)",
                (round(temperature, 2), round(humidity, 2), round(luminosity, 2)),
            )
            conn.commit()
            logger.info(
                f"Leitura salva: T={temperature:.1f}C, H={humidity:.1f}%, L={luminosity:.0f}"
            )
            return cursor.lastrowid
        except Exception as e:
            logger.error(f"Erro ao salvar leitura: {e}")
            conn.rollback()
            return None
        finally:
            conn.close()

    @staticmethod
    def get_latest(limit: int = 1) -> list[dict]:
        """
        Retorna as leituras mais recentes do sensor.

        Args:
            limit: Número máximo de leituras a retornar.

        Returns:
            Lista de dicionários com dados das leituras.
        """
        conn = get_db_connection()
        try:
            rows = conn.execute(
                "SELECT * FROM sensor_data ORDER BY created_at DESC LIMIT ?",
                (limit,),
            ).fetchall()
            return [dict(row) for row in rows]
        except Exception as e:
            logger.error(f"Erro ao buscar ultimas leituras: {e}")
            return []
        finally:
            conn.close()

    @staticmethod
    def get_history(hours: int = 24) -> list[dict]:
        """
        Retorna o histórico de leituras das últimas N horas.

        Args:
            hours: Número de horas de histórico.

        Returns:
            Lista de dicionários com dados das leituras (ordem cronológica).
        """
        conn = get_db_connection()
        try:
            rows = conn.execute(
                """SELECT * FROM sensor_data
                   WHERE created_at >= datetime('now', ? || ' hours')
                   ORDER BY created_at ASC""",
                (f"-{hours}",),
            ).fetchall()
            return [dict(row) for row in rows]
        except Exception as e:
            logger.error(f"Erro ao buscar historico: {e}")
            return []
        finally:
            conn.close()

    @staticmethod
    def get_daily_average() -> dict:
        """
        Calcula a média do dia atual para temperatura, humidade e luminosidade.

        Returns:
            Dicionário com as médias ou valores zerados em caso de erro.
        """
        conn = get_db_connection()
        try:
            row = conn.execute(
                """SELECT
                    COALESCE(AVG(temperature), 0) as avg_temp,
                    COALESCE(AVG(humidity), 0) as avg_hum,
                    COALESCE(AVG(luminosity), 0) as avg_lum,
                    COUNT(*) as total_readings
                   FROM sensor_data
                   WHERE date(created_at) = date('now')"""
            ).fetchone()
            return {
                "avg_temperature": round(row["avg_temp"], 1),
                "avg_humidity": round(row["avg_hum"], 1),
                "avg_luminosity": round(row["avg_lum"], 1),
                "total_readings": row["total_readings"],
            }
        except Exception as e:
            logger.error(f"Erro ao calcular media diaria: {e}")
            return {
                "avg_temperature": 0,
                "avg_humidity": 0,
                "avg_luminosity": 0,
                "total_readings": 0,
            }
        finally:
            conn.close()

    @staticmethod
    def get_recent_readings(count: int = 50) -> list[dict]:
        """
        Retorna as N leituras mais recentes para uso em previsão.

        Args:
            count: Número de leituras.

        Returns:
            Lista de dicionários (ordem cronológica).
        """
        conn = get_db_connection()
        try:
            rows = conn.execute(
                """SELECT * FROM sensor_data
                   ORDER BY created_at DESC LIMIT ?""",
                (count,),
            ).fetchall()
            # Inverter para ordem cronológica
            return [dict(row) for row in reversed(rows)]
        except Exception as e:
            logger.error(f"Erro ao buscar leituras recentes: {e}")
            return []
        finally:
            conn.close()


class AlertModel:
    """Classe para operações relacionadas a alertas."""

    @staticmethod
    def create_alert(message: str, level: str = "warning") -> int | None:
        """
        Cria um novo alerta no banco de dados.

        Args:
            message: Mensagem descritiva do alerta.
            level: Nível do alerta (info, warning, error, critical).

        Returns:
            ID do alerta criado ou None em caso de erro.
        """
        conn = get_db_connection()
        try:
            cursor = conn.execute(
                "INSERT INTO alerts (message, level) VALUES (?, ?)",
                (message, level),
            )
            conn.commit()
            logger.warning(f"Alerta criado [{level}]: {message}")
            return cursor.lastrowid
        except Exception as e:
            logger.error(f"Erro ao criar alerta: {e}")
            conn.rollback()
            return None
        finally:
            conn.close()

    @staticmethod
    def get_recent_alerts(limit: int = 20) -> list[dict]:
        """
        Retorna os alertas mais recentes.

        Args:
            limit: Número máximo de alertas a retornar.

        Returns:
            Lista de dicionários com dados dos alertas.
        """
        conn = get_db_connection()
        try:
            rows = conn.execute(
                "SELECT * FROM alerts ORDER BY created_at DESC LIMIT ?",
                (limit,),
            ).fetchall()
            return [dict(row) for row in rows]
        except Exception as e:
            logger.error(f"Erro ao buscar alertas: {e}")
            return []
        finally:
            conn.close()
