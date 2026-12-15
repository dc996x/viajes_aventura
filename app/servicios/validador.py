"""Validación centralizada de los datos ingresados por el usuario (RNF-04, RNF-05).

Todos los métodos son estáticos: reciben texto de la interfaz y devuelven el
valor limpio y convertido, o lanzan ErrorValidacion con un mensaje claro.
"""
import re
import unicodedata
from datetime import date, datetime
from decimal import Decimal, InvalidOperation

from app.servicios.excepciones import ErrorValidacion

PATRON_EMAIL = re.compile(r"^[\w.+-]+@[\w-]+(\.[\w-]+)+$")

# Palabras base de las contraseñas más usadas (se comparan sin números ni símbolos,
# así 'Clave123', 'clave2024!' y 'CLAVE.1' se rechazan por igual).
PALABRAS_DEBILES = {
    "password", "passwrd", "pass", "contrasena", "clave", "secreto", "qwerty", "qwertyuiop",
    "asdf", "asdfgh", "zxcvbnm", "abc", "abcd", "abcde", "abcdef", "admin", "administrador",
    "root", "usuario", "user", "login", "bienvenido", "welcome", "hola", "holamundo",
    "iloveyou", "teamo", "chile", "santiago", "colocolo", "universidad", "inacap", "viajes",
    "aventura", "viajesaventura", "temporal", "cambiar", "cambiame", "prueba", "test", "qaz",
    "qazwsx", "wsx", "monkey", "dragon", "football", "futbol", "superman", "batman",
}


def _sin_tildes(texto: str) -> str:
    normal = unicodedata.normalize("NFKD", texto.lower())
    return "".join(c for c in normal if not unicodedata.combining(c))


def _es_predecible(clave: str) -> bool:
    letras = "".join(c for c in _sin_tildes(clave) if c.isalpha())
    return (letras in PALABRAS_DEBILES
            or len(letras) < 3                      # '1234567a', '20242024ab'
            or len(set(clave.lower())) < 5)         # 'aaaa1111', 'abab1212'


def _fragmentos_personales(datos: tuple) -> set[str]:
    """Partes del nombre, email y RUT con 4 o más caracteres."""
    fragmentos = set()
    for dato in datos:
        texto = _sin_tildes(str(dato or ""))
        texto = texto.split("@")[0]                 # del email, solo la parte local
        for parte in re.split(r"[\s._+\-]+", texto):
            parte = parte.replace(".", "")
            if len(parte) >= 4:
                fragmentos.add(parte)
    return fragmentos
PATRON_TELEFONO = re.compile(r"^\+?[\d ]{8,15}$")
FORMATOS_FECHA = ("%d-%m-%Y", "%d/%m/%Y", "%Y-%m-%d")


