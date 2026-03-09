"""
app.py - Ponto de entrada principal do sistema de monitoramento de estufa.

Inicializa o Flask, configura logging, banco de dados,
registra blueprints e inicia o serviço de leitura do sensor.

Uso:
    python app.py
"""

import os
import sys
import logging
from logging.handlers import RotatingFileHandler

from flask import Flask

import config
from database import init_db
from routes.auth_routes import auth_bp
from routes.sensor_routes import sensor_bp
from routes.dashboard_routes import dashboard_bp
from services.sensor_service import start_sensor_service, stop_sensor_service
from services.arduino_serial_service import start_arduino_service, stop_arduino_service


def setup_logging():
    """
    Configura o sistema de logging com saída para arquivo e console.

    Os logs são salvos em logs/system.log com rotação automática
    (máx. 5 MB por arquivo, até 3 backups).
    """
    os.makedirs(config.LOG_DIR, exist_ok=True)

    # Formato dos logs
    formatter = logging.Formatter(
        fmt=config.LOG_FORMAT,
        datefmt=config.LOG_DATE_FORMAT,
    )

    # Handler para arquivo com rotação
    file_handler = RotatingFileHandler(
        config.LOG_FILE,
        maxBytes=5 * 1024 * 1024,  # 5 MB
        backupCount=3,
        encoding="utf-8",
    )
    file_handler.setLevel(logging.INFO)
    file_handler.setFormatter(formatter)

    # Handler para console
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setLevel(logging.INFO)
    console_handler.setFormatter(formatter)

    # Configurar logger raiz
    root_logger = logging.getLogger()
    root_logger.setLevel(logging.INFO)
    root_logger.addHandler(file_handler)
    root_logger.addHandler(console_handler)


def create_app() -> Flask:
    """
    Factory function que cria e configura a aplicação Flask.

    Returns:
        Instância configurada do Flask.
    """
    app = Flask(
        __name__,
        template_folder="templates",
        static_folder="static",
    )

    # Configurações do Flask
    app.secret_key = config.SECRET_KEY
    app.config["SESSION_COOKIE_HTTPONLY"] = True
    app.config["SESSION_COOKIE_SAMESITE"] = "Lax"

    # Registrar blueprints
    app.register_blueprint(auth_bp)
    app.register_blueprint(sensor_bp)
    app.register_blueprint(dashboard_bp)

    return app


def main():
    """Função principal - inicia todo o sistema."""
    logger = logging.getLogger(__name__)

    # Configurar logging
    setup_logging()
    logger.info("=" * 60)
    logger.info("  ZALATA - SISTEMA DE MONITORAMENTO")
    logger.info("=" * 60)

    # Inicializar banco de dados
    logger.info("Inicializando banco de dados...")
    init_db()

    # Criar aplicação Flask
    app = create_app()

    # Iniciar serviço de comunicação com Arduino (LDR) em background
    logger.info("Iniciando servico Arduino Serial (LDR)...")
    start_arduino_service()

    # Iniciar servico do sensor DHT11 em background
    logger.info("Iniciando servico do sensor DHT11...")
    if config.SIMULATION_MODE:
        logger.info("*** MODO DE SIMULACAO ATIVO ***")
    start_sensor_service()

    # Iniciar servidor Flask
    logger.info(f"Servidor Flask iniciando em http://{config.HOST}:{config.PORT}")
    logger.info("Pressione Ctrl+C para encerrar.")

    try:
        app.run(
            host=config.HOST,
            port=config.PORT,
            debug=config.DEBUG,
            use_reloader=False,  # Evitar duplicação da thread do sensor
        )
    except KeyboardInterrupt:
        logger.info("Encerramento solicitado pelo utilizador.")
    finally:
        stop_sensor_service()
        stop_arduino_service()
        logger.info("Sistema encerrado.")


if __name__ == "__main__":
    main()
