"""
services/arduino_serial_service.py - Comunicação serial com Arduino (LDR).

Responsável por:
- Detectar automaticamente a porta serial do Arduino.
- Estabelecer conexão serial via USB.
- Ler dados de luminosidade (LDR) enviados pelo Arduino.
- Validar e parsear os dados recebidos (formato JSON).
- Gerenciar estado da conexão (ONLINE / OFFLINE / ERRO SERIAL).
- Reconectar automaticamente em caso de desconexão.

Formato esperado do Arduino:
    {"ldr": 523}

Dependência:
    pip install pyserial
"""

import json
import glob
import logging
import threading
import time
from datetime import datetime

import config

logger = logging.getLogger(__name__)

# ──────────────────────────────────────────────
# Tentativa de importar pyserial
# ──────────────────────────────────────────────
try:
    import serial
    SERIAL_AVAILABLE = True
    logger.info("Biblioteca pyserial carregada com sucesso.")
except ImportError:
    SERIAL_AVAILABLE = False
    logger.warning(
        "Biblioteca pyserial nao disponivel. "
        "Instale com: pip install pyserial"
    )


# ──────────────────────────────────────────────
# Classe de status do Arduino
# ──────────────────────────────────────────────

class ArduinoStatus:
    """Rastreia o estado atual da conexão com o Arduino."""

    ONLINE = "ONLINE"
    OFFLINE = "OFFLINE"
    ERROR = "ERRO SERIAL"
    SIMULATION = "SIMULACAO"
    DISCONNECTED = "DESCONECTADO"

    def __init__(self):
        self.status = self.OFFLINE
        self.port = None
        self.is_simulation = False
        self.is_connected = False
        self.last_value = None
        self.last_error = None
        self.error_count = 0
        self.total_readings = 0
        self.last_update = None
        self.reconnect_attempts = 0

    def set_online(self, port: str, value: int):
        """Marca o Arduino como online com leitura válida."""
        self.status = self.ONLINE
        self.port = port
        self.is_simulation = False
        self.is_connected = True
        self.last_value = value
        self.last_error = None
        self.error_count = 0
        self.total_readings += 1
        self.reconnect_attempts = 0
        self.last_update = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    def set_simulation(self, value: int):
        """Marca que os dados de luminosidade são simulados."""
        self.status = self.SIMULATION
        self.port = None
        self.is_simulation = True
        self.is_connected = False
        self.last_value = value
        self.last_error = "Arduino nao conectado - luminosidade simulada"
        self.total_readings += 1
        self.last_update = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    def set_error(self, error_msg: str):
        """Registra um erro de comunicação serial."""
        self.status = self.ERROR
        self.is_connected = False
        self.last_error = error_msg
        self.error_count += 1
        self.last_update = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    def set_disconnected(self):
        """Marca o Arduino como desconectado."""
        self.status = self.DISCONNECTED
        self.port = None
        self.is_connected = False
        self.last_error = "Arduino nao detectado nas portas USB"
        self.last_update = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    def set_offline(self):
        """Marca o serviço como offline (parado)."""
        self.status = self.OFFLINE
        self.is_connected = False
        self.last_update = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    def to_dict(self) -> dict:
        """Retorna o estado completo como dicionário."""
        return {
            "status": self.status,
            "port": self.port,
            "is_simulation": self.is_simulation,
            "is_connected": self.is_connected,
            "last_value": self.last_value,
            "last_error": self.last_error,
            "error_count": self.error_count,
            "total_readings": self.total_readings,
            "reconnect_attempts": self.reconnect_attempts,
            "last_update": self.last_update,
        }


# ──────────────────────────────────────────────
# Estado global
# ──────────────────────────────────────────────

arduino_status = ArduinoStatus()
_serial_conn = None
_running = False
_thread = None
_last_ldr_value = None
_value_lock = threading.Lock()


# ──────────────────────────────────────────────
# Detecção automática da porta serial
# ──────────────────────────────────────────────

def detect_arduino_port() -> str | None:
    """
    Detecta automaticamente a porta serial do Arduino.

    Procura por dispositivos em:
        /dev/ttyUSB*  (FTDI/CH340)
        /dev/ttyACM*  (Arduino Uno/Mega nativo)

    Returns:
        Caminho da porta encontrada (ex: "/dev/ttyUSB0") ou None.
    """
    patterns = [
        "/dev/ttyUSB*",
        "/dev/ttyACM*",
    ]

    for pattern in patterns:
        ports = sorted(glob.glob(pattern))
        for port in ports:
            logger.info(f"Porta serial candidata encontrada: {port}")
            if _test_port(port):
                logger.info(f"Arduino detectado em: {port}")
                return port

    logger.warning("Nenhuma porta serial do Arduino detectada.")
    return None


