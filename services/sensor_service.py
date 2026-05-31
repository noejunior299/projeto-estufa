"""
services/sensor_service.py - Serviço de leitura dos sensores.

Responsável por:
- Ler dados do sensor DHT11 via GPIO do Raspberry Pi (temperatura e humidade).
- Ler dados de luminosidade do Arduino via Serial USB (LDR).
- Simular leituras quando em modo de simulação.
- Detectar falhas de hardware e sensor desconectado.
- Registrar leituras no banco de dados.
- Gerar alertas quando valores ultrapassam limites.
"""

import logging
import random
import time
import threading
from datetime import datetime

import config
from models.sensor_model import SensorModel, AlertModel
from services.arduino_serial_service import (
    get_latest_ldr_value,
    get_arduino_status,
    is_arduino_connected,
)

logger = logging.getLogger(__name__)

# ──────────────────────────────────────────────
# Tentativa de importar biblioteca do sensor
# ──────────────────────────────────────────────
try:
    import adafruit_dht
    import board
    SENSOR_AVAILABLE = True
    logger.info("Biblioteca adafruit-circuitpython-dht carregada com sucesso.")
except ImportError:
    SENSOR_AVAILABLE = False
    logger.warning(
        "Biblioteca adafruit-circuitpython-dht nao disponivel. Usando modo de simulacao."
    )


class SensorStatus:
    """Classe para rastrear o estado atual do sensor."""

    ONLINE = "ONLINE"
    OFFLINE = "OFFLINE"
    ERROR = "ERRO"
    SIMULATION = "SIMULACAO"
    DISCONNECTED = "DESCONECTADO"

    def __init__(self):
        self.status = self.OFFLINE
        self.is_simulation = False
        self.sensor_connected = False
        self.last_reading = None
        self.last_error = None
        self.error_count = 0
        self.total_readings = 0
        self.last_update = None

    def set_online(self, reading: dict):
        """Marca o sensor real como online com uma leitura válida."""
        self.status = self.ONLINE
        self.is_simulation = False
        self.sensor_connected = True
        self.last_reading = reading
        self.last_error = None
        self.error_count = 0
        self.total_readings += 1
        self.last_update = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    def set_simulation(self, reading: dict):
        """Marca que os dados são de simulação (sensor não conectado)."""
        self.status = self.SIMULATION
        self.is_simulation = True
        self.sensor_connected = False
        self.last_reading = reading
        self.last_error = "Sensor DHT11 nao conectado - dados simulados"
        self.total_readings += 1
        self.last_update = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    def set_error(self, error_msg: str):
        """Marca o sensor com erro."""
        self.status = self.ERROR
        self.sensor_connected = False
        self.last_error = error_msg
        self.error_count += 1
        self.last_update = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    def set_disconnected(self):
        """Marca o sensor como desconectado."""
        self.status = self.DISCONNECTED
        self.sensor_connected = False
        self.last_error = "Sensor DHT11 nao detectado no GPIO"
        self.last_update = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    def set_offline(self):
        """Marca o sensor como offline."""
        self.status = self.OFFLINE
        self.sensor_connected = False
        self.last_update = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    def to_dict(self) -> dict:
        """Retorna o estado atual como dicionário."""
        arduino = get_arduino_status()
        return {
            "status": self.status,
            "is_simulation": self.is_simulation,
            "sensor_connected": self.sensor_connected,
            "last_reading": self.last_reading,
            "last_error": self.last_error,
            "error_count": self.error_count,
            "total_readings": self.total_readings,
            "last_update": self.last_update,
            "arduino": arduino,
        }


# Estado global do sensor
sensor_status = SensorStatus()

# Flag para controlar o serviço em background
_running = False
_thread = None

# Contadores de falhas consecutivas do DHT11
_consecutive_failures = 0
_MAX_CONSECUTIVE_FAILURES = 3  # Só marca DESCONECTADO após N falhas seguidas

# Dispositivo DHT11 reutilizável (criado sob demanda)
_dht_device = None


