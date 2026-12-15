"""Clase PaqueteTuristico: combina destinos y concentra las reglas de costo y cupos."""
from datetime import date
from decimal import Decimal, ROUND_HALF_UP

from app.modelo.destino import Destino
from app.modelo.utilidades import DOS_DECIMALES, a_decimal, texto_obligatorio


class PaqueteTuristico:
    def __init__(self, nombre: str, fecha_inicio: date, fecha_fin: date, cupos_totales: int,
                 cargo_agencia=Decimal("10"), destinos: list[Destino] | None = None,
                 cupos_reservados: int = 0, id: int | None = None):
        self._id = id
        self.nombre = nombre
        self.definir_fechas(fecha_inicio, fecha_fin)
        if int(cupos_reservados) < 0:
            raise ValueError("Los cupos reservados no pueden ser negativos.")
        self._cupos_reservados = int(cupos_reservados)
        self.cupos_totales = cupos_totales
        self.cargo_agencia = cargo_agencia
        self._destinos: list[Destino] = []  # agregación: lista privada
        for destino in destinos or []:
            self.agregar_destino(destino)

    # --- Propiedades ---
    @property
    def id(self) -> int | None:
        return self._id

    @id.setter
    def id(self, valor: int) -> None:
        if self._id is not None:
            raise ValueError("El id de un paquete no se puede cambiar.")
        self._id = int(valor)

    @property
    def nombre(self) -> str:
        return self._nombre

    @nombre.setter
    def nombre(self, valor: str) -> None:
        self._nombre = texto_obligatorio(valor, "nombre", 100)

    @property
    def fecha_inicio(self) -> date:
        return self._fecha_inicio

    @property
    def fecha_fin(self) -> date:
        return self._fecha_fin

    def definir_fechas(self, inicio: date, fin: date) -> None:
        """Las fechas se validan juntas porque dependen una de otra."""
        if not isinstance(inicio, date) or not isinstance(fin, date):
            raise ValueError("Las fechas del paquete son obligatorias.")
        if fin < inicio:
            raise ValueError("La fecha de término no puede ser anterior a la de inicio.")
        self._fecha_inicio = inicio
        self._fecha_fin = fin

    @property
    def cupos_totales(self) -> int:
        return self._cupos_totales

    @cupos_totales.setter
    def cupos_totales(self, valor: int) -> None:
        cupos = int(valor)
        if cupos <= 0:
            raise ValueError("Los cupos deben ser mayores que cero.")
        if cupos < self._cupos_reservados:
            raise ValueError(
                f"No se pueden dejar {cupos} cupos: ya hay {self._cupos_reservados} reservados.")
        self._cupos_totales = cupos

    @property
    def cupos_reservados(self) -> int:
        """Solo lectura: cambia únicamente al reservar o cancelar."""
        return self._cupos_reservados

    @property
    def cargo_agencia(self) -> Decimal:
        return self._cargo_agencia

    @cargo_agencia.setter
    def cargo_agencia(self, valor) -> None:
        cargo = a_decimal(valor, "cargo de la agencia")
        if not Decimal("0") <= cargo <= Decimal("100"):
            raise ValueError("El cargo de la agencia debe estar entre 0 y 100 %.")
        self._cargo_agencia = cargo

    @property
    def destinos(self) -> tuple[Destino, ...]:
        """Se devuelve una tupla para que nadie modifique la lista desde fuera."""
        return tuple(self._destinos)

    # --- Comportamiento ---
    def agregar_destino(self, destino: Destino) -> None:
        if not isinstance(destino, Destino):
            raise TypeError("Solo se pueden agregar objetos Destino.")
        if destino in self._destinos:
            raise ValueError(f"El destino '{destino.nombre}' ya está en el paquete.")
        self._destinos.append(destino)

    def quitar_destino(self, destino: Destino) -> None:
        if destino not in self._destinos:
            raise ValueError(f"El destino '{destino.nombre}' no está en el paquete.")
        self._destinos.remove(destino)

    def calcular_costo(self) -> Decimal:
        """Costo por persona = suma de costos base x (1 + cargo/100). RF-13."""
        subtotal = sum((d.costo_base for d in self._destinos), Decimal("0"))
        factor = Decimal("1") + self._cargo_agencia / Decimal("100")
        return (subtotal * factor).quantize(DOS_DECIMALES, rounding=ROUND_HALF_UP)

    def cupos_disponibles(self) -> int:
        return self._cupos_totales - self._cupos_reservados

    def esta_vigente(self, hoy: date | None = None) -> bool:
        """Un paquete deja de ofrecerse cuando su fecha de inicio ya pasó. RF-16."""
        return self._fecha_inicio > (hoy or date.today())

    def esta_disponible(self, personas: int = 1, hoy: date | None = None) -> bool:
        return personas > 0 and self.esta_vigente(hoy) and self.cupos_disponibles() >= personas

    def __str__(self) -> str:
        return f"{self.nombre} ({self._fecha_inicio:%d-%m-%Y} al {self._fecha_fin:%d-%m-%Y})"
