"""Autenticación y sesión: registro, login, cambio de contraseña y expiración.

RF-01 a RF-05, RNF-01, RNF-04. Usa bcrypt, la librería de referencia para
almacenar contraseñas (recomendada por OWASP), con factor de costo 12.
"""
import math
import time

from app.dao import acceso_dao as motivos
from app.dao.acceso_dao import AccesoDAO
from app.dao.conexion_bd import ErrorIntegridad
from app.dao.usuario_dao import UsuarioDAO
from app.modelo import Cliente, Usuario
from app.servicios.excepciones import (ErrorAutenticacion, ErrorPermiso, ErrorSesionExpirada,
                                       ErrorValidacion)
from app.servicios.validador import Validador

RONDAS_BCRYPT = 12        # 2^12 iteraciones: ~0,2 s por intento en un PC actual
MAX_INTENTOS = 5          # fallos permitidos dentro de la ventana
MINUTOS_VENTANA = 15      # ventana en la que se cuentan los fallos
MINUTOS_BLOQUEO = 5       # duración del bloqueo tras el último fallo
MINUTOS_SESION = 15       # inactividad máxima antes de cerrar la sesión
MENSAJE_FALLO = "Email o contraseña incorrectos."


class AuthService:
    def __init__(self, usuario_dao: UsuarioDAO | None = None, acceso_dao: AccesoDAO | None = None,
                 reloj=time.monotonic):
        self._usuarios = usuario_dao or UsuarioDAO()
        self._accesos = acceso_dao or AccesoDAO()
        self._reloj = reloj                      # inyectable para probar la expiración
        self._usuario_actual: Usuario | None = None
        self._ultima_actividad = 0.0
        self._ficticio: Cliente | None = None

    @property
    def usuario_actual(self) -> Usuario | None:
        return self._usuario_actual

    # --- Hash de contraseñas ---
    @staticmethod
    def generar_hash(clave: str) -> str:
        """Hash bcrypt con salt aleatorio. La clave original nunca se guarda (RNF-01)."""
        import bcrypt
        return bcrypt.hashpw(clave.encode("utf-8"),
                             bcrypt.gensalt(rounds=RONDAS_BCRYPT)).decode("utf-8")

    @staticmethod
    def necesita_rehash(hash_guardado: str) -> bool:
        """True si el hash usa un costo menor al actual (formato $2b$<costo>$...)."""
        try:
            return int(hash_guardado.split("$")[2]) < RONDAS_BCRYPT
        except (IndexError, ValueError):
            return False

    # --- Registro ---
    def registrar(self, nombre: str, rut: str, email: str, telefono: str,
                  clave: str, confirmacion: str) -> Cliente:
        nombre = Validador.requerido(nombre, "nombre", 100)
        rut = Validador.validar_rut(rut)
        email = Validador.validar_email(email)
        telefono = Validador.validar_telefono(telefono)
        Validador.validar_password(clave, (nombre, email, rut))
        if clave != confirmacion:
            raise ErrorValidacion("La contraseña y su confirmación no coinciden.")
        if self._usuarios.existe_email(email):
            raise ErrorValidacion("Ya existe una cuenta con ese email.")
        if self._usuarios.existe_rut(rut):
            raise ErrorValidacion("Ya existe una cuenta con ese RUT.")

        cliente = Cliente(nombre, rut, email, self.generar_hash(clave), telefono)
        try:
            self._usuarios.insertar(cliente)
        except ErrorIntegridad:
            # Otro registro con el mismo email/RUT pudo entrar entre la verificación y el insert
            raise ErrorValidacion("Ya existe una cuenta con ese email o RUT.") from None
        return cliente

    # --- Inicio de sesión ---
    def iniciar_sesion(self, email: str, clave: str) -> Usuario:
        email = str(email or "").strip().lower()
        if not email or not clave:
            raise ErrorAutenticacion("Ingrese su email y contraseña.")
        try:
            email = Validador.validar_email(email)
        except ErrorValidacion:
            raise ErrorAutenticacion("Ingrese un email con formato válido.") from None

        restante = self._accesos.segundos_bloqueo(email, MAX_INTENTOS, MINUTOS_VENTANA,
                                                  MINUTOS_BLOQUEO)
        if restante > 0:
            # Durante el bloqueo ni siquiera se verifica la clave: frena la fuerza bruta
            self._accesos.registrar(email, False, motivos.BLOQUEADO)
            minutos = math.ceil(restante / 60)
            raise ErrorAutenticacion(
                f"Por seguridad, el acceso con este email está bloqueado por {minutos} minuto(s) "
                "debido a varios intentos fallidos.")

        usuario = self._usuarios.buscar_por_email(email)
        if usuario is None:
            # Se verifica igual contra un hash ficticio para que la respuesta tarde lo
            # mismo y no se pueda averiguar qué emails existen midiendo el tiempo.
            self._usuario_ficticio().verificar_password(clave)
            self._accesos.registrar(email, False, motivos.EMAIL_DESCONOCIDO)
            raise ErrorAutenticacion(MENSAJE_FALLO)
        if not usuario.verificar_password(clave):
            self._accesos.registrar(email, False, motivos.CLAVE_INCORRECTA)
            raise ErrorAutenticacion(MENSAJE_FALLO)

        self._accesos.registrar(email, True, motivos.OK)
        if self.necesita_rehash(usuario.password_hash):
            # Hash antiguo con menos rondas: se refuerza ahora que se conoce la clave
            self._guardar_hash(usuario, self.generar_hash(clave))
        self._usuario_actual = usuario
        self._ultima_actividad = self._reloj()
        return usuario

    def cerrar_sesion(self) -> None:
        self._usuario_actual = None

    # --- Sesión y permisos ---
    def sesion_expirada(self) -> bool:
        return (self._usuario_actual is not None
                and self._reloj() - self._ultima_actividad > MINUTOS_SESION * 60)

    def registrar_actividad(self) -> None:
        """La interfaz lo llama con cada tecla o clic: la inactividad se mide desde aquí."""
        if self._usuario_actual is not None and not self.sesion_expirada():
            self._ultima_actividad = self._reloj()

    def _exigir_sesion(self) -> Usuario:
        if self._usuario_actual is None:
            raise ErrorPermiso("Debe iniciar sesión.")
        if self.sesion_expirada():
            self.cerrar_sesion()
            raise ErrorSesionExpirada(
                f"Su sesión se cerró tras {MINUTOS_SESION} minutos de inactividad. "
                "Inicie sesión nuevamente.")
        self._ultima_actividad = self._reloj()
        return self._usuario_actual

    def exigir_permiso(self, permiso: str) -> Usuario:
        """Los servicios lo llaman antes de cada operación: la seguridad no depende solo de la interfaz."""
        usuario = self._exigir_sesion()
        if not usuario.tiene_permiso(permiso):
            raise ErrorPermiso("No tiene permiso para realizar esta operación.")
        return usuario

    # --- Cambio de contraseña ---
    def cambiar_password(self, actual: str, nueva: str, confirmacion: str) -> None:
        usuario = self._exigir_sesion()
        if not usuario.verificar_password(actual):
            self._accesos.registrar(usuario.email, False, motivos.CAMBIO_CLAVE_FALLIDO)
            raise ErrorAutenticacion("La contraseña actual no es correcta.")
        Validador.validar_password(nueva, (usuario.nombre, usuario.email, usuario.rut))
        if nueva != confirmacion:
            raise ErrorValidacion("La nueva contraseña y su confirmación no coinciden.")
        if nueva == actual:
            raise ErrorValidacion("La nueva contraseña debe ser distinta de la actual.")
        self._guardar_hash(usuario, self.generar_hash(nueva))
        self._accesos.registrar(usuario.email, True, motivos.CAMBIO_CLAVE)

    # --- Auditoría ---
    def listar_accesos(self, limite: int = 200) -> list:
        self.exigir_permiso("ver_auditoria")
        return self._accesos.listar(limite)

    # --- Internos ---
    def _guardar_hash(self, usuario: Usuario, nuevo_hash: str) -> None:
        self._usuarios.actualizar_password(usuario.id, nuevo_hash)
        usuario.actualizar_hash(nuevo_hash)

    def _usuario_ficticio(self) -> Cliente:
        if self._ficticio is None:
            self._ficticio = Cliente("-", "-", "-", self.generar_hash("clave-ficticia-0"))
        return self._ficticio
