"""
config.py - Configuração central do sistema de monitoramento Zalata.

Define todas as constantes e parâmetros de configuração usados
pelo sistema, incluindo banco de dados, sensor, Flask e logging.
"""

import os

# ──────────────────────────────────────────────
# Diretório base do projeto
# ──────────────────────────────────────────────
BASE_DIR = os.path.abspath(os.path.dirname(__file__))

# ──────────────────────────────────────────────
# Configuração do Flask
# ──────────────────────────────────────────────
SECRET_KEY = os.environ.get("SECRET_KEY", "zalata-sistema-chave-secreta-2026")
DEBUG = os.environ.get("FLASK_DEBUG", "True").lower() in ("true", "1")
HOST = os.environ.get("FLASK_HOST", "0.0.0.0")
PORT = int(os.environ.get("FLASK_PORT", 5000))

# ──────────────────────────────────────────────
# Configuração do banco de dados SQLite
# ──────────────────────────────────────────────
DATABASE_PATH = os.path.join(BASE_DIR, "database", "estufa.db")

# ──────────────────────────────────────────────
# Configuração do sensor DHT11
# ──────────────────────────────────────────────
DHT_SENSOR_TYPE = 11          # DHT11 (use 22 para DHT22)
DHT_GPIO_PIN = 4              # GPIO4 (pino físico 7)
SENSOR_READ_INTERVAL = 10    # Intervalo de leitura em segundos

# ──────────────────────────────────────────────
# Modo de simulação (True quando sem hardware)
# ──────────────────────────────────────────────
SIMULATION_MODE = os.environ.get("SIMULATION_MODE", "True").lower() in ("true", "1")

# ──────────────────────────────────────────────
# Limites de alerta — Cultivo de Alface (Lactuca sativa)
# Faixa ideal: T 15–24°C | H 60–80% | L 300–700 (LDR)
# ──────────────────────────────────────────────
CULTURA = "Alface (Lactuca sativa)"

# Temperatura (°C) — Alface tolera 10–25°C, ideal 15–24°C
TEMP_MIN = 10.0       # Abaixo: risco de geada e dano celular
TEMP_IDEAL_MIN = 15.0 # Início da faixa ideal
TEMP_IDEAL_MAX = 24.0 # Fim da faixa ideal
TEMP_MAX = 30.0       # Acima: pendoamento precoce (bolting), amargor

# Humidade (%) — Alface precisa de 60-80%, solo sempre húmido
HUMIDITY_MIN = 50.0       # Abaixo: stress hídrico, murcha
HUMIDITY_IDEAL_MIN = 60.0 # Início da faixa ideal
HUMIDITY_IDEAL_MAX = 80.0 # Fim da faixa ideal
HUMIDITY_MAX = 90.0       # Acima: risco de fungos (míldio, botrytis)

# Luminosidade (LDR 0-1023) — Alface: luz moderada, 10-14h/dia
LUMINOSITY_MIN = 200       # Abaixo: estiolamento (crescimento fraco)
LUMINOSITY_IDEAL_MIN = 300 # Início da faixa ideal
LUMINOSITY_IDEAL_MAX = 700 # Fim da faixa ideal
LUMINOSITY_MAX = 850       # Acima: queimadura foliar, stress luminoso

# ──────────────────────────────────────────────
# Configuração de logging
# ──────────────────────────────────────────────
LOG_DIR = os.path.join(BASE_DIR, "logs")
LOG_FILE = os.path.join(LOG_DIR, "system.log")
LOG_FORMAT = "%(asctime)s [%(levelname)s] %(name)s: %(message)s"
LOG_DATE_FORMAT = "%Y-%m-%d %H:%M:%S"

# ──────────────────────────────────────────────
# Configuração do Arduino (LDR via Serial USB)
# ──────────────────────────────────────────────
ARDUINO_BAUD_RATE = 9600          # Velocidade da comunicação serial
ARDUINO_TIMEOUT = 3               # Timeout de leitura serial (segundos)
ARDUINO_READ_INTERVAL = 2         # Intervalo de leitura do Arduino (segundos)
ARDUINO_RECONNECT_DELAY = 5       # Delay entre tentativas de reconexão (segundos)
ARDUINO_MAX_RECONNECT_ATTEMPTS = 10  # Máximo de tentativas antes de usar simulação

# ──────────────────────────────────────────────
# Previsão
# ──────────────────────────────────────────────
PREDICTION_WINDOW = 12  # Número de leituras usadas para previsão