class Validador:

    @staticmethod
    def requerido(valor, campo: str, largo_maximo: int = 255) -> str:
        texto = str(valor or "").strip()
        if not texto:
            raise ErrorValidacion(f"El campo '{campo}' es obligatorio.")
        if len(texto) > largo_maximo:
            raise ErrorValidacion(f"El campo '{campo}' admite como máximo {largo_maximo} caracteres.")
        return texto

    @staticmethod
    def validar_email(email: str) -> str:
        texto = Validador.requerido(email, "email", 120).lower()
        if not PATRON_EMAIL.match(texto):
            raise ErrorValidacion("El email no tiene un formato válido (ej.: nombre@dominio.cl).")
        return texto

    @staticmethod
    def validar_rut(rut: str) -> str:
        """Valida un RUT chileno con su dígito verificador (módulo 11).

        Acepta '12.345.678-5', '12345678-5' o '123456785' y devuelve '12345678-5'.
        """
        texto = Validador.requerido(rut, "RUT", 12).upper().replace(".", "").replace(" ", "")
        if "-" not in texto and len(texto) >= 2:
            texto = f"{texto[:-1]}-{texto[-1]}"
        if not re.fullmatch(r"\d{7,8}-[\dK]", texto):
            raise ErrorValidacion("El RUT debe tener el formato 12345678-9.")
        cuerpo, dv = texto.split("-")
        suma, factor = 0, 2
        for digito in reversed(cuerpo):
            suma += int(digito) * factor
            factor = 2 if factor == 7 else factor + 1
        resto = 11 - (suma % 11)
        esperado = {11: "0", 10: "K"}.get(resto, str(resto))
        if dv != esperado:
            raise ErrorValidacion("El RUT ingresado no es válido (dígito verificador incorrecto).")
        return texto

    @staticmethod
    def validar_password(clave: str, datos_personales: tuple = ()) -> str:
        """Política de contraseñas (RNF-04), basada en NIST SP 800-63B.

        datos_personales: nombre, email y RUT del usuario, que no deben aparecer en la clave.
        """
        if not clave or len(clave) < 8:
            raise ErrorValidacion("La contraseña debe tener al menos 8 caracteres.")
        if len(clave.encode("utf-8")) > 72:
            # bcrypt solo procesa los primeros 72 bytes: el resto se ignoraría en silencio
            raise ErrorValidacion("La contraseña no puede superar los 72 caracteres.")
        if clave != clave.strip():
            raise ErrorValidacion("La contraseña no puede empezar ni terminar con espacios.")
        if not re.search(r"[^\W\d_]", clave) or not re.search(r"\d", clave):
            raise ErrorValidacion("La contraseña debe incluir al menos una letra y un número.")
        if _es_predecible(clave):
            raise ErrorValidacion(
                "La contraseña es demasiado común o predecible (por ejemplo 'Clave123' o "
                "'Password1'). Combine palabras poco relacionadas, números y símbolos.")
        for fragmento in _fragmentos_personales(datos_personales):
            if fragmento in _sin_tildes(clave):
                raise ErrorValidacion("La contraseña no puede contener su nombre, email ni RUT.")
        return clave

    @staticmethod
    def validar_telefono(telefono: str) -> str:
        """Opcional: si viene vacío se acepta."""
        texto = str(telefono or "").strip()
        if texto and not PATRON_TELEFONO.match(texto):
            raise ErrorValidacion("El teléfono solo puede tener dígitos (8 a 15) y un '+' inicial.")
        return texto

    @staticmethod
    def validar_monto(valor, campo: str) -> Decimal:
        """Acepta '150000', '150.000', '150000.50' o '150.000,50' y exige un valor > 0."""
        texto = Validador.requerido(valor, campo).replace("$", "").replace(" ", "")
        if "," in texto:
            texto = texto.replace(".", "").replace(",", ".")
        elif texto.count(".") > 1 or re.fullmatch(r"\d{1,3}(\.\d{3})+", texto):
            texto = texto.replace(".", "")  # puntos usados como separador de miles
        try:
            monto = Decimal(texto)
        except InvalidOperation:
            raise ErrorValidacion(f"El campo '{campo}' debe ser un número.") from None
        if not monto.is_finite() or monto <= 0:
            raise ErrorValidacion(f"El campo '{campo}' debe ser mayor que cero.")
        if monto >= Decimal("10000000000"):
            raise ErrorValidacion(f"El campo '{campo}' es demasiado grande.")
        return monto

    @staticmethod
    def validar_entero_positivo(valor, campo: str, maximo: int = 10_000) -> int:
        texto = Validador.requerido(valor, campo)
        if not texto.isdigit():
            raise ErrorValidacion(f"El campo '{campo}' debe ser un número entero.")
        numero = int(texto)
        if not 0 < numero <= maximo:
            raise ErrorValidacion(f"El campo '{campo}' debe estar entre 1 y {maximo}.")
        return numero

    @staticmethod
    def validar_porcentaje(valor, campo: str = "cargo de la agencia") -> Decimal:
        texto = Validador.requerido(valor, campo).replace("%", "").replace(",", ".").strip()
        try:
            porcentaje = Decimal(texto)
        except InvalidOperation:
            raise ErrorValidacion(f"El campo '{campo}' debe ser un número.") from None
        if not porcentaje.is_finite() or not Decimal("0") <= porcentaje <= Decimal("100"):
            raise ErrorValidacion(f"El campo '{campo}' debe estar entre 0 y 100.")
        return porcentaje

    @staticmethod
    def validar_fecha(valor, campo: str) -> date:
        texto = Validador.requerido(valor, campo)
        for formato in FORMATOS_FECHA:
            try:
                return datetime.strptime(texto, formato).date()
            except ValueError:
                continue
        raise ErrorValidacion(f"El campo '{campo}' debe tener el formato DD-MM-AAAA.")

    @staticmethod
    def validar_rango_fechas(inicio: date, fin: date, permitir_pasado: bool = False) -> None:
        if fin < inicio:
            raise ErrorValidacion("La fecha de término no puede ser anterior a la de inicio.")
        if not permitir_pasado and inicio <= date.today():
            raise ErrorValidacion("La fecha de inicio debe ser posterior a hoy.")