def read_sensor_real() -> tuple[float, float] | None:
    """
    Lê temperatura e humidade do sensor DHT11 real via GPIO.
    Reutiliza o dispositivo DHT11 entre leituras para evitar
    problemas de timing e overhead de inicialização.

    Returns:
        Tupla (humidade, temperatura) ou None se houver falha.
    """
    global _dht_device

    if not SENSOR_AVAILABLE:
        return None

    try:
        # Criar dispositivo apenas uma vez (lazy init)
        if _dht_device is None:
            pin = getattr(board, f"D{config.DHT_GPIO_PIN}")
            _dht_device = adafruit_dht.DHT11(pin)
            logger.info(f"Dispositivo DHT11 inicializado no pino D{config.DHT_GPIO_PIN}")

        retries = 3
        for attempt in range(retries):
            try:
                temperature = _dht_device.temperature
                humidity = _dht_device.humidity
                if humidity is not None and temperature is not None:
                    return (humidity, temperature)
                logger.warning(f"Tentativa {attempt + 1}/{retries}: leitura retornou None")
            except RuntimeError as e:
                logger.warning(f"Tentativa {attempt + 1}/{retries} falhou: {e}")
            time.sleep(2)

        logger.warning("Todas as tentativas de leitura falharam neste ciclo.")
        return None

    except Exception as e:
        logger.error(f"Erro inesperado na leitura do sensor: {e}")
        # Destruir dispositivo para recriá-lo no próximo ciclo
        if _dht_device is not None:
            try:
                _dht_device.exit()
            except Exception:
                pass
            _dht_device = None
        return None


def read_sensor_simulated() -> tuple[float, float, float]:
    """
    Simula leitura do sensor para testes sem hardware.

    Gera valores realistas de temperatura, humidade e luminosidade
    com variações graduais para simular comportamento real.

    Returns:
        Tupla (temperatura, humidade, luminosidade).
    """
    # Obter hora atual para simular variações ao longo do dia
    hour = datetime.now().hour

    # Temperatura base varia com a hora do dia (mais quente ao meio-dia)
    base_temp = 22 + 8 * abs((hour - 14) / 14 - 1) * (-1) + 8
    temperature = base_temp + random.uniform(-2.0, 2.0)
    temperature = max(10.0, min(40.0, temperature))

    # Humidade inversamente proporcional à temperatura
    base_hum = 70 - (temperature - 20) * 1.5
    humidity = base_hum + random.uniform(-5.0, 5.0)
    humidity = max(30.0, min(95.0, humidity))

    # Luminosidade varia com a hora (mais luz durante o dia)
    if 6 <= hour <= 18:
        base_lum = 500 + 300 * (1 - abs(hour - 12) / 6)
    else:
        base_lum = 50
    luminosity = base_lum + random.uniform(-50, 50)
    luminosity = max(0, min(1023, luminosity))

    return (round(temperature, 1), round(humidity, 1), round(luminosity, 0))


def perform_reading() -> dict | None:
    """Executa leitura completa: DHT11 + Arduino LDR, salva no DB e verifica alertas."""
    global sensor_status, _consecutive_failures
    try:
        if config.SIMULATION_MODE or not SENSOR_AVAILABLE:
            temperature, humidity, luminosity = read_sensor_simulated()
            arduino_ldr = get_latest_ldr_value()
            if arduino_ldr is not None and not config.SIMULATION_MODE:
                luminosity = float(arduino_ldr)
            source, is_real, _consecutive_failures = "simulacao", False, 0
        else:
            result = read_sensor_real()
            if result is None:
                _consecutive_failures += 1
                logger.warning(f"Falha DHT11 ({_consecutive_failures}/{_MAX_CONSECUTIVE_FAILURES})")
                if _consecutive_failures >= _MAX_CONSECUTIVE_FAILURES:
                    sensor_status.set_disconnected()
                    AlertModel.create_alert(
                        f"DHT11 nao responde ha {_consecutive_failures} ciclos - verifique GPIO4", "error")
                return None
            _consecutive_failures = 0
            humidity, temperature = result
            arduino_ldr = get_latest_ldr_value()
            if arduino_ldr is not None:
                luminosity = float(arduino_ldr)
            else:
                hour = datetime.now().hour
                base = (500 + 300 * (1 - abs(hour - 12) / 6)) if 6 <= hour <= 18 else 50
                luminosity = max(0, min(1023, base + random.uniform(-50, 50)))
            source, is_real = "sensor real", True

        reading_id = SensorModel.save_reading(temperature, humidity, luminosity)
        if reading_id is None:
            sensor_status.set_error("Erro ao salvar leitura"); return None
        reading = {"id": reading_id, "temperature": temperature,
                   "humidity": humidity, "luminosity": luminosity,
                   "source": source, "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S")}
        sensor_status.set_online(reading) if is_real else sensor_status.set_simulation(reading)
        _check_alerts(temperature, humidity, luminosity)
        logger.info(f"Leitura [{source}]: T={temperature:.1f}C, H={humidity:.1f}%, L={luminosity:.0f}")
        return reading
    except Exception as e:
        error_msg = f"Erro critico na leitura do sensor: {e}"
        logger.error(error_msg); sensor_status.set_error(error_msg)
        AlertModel.create_alert(error_msg, "critical"); return None


