"""
models/user_model.py - Modelo de dados para utilizadores.

Gerencia operações CRUD para a tabela 'users',
incluindo registo, autenticação e recuperação de senha.
"""

import logging
import bcrypt
from database import get_db_connection

logger = logging.getLogger(__name__)


class UserModel:
    """Classe para operações relacionadas a utilizadores."""

    @staticmethod
    def create_user(name: str, email: str, password: str) -> dict | None:
        """
        Cria um novo utilizador no banco de dados.

        Args:
            name: Nome completo do utilizador.
            email: Endereço de e-mail (único).
            password: Senha em texto puro (será encriptada com bcrypt).

        Returns:
            Dicionário com dados do utilizador criado ou None em caso de erro.
        """
        conn = get_db_connection()
        try:
            # Gerar hash da senha com bcrypt
            password_hash = bcrypt.hashpw(
                password.encode("utf-8"), bcrypt.gensalt()
            ).decode("utf-8")

            cursor = conn.execute(
                "INSERT INTO users (name, email, password_hash) VALUES (?, ?, ?)",
                (name, email, password_hash),
            )
            conn.commit()

            logger.info(f"Utilizador criado: {email}")
            return {
                "id": cursor.lastrowid,
                "name": name,
                "email": email,
            }
        except Exception as e:
            logger.error(f"Erro ao criar utilizador: {e}")
            conn.rollback()
            return None
        finally:
            conn.close()

    @staticmethod
    def get_user_by_email(email: str) -> dict | None:
        """
        Busca um utilizador pelo e-mail.

        Args:
            email: Endereço de e-mail do utilizador.

        Returns:
            Dicionário com dados do utilizador ou None se não encontrado.
        """
        conn = get_db_connection()
        try:
            row = conn.execute(
                "SELECT * FROM users WHERE email = ?", (email,)
            ).fetchone()
            if row:
                return dict(row)
            return None
        except Exception as e:
            logger.error(f"Erro ao buscar utilizador: {e}")
            return None
        finally:
            conn.close()

    @staticmethod
    def get_user_by_id(user_id: int) -> dict | None:
        """
        Busca um utilizador pelo ID.

        Args:
            user_id: ID do utilizador.

        Returns:
            Dicionário com dados do utilizador ou None se não encontrado.
        """
        conn = get_db_connection()
        try:
            row = conn.execute(
                "SELECT * FROM users WHERE id = ?", (user_id,)
            ).fetchone()
            if row:
                return dict(row)
            return None
        except Exception as e:
            logger.error(f"Erro ao buscar utilizador por ID: {e}")
            return None
        finally:
            conn.close()

    @staticmethod
    def authenticate(email: str, password: str) -> dict | None:
        """
        Autentica um utilizador verificando e-mail e senha.

        Args:
            email: Endereço de e-mail.
            password: Senha em texto puro.

        Returns:
            Dicionário com dados do utilizador se autenticação bem-sucedida,
            None caso contrário.
        """
        user = UserModel.get_user_by_email(email)
        if user is None:
            logger.warning(f"Tentativa de login com e-mail inexistente: {email}")
            return None

        if bcrypt.checkpw(
            password.encode("utf-8"), user["password_hash"].encode("utf-8")
        ):
            logger.info(f"Login bem-sucedido: {email}")
            return user
        else:
            logger.warning(f"Senha incorreta para: {email}")
            return None

    @staticmethod
    def update_password(email: str, new_password: str) -> bool:
        """
        Atualiza a senha de um utilizador (recuperação de senha).

        Args:
            email: Endereço de e-mail do utilizador.
            new_password: Nova senha em texto puro.

        Returns:
            True se atualizado com sucesso, False caso contrário.
        """
        conn = get_db_connection()
        try:
            password_hash = bcrypt.hashpw(
                new_password.encode("utf-8"), bcrypt.gensalt()
            ).decode("utf-8")

            cursor = conn.execute(
                "UPDATE users SET password_hash = ? WHERE email = ?",
                (password_hash, email),
            )
            conn.commit()

            if cursor.rowcount > 0:
                logger.info(f"Senha atualizada para: {email}")
                return True
            return False
        except Exception as e:
            logger.error(f"Erro ao atualizar senha: {e}")
            conn.rollback()
            return False
        finally:
            conn.close()

    @staticmethod
    def email_exists(email: str) -> bool:
        """Verifica se um e-mail já está registado."""
        return UserModel.get_user_by_email(email) is not None
