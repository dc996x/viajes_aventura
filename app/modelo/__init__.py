"""Capa de modelo: clases del dominio (ver diagrama de clases, sección 2.5)."""
from app.modelo.usuario import Usuario, Cliente, Administrador
from app.modelo.destino import Destino
from app.modelo.paquete_turistico import PaqueteTuristico
from app.modelo.reserva import Reserva, EstadoReserva

__all__ = [
    "Usuario", "Cliente", "Administrador",
    "Destino", "PaqueteTuristico", "Reserva", "EstadoReserva",
]