def _test_port(port: str) -> bool:
    """
    Testa se uma porta serial é um Arduino válido.

    Tenta abrir a porta e aguarda uma mensagem do Arduino.

    Args:
        port: Caminho da porta (ex: "/dev/ttyUSB0").

    Returns:
        True se a porta responde como Arduino, False caso contrário.
    """
    if not SERIAL_AVAILABLE:
        return False

    try:
        test_conn = serial.Serial(
            port=port,
            baudrate=config.ARDUINO_BAUD_RATE,
            timeout=config.ARDUINO_TIMEOUT,
        )
        # Aguardar reset do Arduino (ele reinicia ao abrir serial)
        time.sleep(2.5)

        # Tentar ler uma linha
        line = test_conn.readline().decode("utf-8", errors="ignore").strip()
        test_conn.close()

        if line:
            logger.debug(f"Resposta de {port}: {line}")
            return True
        return False

    except (serial.SerialException, OSError) as e:
        logger.debug(f"Porta {port} nao acessivel: {e}")
        return False


# ──────────────────────────────────────────────
# Conexão serial
# ──────────────────────────────────────────────

def _connect() -> bool:
    """
    Estabelece conexão serial com o Arduino.

    Returns:
        True se conectou com sucesso, False caso contrário.
    """
    global _serial_conn

    if not SERIAL_AVAILABLE:
        logger.warning("pyserial nao disponivel. Usando simulacao de luminosidade.")
        return False

    port = detect_arduino_port()
    if port is None:
        arduino_status.set_disconnected()
        return False

    try:
        _serial_conn = serial.Serial(
            port=port,
            baudrate=config.ARDUINO_BAUD_RATE,
            timeout=config.ARDUINO_TIMEOUT,
        )
        # Aguardar Arduino reiniciar (auto-reset ao abrir serial)
        time.sleep(2.5)

        # Limpar buffer de entrada
        _serial_conn.reset_input_buffer()

        logger.info(f"Conexao serial estabelecida em {port} @ {config.ARDUINO_BAUD_RATE} bps")
        return True

    except serial.SerialException as e:
        error_msg = f"Erro ao conectar na porta {port}: {e}"
        logger.error(error_msg)
        arduino_status.set_error(error_msg)
        _serial_conn = None
        return False


def _disconnect():
    """Fecha a conexão serial de forma segura."""
    global _serial_conn

    if _serial_conn and _serial_conn.is_open:
        try:
            _serial_conn.close()
            logger.info("Conexao serial fechada.")
        except Exception as e:
            logger.error(f"Erro ao fechar serial: {e}")
    _serial_conn = None


# ──────────────────────────────────────────────
# Leitura de dados
# ──────────────────────────────────────────────

def _read_serial_data() -> int | None:
    """
    Lê e parseia dados do Arduino via serial.

    Espera formato JSON: {"ldr": 523}

    Returns:
        Valor inteiro do LDR (0-1023) ou None em caso de erro.
    """
    global _serial_conn

    if _serial_conn is None or not _serial_conn.is_open:
        return None

    try:
        # Ler uma linha completa (terminada em \\n)
        raw_line = _serial_conn.readline()

        if not raw_line:
            logger.debug("Timeout na leitura serial (nenhum dado recebido).")
            return None

        # Decodificar e limpar
        line = raw_line.decode("utf-8", errors="ignore").strip()

        if not line:
            return None

        # Parsear JSON
        data = json.loads(line)

        # Extrair valor do LDR
        if "ldr" in data:
            value = int(data["ldr"])
            # Validar range do ADC (0-1023 para 10 bits)
            if 0 <= value <= 1023:
                return value
            else:
                logger.warning(f"Valor LDR fora do range: {value}")
                return None

        elif "error" in data:
            logger.warning(f"Arduino reportou erro: {data['error']}")
            return None

        elif "status" in data:
            logger.info(f"Arduino status: {data['status']}")
            return None

        else:
            logger.warning(f"Formato inesperado do Arduino: {line}")
            return None

    except json.JSONDecodeError as e:
        logger.warning(f"Erro ao parsear JSON do Arduino: {e} (linha: {line!r})")
        return None

    except serial.SerialException as e:
        error_msg = f"Erro de comunicacao serial: {e}"
        logger.error(error_msg)
        arduino_status.set_error(error_msg)
        _disconnect()
        return None

    except OSError as e:
        error_msg = f"Arduino desconectado: {e}"
        logger.error(error_msg)
        arduino_status.set_error(error_msg)
        _disconnect()
        return None

    except Exception as e:
        logger.error(f"Erro inesperado na leitura serial: {e}")
        return None