def _check_alerts(temperature: float, humidity: float, luminosity: float):
    """Verifica limites para cultivo de alface e gera alertas (error/warning)."""
    c = config
    # --- Temperatura (Alface: ideal 15-24C) ---
    if temperature >= c.TEMP_MAX:
        AlertModel.create_alert(f"[TEMP] CRITICA: {temperature:.1f}C (max {c.TEMP_MAX}C) - risco de bolting!", "error")
    elif temperature > c.TEMP_IDEAL_MAX:
        AlertModel.create_alert(f"[TEMP] Acima do ideal: {temperature:.1f}C (ideal {c.TEMP_IDEAL_MIN}-{c.TEMP_IDEAL_MAX}C)", "warning")
    elif temperature <= c.TEMP_MIN:
        AlertModel.create_alert(f"[FRIO] CRITICA: {temperature:.1f}C (min {c.TEMP_MIN}C) - risco de geada!", "error")
    elif temperature < c.TEMP_IDEAL_MIN:
        AlertModel.create_alert(f"[FRIO] Abaixo do ideal: {temperature:.1f}C (ideal {c.TEMP_IDEAL_MIN}-{c.TEMP_IDEAL_MAX}C)", "warning")
    # --- Humidade (Alface: ideal 60-80%) ---
    if humidity >= c.HUMIDITY_MAX:
        AlertModel.create_alert(f"[HUMID] CRITICA: {humidity:.1f}% (max {c.HUMIDITY_MAX}%) - risco de fungos!", "error")
    elif humidity > c.HUMIDITY_IDEAL_MAX:
        AlertModel.create_alert(f"[HUMID] Acima do ideal: {humidity:.1f}% (ideal {c.HUMIDITY_IDEAL_MIN}-{c.HUMIDITY_IDEAL_MAX}%)", "warning")
    elif humidity <= c.HUMIDITY_MIN:
        AlertModel.create_alert(f"[SECO] CRITICA: {humidity:.1f}% (min {c.HUMIDITY_MIN}%) - stress hidrico!", "error")
    elif humidity < c.HUMIDITY_IDEAL_MIN:
        AlertModel.create_alert(f"[SECO] Abaixo do ideal: {humidity:.1f}% (ideal {c.HUMIDITY_IDEAL_MIN}-{c.HUMIDITY_IDEAL_MAX}%)", "warning")
    # --- Luminosidade (Alface: ideal 300-700 LDR) ---
    if luminosity >= c.LUMINOSITY_MAX:
        AlertModel.create_alert(f"[LUZ] CRITICA: {luminosity:.0f} (max {c.LUMINOSITY_MAX}) - queimadura foliar!", "error")
    elif luminosity > c.LUMINOSITY_IDEAL_MAX:
        AlertModel.create_alert(f"[LUZ] Acima do ideal: {luminosity:.0f} (ideal {c.LUMINOSITY_IDEAL_MIN}-{c.LUMINOSITY_IDEAL_MAX})", "warning")
    elif luminosity <= c.LUMINOSITY_MIN:
        AlertModel.create_alert(f"[ESCURO] CRITICA: {luminosity:.0f} (min {c.LUMINOSITY_MIN}) - estiolamento!", "error")
    elif luminosity < c.LUMINOSITY_IDEAL_MIN:
        AlertModel.create_alert(f"[ESCURO] Abaixo do ideal: {luminosity:.0f} (ideal {c.LUMINOSITY_IDEAL_MIN}-{c.LUMINOSITY_IDEAL_MAX})", "warning")


def _sensor_loop():
    """Loop principal que executa leituras em intervalos regulares."""
    global _running
    logger.info(
        f"Servico do sensor iniciado (intervalo: {config.SENSOR_READ_INTERVAL}s)"
    )

    while _running:
        perform_reading()
        time.sleep(config.SENSOR_READ_INTERVAL)

    sensor_status.set_offline()
    logger.info("Servico do sensor encerrado.")


def start_sensor_service():
    """Inicia o serviço de leitura do sensor em uma thread separada."""
    global _running, _thread

    if _running:
        logger.warning("Servico do sensor ja esta em execucao.")
        return

    _running = True
    _thread = threading.Thread(target=_sensor_loop, daemon=True, name="SensorThread")
    _thread.start()
    logger.info("Thread do sensor iniciada.")


def stop_sensor_service():
    """Para o serviço de leitura do sensor."""
    global _running, _dht_device
    _running = False
    # Liberar recurso do DHT11
    if _dht_device is not None:
        try:
            _dht_device.exit()
        except Exception:
            pass
        _dht_device = None
    logger.info("Sinal de parada enviado ao servico do sensor.")


def get_sensor_status() -> dict:
    """Retorna o estado atual do sensor."""
    return sensor_status.to_dict()
