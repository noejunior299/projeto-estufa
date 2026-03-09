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
    """
    Executa uma leitura completa do sensor.

    Tenta ler do sensor real; se não disponível ou em modo de simulação,
    usa valores simulados. Salva no banco e verifica alertas.

    Returns:
        Dicionário com os dados da leitura ou None em caso de falha.
    """
    global sensor_status
    global _consecutive_failures

    try:
        if config.SIMULATION_MODE or not SENSOR_AVAILABLE:
            # Modo de simulacao - sensor NAO conectado
            temperature, humidity, luminosity = read_sensor_simulated()

            # Mesmo em simulação de DHT11, tentar ler LDR real do Arduino
            arduino_ldr = get_latest_ldr_value()
            if arduino_ldr is not None and not config.SIMULATION_MODE:
                luminosity = float(arduino_ldr)

            source = "simulacao"
            is_real = False
            _consecutive_failures = 0
        else:
            # Leitura real do sensor DHT11
            result = read_sensor_real()
            if result is None:
                _consecutive_failures += 1
                logger.warning(
                    f"Falha na leitura DHT11 ({_consecutive_failures}/"
                    f"{_MAX_CONSECUTIVE_FAILURES} consecutivas)"
                )

                if _consecutive_failures >= _MAX_CONSECUTIVE_FAILURES:
                    # Só marca desconectado após N falhas seguidas
                    sensor_status.set_disconnected()
                    AlertModel.create_alert(
                    f"Sensor DHT11 nao responde ha {_consecutive_failures} "
                        f"ciclos consecutivos - verifique a conexao no GPIO4",
                        "error"
                    )
                # Se ainda nao atingiu o limite, mantem o status anterior
                # (ONLINE se funcionava antes, OFFLINE se nunca conectou)
                return None

            # Leitura bem-sucedida - resetar contador de falhas
            _consecutive_failures = 0
            humidity, temperature = result

            # Ler luminosidade do Arduino via Serial USB
            arduino_ldr = get_latest_ldr_value()
            if arduino_ldr is not None:
                luminosity = float(arduino_ldr)
                logger.debug(f"LDR do Arduino: {luminosity}")
            else:
                # Arduino nao disponivel - simular luminosidade
                hour = datetime.now().hour
                if 6 <= hour <= 18:
                    base_lum = 500 + 300 * (1 - abs(hour - 12) / 6)
                else:
                    base_lum = 50
                luminosity = base_lum + random.uniform(-50, 50)
                luminosity = max(0, min(1023, luminosity))
                logger.warning("Arduino nao disponivel - luminosidade simulada.")

            source = "sensor real"
            is_real = True

        # Salvar no banco de dados
        reading_id = SensorModel.save_reading(temperature, humidity, luminosity)
        if reading_id is None:
            sensor_status.set_error("Erro ao salvar leitura no banco de dados")
            return None

        reading = {
            "id": reading_id,
            "temperature": temperature,
            "humidity": humidity,
            "luminosity": luminosity,
            "source": source,
            "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        }

        # Atualizar status do sensor conforme a fonte dos dados
        if is_real:
            sensor_status.set_online(reading)
        else:
            sensor_status.set_simulation(reading)

        # Verificar limites e gerar alertas
        _check_alerts(temperature, humidity, luminosity)

        logger.info(
            f"Leitura [{source}]: T={temperature:.1f}C, "
            f"H={humidity:.1f}%, L={luminosity:.0f}"
        )
        return reading

    except Exception as e:
        error_msg = f"Erro critico na leitura do sensor: {e}"
        logger.error(error_msg)
        sensor_status.set_error(error_msg)
        AlertModel.create_alert(error_msg, "critical")
        return None


def _check_alerts(temperature: float, humidity: float, luminosity: float):
    """
    Verifica se os valores ultrapassam os limites configurados para
    cultivo de alface e gera alertas com mensagens especificas.
    """
    # --- Temperatura (Alface: ideal 15-24C) ---
    if temperature >= config.TEMP_MAX:
        AlertModel.create_alert(
            f"[TEMP] Temperatura CRITICA para alface: {temperature:.1f}C (max: {config.TEMP_MAX}C). "
            f"Risco de pendoamento precoce (bolting) e amargor nas folhas!",
            "error"
        )
    elif temperature > config.TEMP_IDEAL_MAX:
        AlertModel.create_alert(
            f"[TEMP] Temperatura acima do ideal para alface: {temperature:.1f}C "
            f"(ideal: {config.TEMP_IDEAL_MIN}-{config.TEMP_IDEAL_MAX}C). "
            f"Monitore - acima de {config.TEMP_MAX}C causa bolting.",
            "warning"
        )
    elif temperature <= config.TEMP_MIN:
        AlertModel.create_alert(
            f"[FRIO] Temperatura CRITICA para alface: {temperature:.1f}C (min: {config.TEMP_MIN}C). "
            f"Risco de dano por geada e morte celular!",
            "error"
        )
    elif temperature < config.TEMP_IDEAL_MIN:
        AlertModel.create_alert(
            f"[FRIO] Temperatura abaixo do ideal para alface: {temperature:.1f}C "
            f"(ideal: {config.TEMP_IDEAL_MIN}-{config.TEMP_IDEAL_MAX}C). "
            f"Crescimento pode ser retardado.",
            "warning"
        )

    # --- Humidade (Alface: ideal 60-80%) ---
    if humidity >= config.HUMIDITY_MAX:
        AlertModel.create_alert(
            f"[HUMID] Humidade CRITICA para alface: {humidity:.1f}% (max: {config.HUMIDITY_MAX}%). "
            f"Risco elevado de fungos (mildio, botrytis) e podridao!",
            "error"
        )
    elif humidity > config.HUMIDITY_IDEAL_MAX:
        AlertModel.create_alert(
            f"[HUMID] Humidade acima do ideal para alface: {humidity:.1f}% "
            f"(ideal: {config.HUMIDITY_IDEAL_MIN}-{config.HUMIDITY_IDEAL_MAX}%). "
            f"Aumente a ventilacao para prevenir fungos.",
            "warning"
        )
    elif humidity <= config.HUMIDITY_MIN:
        AlertModel.create_alert(
            f"[SECO] Humidade CRITICA para alface: {humidity:.1f}% (min: {config.HUMIDITY_MIN}%). "
            f"Stress hidrico severo - folhas murchando!",
            "error"
        )
    elif humidity < config.HUMIDITY_IDEAL_MIN:
        AlertModel.create_alert(
            f"[SECO] Humidade abaixo do ideal para alface: {humidity:.1f}% "
            f"(ideal: {config.HUMIDITY_IDEAL_MIN}-{config.HUMIDITY_IDEAL_MAX}%). "
            f"Aumente a irrigacao.",
            "warning"
        )

    # --- Luminosidade (Alface: ideal 300-700 LDR) ---
    if luminosity >= config.LUMINOSITY_MAX:
        AlertModel.create_alert(
            f"[LUZ] Luminosidade CRITICA para alface: {luminosity:.0f} (max: {config.LUMINOSITY_MAX}). "
            f"Risco de queimadura foliar e stress luminoso!",
            "error"
        )
    elif luminosity > config.LUMINOSITY_IDEAL_MAX:
        AlertModel.create_alert(
            f"[LUZ] Luminosidade acima do ideal para alface: {luminosity:.0f} "
            f"(ideal: {config.LUMINOSITY_IDEAL_MIN}-{config.LUMINOSITY_IDEAL_MAX}). "
            f"Considere sombreamento parcial.",
            "warning"
        )
    elif luminosity <= config.LUMINOSITY_MIN:
        AlertModel.create_alert(
            f"[ESCURO] Luminosidade CRITICA para alface: {luminosity:.0f} (min: {config.LUMINOSITY_MIN}). "
            f"Estiolamento em curso - folhas fracas e alongadas!",
            "error"
        )
    elif luminosity < config.LUMINOSITY_IDEAL_MIN:
        AlertModel.create_alert(
            f"[ESCURO] Luminosidade abaixo do ideal para alface: {luminosity:.0f} "
            f"(ideal: {config.LUMINOSITY_IDEAL_MIN}-{config.LUMINOSITY_IDEAL_MAX}). "
            f"Aumente a exposicao solar.",
            "warning"
        )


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
