"""Clases Reserva y EstadoReserva."""
from datetime import datetime
from decimal import Decimal, ROUND_HALF_UP
from enum import Enum

from app.modelo.paquete_turistico import PaqueteTuristico
from app.modelo.usuario import Cliente
from app.modelo.utilidades import DOS_DECIMALES, a_decimal


class EstadoReserva(Enum):
    CONFIRMADA = "CONFIRMADA"
    CANCELADA = "CANCELADA"


class Reserva:
    """Une un cliente con un paquete. El total queda congelado al reservar."""

    def __init__(self, cliente: Cliente, paquete: PaqueteTuristico, personas: int,
                 fecha: datetime | None = None, total=None,
                 estado: EstadoReserva = EstadoReserva.CONFIRMADA, id: int | None = None):
        if not isinstance(cliente, Cliente):
            raise TypeError("Una reserva debe pertenecer a un Cliente.")
        if not isinstance(paquete, PaqueteTuristico):
            raise TypeError("Una reserva debe ser de un PaqueteTuristico.")
        self._id = id
        self._cliente = cliente
        self._paquete = paquete
        self._personas = self._validar_personas(personas)
        self._fecha = fecha or datetime.now()
        self._estado = EstadoReserva(estado)
        # Si viene de la base, se respeta el total histórico; si es nueva, se calcula.
        self._total = a_decimal(total, "total") if total is not None else self.calcular_total()

    @staticmethod
    def _validar_personas(personas) -> int:
        try:
            cantidad = int(personas)
        except (TypeError, ValueError):
            raise ValueError("La cantidad de personas debe ser un número entero.") from None
        if cantidad <= 0:
            raise ValueError("La cantidad de personas debe ser mayor que cero.")
        return cantidad

    @property
    def id(self) -> int | None:
        return self._id

    @id.setter
    def id(self, valor: int) -> None:
        if self._id is not None:
            raise ValueError("El id de una reserva no se puede cambiar.")
        self._id = int(valor)

    @property
    def cliente(self) -> Cliente:
        return self._cliente

    @property
    def paquete(self) -> PaqueteTuristico:
        return self._paquete

    @property
    def personas(self) -> int:
        return self._personas

    @property
    def fecha(self) -> datetime:
        return self._fecha

    @property
    def total(self) -> Decimal:
        return self._total

    @property
    def estado(self) -> EstadoReserva:
        return self._estado

    def esta_activa(self) -> bool:
        return self._estado is EstadoReserva.CONFIRMADA

    def calcular_total(self) -> Decimal:
        """Total = costo por persona del paquete x cantidad de personas. RF-19."""
        total = self._paquete.calcular_costo() * self._personas
        return total.quantize(DOS_DECIMALES, rounding=ROUND_HALF_UP)

    def cancelar(self) -> None:
        if not self.esta_activa():
            raise ValueError("La reserva ya estaba cancelada.")
        self._estado = EstadoReserva.CANCELADA

    def __str__(self) -> str:
        return f"Reserva #{self.id} - {self.paquete.nombre} ({self.personas} pers.)"
