"""Carga de la configuración desde el archivo .env (RNF-03).

Las credenciales de la base de datos nunca se escriben en el código:
se leen desde variables de entorno definidas en un archivo .env que
está excluido del repositorio (.gitignore).
"""
import os
from pathlib import Path

RAIZ_PROYECTO = Path(__file__).resolve().parent.parent
_ya_cargado = False


def cargar_env(ruta: Path = RAIZ_PROYECTO / ".env") -> None:
    """Carga las variables del archivo .env en os.environ.

    Usa python-dotenv si está instalado; si no, aplica un lector simple
    equivalente para no depender de la librería.

    Se carga una sola vez: el .env manda sobre variables antiguas del sistema,
    pero un cambio hecho después en os.environ (p. ej. en las pruebas) se respeta.
    """
    global _ya_cargado
    if _ya_cargado:
        return
    _ya_cargado = True
    try:
        from dotenv import load_dotenv
        # override=True: el .env del proyecto manda sobre variables antiguas del sistema
        load_dotenv(ruta, override=True)
        return
    except ImportError:
        pass

    if not ruta.exists():
        return
    for linea in ruta.read_text(encoding="utf-8").splitlines():
        linea = linea.strip()
        if not linea or linea.startswith("#") or "=" not in linea:
            continue
        clave, valor = linea.split("=", 1)
        os.environ[clave.strip()] = valor.strip().strip('"').strip("'")