# ──────────────────────────────────────────────
# Loop principal da thread
# ──────────────────────────────────────────────

def _arduino_loop():
    """
    Loop principal do serviço de comunicação com Arduino.

    Lê dados do LDR continuamente e armazena o último valor válido.
    Em caso de desconexão, tenta reconectar automaticamente.
    """
    global _running, _last_ldr_value

    logger.info("Servico Arduino Serial iniciado.")
    consecutive_errors = 0
    max_errors_before_reconnect = 5

    while _running:
        # Verificar se estamos em modo de simulação
        if config.SIMULATION_MODE:
            # Em modo de simulacao - luminosidade sera simulada pelo sensor_service
            if arduino_status.status != ArduinoStatus.SIMULATION:
                arduino_status.set_simulation(0)
                logger.info("Arduino em modo SIMULACAO (SIMULATION_MODE=True).")
            time.sleep(config.ARDUINO_READ_INTERVAL)
            continue

        if not SERIAL_AVAILABLE:
            # pyserial nao instalado - nao e possivel comunicar via serial
            if arduino_status.status != ArduinoStatus.DISCONNECTED:
                arduino_status.set_disconnected()
                arduino_status.last_error = "Biblioteca pyserial nao disponivel - instale com: pip install pyserial"
                logger.warning("pyserial nao disponivel. Luminosidade sera simulada.")
            time.sleep(config.ARDUINO_READ_INTERVAL)
            continue

        # Tentar conectar se nao estiver conectado
        if _serial_conn is None or not _serial_conn.is_open:
            arduino_status.reconnect_attempts += 1
            logger.info(
                f"Tentando conectar ao Arduino "
                f"(tentativa #{arduino_status.reconnect_attempts})..."
            )

            if _connect():
                consecutive_errors = 0
            else:
                # Aguardar antes de tentar novamente
                wait_time = min(30, 5 * arduino_status.reconnect_attempts)
                logger.info(f"Proxima tentativa em {wait_time}s...")
                time.sleep(wait_time)
                continue

        # Ler dados do Arduino
        value = _read_serial_data()

        if value is not None:
            with _value_lock:
                _last_ldr_value = value
            arduino_status.set_online(_serial_conn.port, value)
            consecutive_errors = 0
            logger.debug(f"LDR lido: {value}")
        else:
            consecutive_errors += 1

            if consecutive_errors >= max_errors_before_reconnect:
                logger.warning(
                    f"{consecutive_errors} erros consecutivos. "
                    f"Reconectando Arduino..."
                )
                _disconnect()
                consecutive_errors = 0

        time.sleep(config.ARDUINO_READ_INTERVAL)

    # Limpeza ao sair do loop
    _disconnect()
    arduino_status.set_offline()
    logger.info("Servico Arduino Serial encerrado.")


# ──────────────────────────────────────────────
# Funções públicas
# ──────────────────────────────────────────────

def start_arduino_service():
    """Inicia o serviço de comunicação serial com Arduino em background."""
    global _running, _thread

    if _running:
        logger.warning("Servico Arduino ja esta em execucao.")
        return

    _running = True
    _thread = threading.Thread(
        target=_arduino_loop,
        daemon=True,
        name="ArduinoSerialThread",
    )
    _thread.start()
    logger.info("Thread do Arduino Serial iniciada.")


def stop_arduino_service():
    """Para o serviço de comunicação serial com Arduino."""
    global _running
    _running = False
    logger.info("Sinal de parada enviado ao servico Arduino Serial.")


def get_latest_ldr_value() -> int | None:
    """
    Retorna o último valor de luminosidade lido do Arduino.

    Thread-safe: usa lock para acesso à variável compartilhada.

    Returns:
        Valor do LDR (0-1023) ou None se nenhuma leitura disponível.
    """
    with _value_lock:
        return _last_ldr_value


def get_arduino_status() -> dict:
    """
    Retorna o estado atual da conexão com o Arduino.

    Returns:
        Dicionário com informações de status.
    """
    return arduino_status.to_dict()


def is_arduino_connected() -> bool:
    """
    Verifica se o Arduino está conectado e respondendo.

    Returns:
        True se conectado e recebendo dados, False caso contrário.
    """
    return arduino_status.is_connected
