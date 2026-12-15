"""Crea el primer usuario administrador desde la consola.

Uso (desde la carpeta del proyecto):  python scripts/crear_admin.py
La contraseña se pide sin mostrarse en pantalla y se guarda solo como hash bcrypt.
"""
import os
import sys
from getpass import getpass
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.config import cargar_env  # noqa: E402
from app.dao.conexion_bd import ErrorPersistencia  # noqa: E402
from app.dao.usuario_dao import UsuarioDAO  # noqa: E402
from app.modelo import Administrador  # noqa: E402
from app.servicios.auth_service import AuthService  # noqa: E402
from app.servicios.excepciones import ErrorValidacion  # noqa: E402
from app.servicios.validador import Validador  # noqa: E402


def main() -> int:
    print("=== Crear administrador de Viajes Aventura ===")
    cargar_env()
    print(f"Base de datos: {os.getenv('DB_NAME')}  |  usuario: {os.getenv('DB_USER')}  "
          f"|  servidor: {os.getenv('DB_HOST', 'localhost')}:{os.getenv('DB_PORT', '5432')}\n")
    try:
        nombre = Validador.requerido(input("Nombre: "), "nombre", 100)
        rut = Validador.validar_rut(input("RUT (12345678-9): "))
        email = Validador.validar_email(input("Email: "))
        clave = Validador.validar_password(getpass("Contraseña: "), (nombre, email, rut))
        if clave != getpass("Repetir contraseña: "):
            raise ErrorValidacion("Las contraseñas no coinciden.")
        dao = UsuarioDAO()
        if dao.existe_email(email) or dao.existe_rut(rut):
            raise ErrorValidacion("Ya existe un usuario con ese email o RUT.")
        admin = Administrador(nombre, rut, email, AuthService.generar_hash(clave))
        dao.insertar(admin)
    except (ErrorValidacion, ErrorPersistencia) as error:
        print(f"Error: {error}")
        return 1
    print(f"Administrador creado con id {admin.id}. Ya puede iniciar sesión.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
