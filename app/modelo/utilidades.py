"""Funciones de apoyo para que las clases del modelo protejan su estado."""
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP

DOS_DECIMALES = Decimal("0.01")


def texto_obligatorio(valor, campo: str, largo_maximo: int) -> str:
    """Devuelve el texto sin espacios extremos o lanza ValueError si es inválido."""
    texto = str(valor or "").strip()
    if not texto:
        raise ValueError(f"El campo '{campo}' es obligatorio.")
    if len(texto) > largo_maximo:
        raise ValueError(f"El campo '{campo}' admite como máximo {largo_maximo} caracteres.")
    return texto


def a_decimal(valor, campo: str) -> Decimal:
    """Convierte a Decimal con 2 decimales. Se usa Decimal y no float para dinero."""
    try:
        numero = Decimal(str(valor))
    except (InvalidOperation, ValueError, TypeError):
        raise ValueError(f"El campo '{campo}' debe ser un número.") from None
    if not numero.is_finite():
        raise ValueError(f"El campo '{campo}' debe ser un número.")
    return numero.quantize(DOS_DECIMALES, rounding=ROUND_HALF_UP)
