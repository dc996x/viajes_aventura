"""Reservas de paquetes, historial y cancelación. RF-17 a RF-22."""
from decimal import Decimal

from app.dao.paquete_dao import PaqueteDAO
from app.dao.reserva_dao import CuposInsuficientesError, ReservaDAO, ReservaNoModificableError
from app.modelo import Cliente, PaqueteTuristico, Reserva
from app.servicios.auth_service import AuthService
from app.servicios.excepciones import ErrorNegocio, ErrorPermiso, ErrorValidacion
from app.servicios.validador import Validador

MAX_PERSONAS_POR_RESERVA = 20


class ReservaService:
    def __init__(self, auth: AuthService, reserva_dao: ReservaDAO | None = None,
                 paquete_dao: PaqueteDAO | None = None):
        self._auth = auth
        self._dao = reserva_dao or ReservaDAO()
        self._paquete_dao = paquete_dao or PaqueteDAO()

    def _cliente_actual(self, permiso: str) -> Cliente:
        usuario = self._auth.exigir_permiso(permiso)
        if not isinstance(usuario, Cliente):
            raise ErrorPermiso("Solo los clientes pueden realizar reservas.")
        return usuario

    def _paquete_reservable(self, paquete_id: int, personas: int) -> PaqueteTuristico:
        paquete = self._paquete_dao.buscar_por_id(paquete_id)
        if paquete is None:
            raise ErrorNegocio("El paquete seleccionado ya no existe.")
        if not paquete.esta_vigente():
            raise ErrorNegocio("El paquete ya no está disponible: su fecha de inicio pasó.")
        if not paquete.destinos:
            raise ErrorNegocio("El paquete no tiene destinos asignados y no se puede reservar.")
        if paquete.cupos_disponibles() < personas:
            raise ErrorNegocio(
                f"No hay cupos suficientes: quedan {paquete.cupos_disponibles()} disponibles.")
        return paquete

    def cotizar(self, paquete_id: int, personas) -> Decimal:
        """Total que pagaría el cliente, para mostrarlo antes de confirmar."""
        cliente = self._cliente_actual("reservar")
        cantidad = Validador.validar_entero_positivo(personas, "personas", MAX_PERSONAS_POR_RESERVA)
        paquete = self._paquete_reservable(paquete_id, cantidad)
        return Reserva(cliente, paquete, cantidad).total

    def reservar(self, paquete_id: int, personas) -> Reserva:
        cliente = self._cliente_actual("reservar")
        cantidad = Validador.validar_entero_positivo(personas, "personas", MAX_PERSONAS_POR_RESERVA)
        paquete = self._paquete_reservable(paquete_id, cantidad)
        reserva = Reserva(cliente, paquete, cantidad)
        try:
            self._dao.insertar(reserva)  # la transacción vuelve a verificar los cupos
        except CuposInsuficientesError as error:
            raise ErrorNegocio(
                f"Otro cliente reservó antes: solo quedan {error.disponibles} cupos.") from None
        return reserva

    def cancelar(self, reserva_id: int) -> Reserva:
        cliente = self._cliente_actual("cancelar_reserva")
        reserva = self._dao.buscar_por_id(reserva_id)
        if reserva is None or reserva.cliente.id != cliente.id:
            raise ErrorValidacion("La reserva no existe.")
        if not reserva.esta_activa():
            raise ErrorNegocio("La reserva ya estaba cancelada.")
        if not reserva.paquete.esta_vigente():
            raise ErrorNegocio("No se puede cancelar: el viaje ya comenzó o terminó.")
        reserva.cancelar()
        try:
            self._dao.actualizar(reserva)
        except ReservaNoModificableError:
            raise ErrorNegocio("La reserva ya había sido cancelada.") from None
        return reserva

    def historial(self) -> list[Reserva]:
        cliente = self._cliente_actual("ver_historial")
        return self._dao.listar_por_cliente(cliente)

    def listar_todas(self, texto_cliente: str = "", paquete_id: int | None = None) -> list[Reserva]:
        self._auth.exigir_permiso("ver_reservas")
        return self._dao.listar_todas(texto_cliente, paquete_id)
