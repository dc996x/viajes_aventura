"""Conexión a PostgreSQL con el patrón Singleton.

- Lee las credenciales desde .env (RNF-03).
- Ofrece transacciones con commit/rollback automático (RNF-07).
- Traduce los errores de psycopg2 a excepciones propias, para que las
  capas superiores no dependan del driver (RNF-12).
"""
import os
from contextlib import contextmanager

import psycopg2

from app.config import cargar_env


class ErrorPersistencia(Exception):
    """Error genérico al leer o escribir en la base de datos."""


class ErrorConexion(ErrorPersistencia):
    """No fue posible conectarse a PostgreSQL."""


class ErrorIntegridad(ErrorPersistencia):
    """Se violó una restricción de la base (UNIQUE, FOREIGN KEY, CHECK)."""


class ConexionBD:
    """Mantiene una única conexión para toda la aplicación (Singleton)."""

    _instancia = None

    def __new__(cls):
        if cls._instancia is None:
            cls._instancia = super().__new__(cls)
            cls._instancia._conexion = None
        return cls._instancia

    def obtener_conexion(self):
        if self._conexion is None or self._conexion.closed:
            cargar_env()
            faltantes = [v for v in ("DB_NAME", "DB_USER", "DB_PASSWORD") if not os.getenv(v)]
            if faltantes:
                raise ErrorConexion(
                    "Faltan variables en el archivo .env: " + ", ".join(faltantes)
                    + ". Copie .env.example como .env y complete sus datos.")
            try:
                self._conexion = psycopg2.connect(
                    host=os.getenv("DB_HOST", "localhost"),
                    port=os.getenv("DB_PORT", "5432"),
                    dbname=os.getenv("DB_NAME"),
                    user=os.getenv("DB_USER"),
                    password=os.getenv("DB_PASSWORD"),
                    connect_timeout=5,
                    # Cifra el tráfico con TLS si el servidor lo ofrece; use 'require'
                    # cuando la base esté en otro equipo de la red.
                    sslmode=os.getenv("DB_SSLMODE", "prefer"),
                    application_name="viajes_aventura",
                )
            except psycopg2.OperationalError as error:
                raise ErrorConexion(
                    "No se pudo conectar a la base de datos. Verifique que PostgreSQL "
                    "esté en ejecución y que los datos del archivo .env sean correctos."
                ) from error
        return self._conexion

    @contextmanager
    def transaccion(self):
        """Entrega un cursor; confirma si todo sale bien y deshace si algo falla."""
        conexion = self.obtener_conexion()
        try:
            with conexion.cursor() as cursor:
                yield cursor
            conexion.commit()
        except psycopg2.IntegrityError as error:
            conexion.rollback()
            raise ErrorIntegridad(str(error).strip()) from error
        except psycopg2.OperationalError as error:
            self._descartar_conexion(conexion)
            raise ErrorConexion("Se perdió la conexión con la base de datos.") from error
        except psycopg2.Error as error:
            conexion.rollback()
            raise ErrorPersistencia(f"Error de base de datos: {str(error).strip()}") from error
        except Exception:
            conexion.rollback()
            raise

    def _descartar_conexion(self, conexion) -> None:
        try:
            conexion.close()
        except psycopg2.Error:
            pass
        self._conexion = None

    def cerrar(self) -> None:
        if self._conexion is not None and not self._conexion.closed:
            self._conexion.close()
        self._conexion = None
