"""Jerarquía de usuarios: Usuario (abstracta), Cliente y Administrador.

Aplica herencia (Cliente y Administrador extienden Usuario), abstracción
(Usuario no se puede instanciar) y polimorfismo (obtener_permisos()).
"""
from abc import ABC, abstractmethod

from app.modelo.utilidades import texto_obligatorio


class Usuario(ABC):
    """Usuario genérico del sistema. Clase abstracta."""

    ROL = ""

    def __init__(self, nombre: str, rut: str, email: str, password_hash: str, id: int | None = None):
        self._id = id
        self.nombre = nombre
        self.rut = rut
        self.email = email
        self._password_hash = password_hash

    # --- Propiedades (encapsulamiento: atributos privados con validación) ---
    @property
    def id(self) -> int | None:
        return self._id

    @id.setter
    def id(self, valor: int) -> None:
        if self._id is not None:
            raise ValueError("El id de un usuario no se puede cambiar.")
        self._id = int(valor)

    @property
    def nombre(self) -> str:
        return self._nombre

    @nombre.setter
    def nombre(self, valor: str) -> None:
        self._nombre = texto_obligatorio(valor, "nombre", 100)

    @property
    def rut(self) -> str:
        return self._rut

    @rut.setter
    def rut(self, valor: str) -> None:
        self._rut = texto_obligatorio(valor, "RUT", 12).upper()

    @property
    def email(self) -> str:
        return self._email

    @email.setter
    def email(self, valor: str) -> None:
        self._email = texto_obligatorio(valor, "email", 120).lower()

    @property
    def password_hash(self) -> str:
        """Solo lectura: el hash se fija al crear el usuario."""
        return self._password_hash

    @property
    def rol(self) -> str:
        return self.ROL

    # --- Comportamiento ---
    def verificar_password(self, clave: str) -> bool:
        """Compara la clave ingresada con el hash bcrypt almacenado."""
        import bcrypt  # importación local: solo se necesita al autenticar

        if not clave or not self._password_hash or len(clave.encode("utf-8")) > 72:
            return False  # bcrypt ignora lo que pase de 72 bytes: se rechaza en vez de truncar
        try:
            return bcrypt.checkpw(clave.encode("utf-8"), self._password_hash.encode("utf-8"))
        except ValueError:  # hash con formato inválido
            return False

    def actualizar_hash(self, nuevo_hash: str) -> None:
        """Solo lo usa AuthService al cambiar la contraseña o reforzar el hash."""
        if not nuevo_hash:
            raise ValueError("El hash no puede estar vacío.")
        self._password_hash = nuevo_hash

    @abstractmethod
    def obtener_permisos(self) -> list[str]:
        """Cada tipo de usuario define qué puede hacer (polimorfismo)."""

    def tiene_permiso(self, permiso: str) -> bool:
        return permiso in self.obtener_permisos()

    def __str__(self) -> str:
        return f"{self.nombre} <{self.email}>"


class Cliente(Usuario):
    """Persona que se registra para reservar paquetes."""

    ROL = "CLIENTE"

    def __init__(self, nombre: str, rut: str, email: str, password_hash: str,
                 telefono: str = "", id: int | None = None):
        super().__init__(nombre, rut, email, password_hash, id)
        self.telefono = telefono

    @property
    def telefono(self) -> str:
        return self._telefono

    @telefono.setter
    def telefono(self, valor: str) -> None:
        self._telefono = str(valor or "").strip()

    def obtener_permisos(self) -> list[str]:
        return ["ver_paquetes", "reservar", "ver_historial", "cancelar_reserva"]


class Administrador(Usuario):
    """Personal de la agencia que gestiona el catálogo."""

    ROL = "ADMINISTRADOR"

    def obtener_permisos(self) -> list[str]:
        return ["gestionar_destinos", "gestionar_paquetes", "ver_reservas", "ver_paquetes",
                "ver_auditoria"]
