"""Excepciones que la interfaz muestra al usuario con un mensaje claro."""


class ErrorAplicacion(Exception):
    """Base de los errores esperables de la aplicación."""


class ErrorValidacion(ErrorAplicacion):
    """Un dato ingresado no cumple el formato o las reglas (RNF-05)."""


class ErrorAutenticacion(ErrorAplicacion):
    """Credenciales incorrectas o cuenta bloqueada temporalmente."""


class ErrorPermiso(ErrorAplicacion):
    """El usuario actual no tiene permiso para la operación (RF-03)."""


class ErrorSesionExpirada(ErrorPermiso):
    """La sesión se cerró por inactividad."""


class ErrorNegocio(ErrorAplicacion):
    """La operación viola una regla del negocio (ej.: sin cupos, con reservas activas)."""
