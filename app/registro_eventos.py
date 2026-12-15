"""Registro técnico de errores en logs/app.log.

El usuario ve mensajes claros y sin detalles internos; el detalle técnico
(traza, mensaje de PostgreSQL) queda en este archivo para el equipo de soporte.
Nunca se registran contraseñas ni hashes.
"""
import logging
from logging.handlers import RotatingFileHandler

from app.config import RAIZ_PROYECTO

NOMBRE = "viajes"


def configurar_registro() -> None:
    registro = logging.getLogger(NOMBRE)
    if registro.handlers:
        return
    carpeta = RAIZ_PROYECTO / "logs"
    carpeta.mkdir(exist_ok=True)
    manejador = RotatingFileHandler(carpeta / "app.log", maxBytes=1_000_000, backupCount=3,
                                    encoding="utf-8")
    manejador.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(name)s: %(message)s"))
    registro.addHandler(manejador)
    registro.setLevel(logging.INFO)
