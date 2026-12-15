"""Gestión de paquetes turísticos. RF-11 a RF-16."""
from datetime import date
from decimal import Decimal

from app.dao.destino_dao import DestinoDAO
from app.dao.paquete_dao import PaqueteDAO
from app.modelo import Destino, PaqueteTuristico
from app.servicios.auth_service import AuthService
from app.servicios.excepciones import ErrorNegocio, ErrorValidacion
from app.servicios.validador import Validador

PERMISO = "gestionar_paquetes"


class PaqueteService:
    def __init__(self, auth: AuthService, paquete_dao: PaqueteDAO | None = None,
                 destino_dao: DestinoDAO | None = None):
        self._auth = auth
        self._dao = paquete_dao or PaqueteDAO()
        self._destino_dao = destino_dao or DestinoDAO()

    def _validar(self, nombre, fecha_inicio, fecha_fin, cupos, cargo, ids_destinos) -> dict:
        datos = {
            "nombre": Validador.requerido(nombre, "nombre", 100),
            "inicio": Validador.validar_fecha(fecha_inicio, "fecha de inicio"),
            "fin": Validador.validar_fecha(fecha_fin, "fecha de término"),
            "cupos": Validador.validar_entero_positivo(cupos, "cupos"),
            "cargo": Validador.validar_porcentaje(cargo),
        }
        Validador.validar_rango_fechas(datos["inicio"], datos["fin"])
        datos["destinos"] = self._cargar_destinos(ids_destinos)
        return datos

    def _cargar_destinos(self, ids_destinos) -> list[Destino]:
        ids = list(dict.fromkeys(int(i) for i in ids_destinos or []))  # sin repetidos
        if not ids:
            raise ErrorValidacion("Seleccione al menos un destino para el paquete.")
        destinos = []
        for id_ in ids:
            destino = self._destino_dao.buscar_por_id(id_)
            if destino is None:
                raise ErrorValidacion("Uno de los destinos seleccionados ya no existe.")
            destinos.append(destino)
        return destinos

    def crear(self, nombre, fecha_inicio, fecha_fin, cupos, cargo, ids_destinos) -> PaqueteTuristico:
        self._auth.exigir_permiso(PERMISO)
        d = self._validar(nombre, fecha_inicio, fecha_fin, cupos, cargo, ids_destinos)
        paquete = PaqueteTuristico(d["nombre"], d["inicio"], d["fin"], d["cupos"], d["cargo"],
                                   d["destinos"])
        self._dao.insertar(paquete)
        return paquete

    def actualizar(self, id: int, nombre, fecha_inicio, fecha_fin, cupos, cargo,
                   ids_destinos) -> PaqueteTuristico:
        self._auth.exigir_permiso(PERMISO)
        paquete = self._obtener(id)
        d = self._validar(nombre, fecha_inicio, fecha_fin, cupos, cargo, ids_destinos)
        try:
            paquete.nombre = d["nombre"]
            paquete.definir_fechas(d["inicio"], d["fin"])
            paquete.cupos_totales = d["cupos"]  # el modelo impide bajar de los ya reservados
            paquete.cargo_agencia = d["cargo"]
        except ValueError as error:
            raise ErrorValidacion(str(error)) from None
        for destino in paquete.destinos:
            paquete.quitar_destino(destino)
        for destino in d["destinos"]:
            paquete.agregar_destino(destino)
        self._dao.actualizar(paquete)
        return paquete

    def eliminar(self, id: int) -> None:
        self._auth.exigir_permiso(PERMISO)
        self._obtener(id)
        if self._dao.tiene_reservas_activas(id):
            raise ErrorNegocio("No se puede eliminar: el paquete tiene reservas activas.")
        self._dao.eliminar(id)

    def listar(self) -> list[PaqueteTuristico]:
        self._auth.exigir_permiso(PERMISO)
        return self._dao.listar()

    def listar_disponibles(self) -> list[PaqueteTuristico]:
        self._auth.exigir_permiso("ver_paquetes")
        return self._dao.listar_disponibles()

    def calcular_costo_preliminar(self, ids_destinos, cargo) -> Decimal:
        """Costo por persona para mostrar en el formulario antes de guardar."""
        try:
            destinos = self._cargar_destinos(ids_destinos)
            cargo = Validador.validar_porcentaje(cargo)
        except ErrorValidacion:
            return Decimal("0")
        # Se reutiliza la regla del modelo en vez de duplicar la fórmula
        borrador = PaqueteTuristico("borrador", date.today(), date.today(), 1, cargo, destinos)
        return borrador.calcular_costo()

    def _obtener(self, id: int) -> PaqueteTuristico:
        paquete = self._dao.buscar_por_id(id)
        if paquete is None:
            raise ErrorValidacion("El paquete seleccionado ya no existe.")
        return paquete
