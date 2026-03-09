"""
database/__init__.py - Módulo de inicialização e conexão com o banco de dados.

Fornece funções utilitárias para conectar ao SQLite,
inicializar o esquema e obter conexões reutilizáveis.
"""

import sqlite3
import os
import logging

from config import DATABASE_PATH, BASE_DIR

logger = logging.getLogger(__name__)


def get_db_connection():
    """
    Cria e retorna uma conexão com o banco de dados SQLite.
    Configura row_factory para acesso por nome de coluna.
    """
    conn = sqlite3.connect(DATABASE_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA foreign_keys=ON")
    return conn


def init_db():
    """
    Inicializa o banco de dados executando o schema.sql.
    Cria o diretório database/ se não existir.
    """
    os.makedirs(os.path.dirname(DATABASE_PATH), exist_ok=True)

    schema_path = os.path.join(BASE_DIR, "database", "schema.sql")
    conn = get_db_connection()

    try:
        with open(schema_path, "r") as f:
            conn.executescript(f.read())
        conn.commit()
        logger.info("Banco de dados inicializado com sucesso.")
    except Exception as e:
        logger.error(f"Erro ao inicializar banco de dados: {e}")
        raise
    finally:
        conn.close()


def close_db(conn):
    """Fecha a conexão com o banco de dados de forma segura."""
    if conn:
        conn.close()
