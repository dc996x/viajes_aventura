"""Clase Destino: lugar turístico que puede formar parte de varios paquetes."""
from decimal import Decimal

from app.modelo.utilidades import a_decimal, texto_obligatorio


class Destino:
    def __init__(self, nombre: str, pais: str, ciudad: str, costo_base,
                 descripcion: str = "", id: int | None = None):
        self._id = id
        self.nombre = nombre
        self.pais = pais
        self.ciudad = ciudad
        self.descripcion = descripcion
        self.costo_base = costo_base

    @property
    def id(self) -> int | None:
        return self._id

    @id.setter
    def id(self, valor: int) -> None:
        if self._id is not None:
            raise ValueError("El id de un destino no se puede cambiar.")
        self._id = int(valor)

    @property
    def nombre(self) -> str:
        return self._nombre

    @nombre.setter
    def nombre(self, valor: str) -> None:
        self._nombre = texto_obligatorio(valor, "nombre", 100)

    @property
    def pais(self) -> str:
        return self._pais

    @pais.setter
    def pais(self, valor: str) -> None:
        self._pais = texto_obligatorio(valor, "país", 60)

    @property
    def ciudad(self) -> str:
        return self._ciudad

    @ciudad.setter
    def ciudad(self, valor: str) -> None:
        self._ciudad = texto_obligatorio(valor, "ciudad", 60)

    @property
    def descripcion(self) -> str:
        return self._descripcion

    @descripcion.setter
    def descripcion(self, valor: str) -> None:
        self._descripcion = str(valor or "").strip()

    @property
    def costo_base(self) -> Decimal:
        return self._costo_base

    @costo_base.setter
    def costo_base(self, valor) -> None:
        costo = a_decimal(valor, "costo base")
        if costo <= 0:
            raise ValueError("El costo base debe ser mayor que cero.")
        self._costo_base = costo

    def __eq__(self, otro) -> bool:
        if not isinstance(otro, Destino):
            return NotImplemented
        if self.id is not None and otro.id is not None:
            return self.id == otro.id
        return self is otro

    def __hash__(self) -> int:
        return hash(self.id) if self.id is not None else id(self)

    def __str__(self) -> str:
        return f"{self.nombre} ({self.ciudad}, {self.pais})"
