"""Persistencia de reservas con control transaccional de cupos (RNF-07)."""
from app.dao.base_dao import BaseDAO
from app.dao.conexion_bd import ErrorPersistencia
from app.modelo import Cliente, EstadoReserva, PaqueteTuristico, Reserva


class CuposInsuficientesError(ErrorPersistencia):
    """Al momento de guardar ya no quedaban cupos suficientes."""

    def __init__(self, disponibles: int):
        super().__init__(f"Solo quedan {disponibles} cupos disponibles.")
        self.disponibles = disponibles


class ReservaNoModificableError(ErrorPersistencia):
    """La reserva no existe o ya no está confirmada."""


# Columnas con alias únicos para armar Reserva + Cliente + Paquete en una sola consulta
SELECT_RESERVA = (
    "SELECT r.id, r.fecha, r.personas, r.total, r.estado, "
    "u.id AS u_id, u.nombre AS u_nombre, u.rut AS u_rut, u.email AS u_email, "
    "u.telefono AS u_telefono, "
    "p.id AS p_id, p.nombre AS p_nombre, p.fecha_inicio, p.fecha_fin, p.cupos_totales, "
    "p.cupos_reservados, p.cargo_agencia "
    "FROM reservas r "
    "JOIN usuarios u ON u.id = r.cliente_id "
    "JOIN paquetes p ON p.id = r.paquete_id "
)


class ReservaDAO(BaseDAO):

    @staticmethod
    def _a_objeto(fila: tuple, cliente: Cliente | None = None) -> Reserva:
        (id_, fecha, personas, total, estado,
         u_id, u_nombre, u_rut, u_email, u_telefono,
         p_id, p_nombre, inicio, fin, cupos_totales, cupos_reservados, cargo) = fila
        if cliente is None:
            # El hash no se consulta: para listar reservas no se necesita.
            cliente = Cliente(u_nombre, u_rut, u_email, "", u_telefono or "", id=u_id)
        paquete = PaqueteTuristico(p_nombre, inicio, fin, cupos_totales, cargo,
                                   cupos_reservados=cupos_reservados, id=p_id)
        return Reserva(cliente, paquete, personas, fecha, total, EstadoReserva(estado), id=id_)

    def insertar(self, reserva: Reserva) -> None:
        """Descuenta cupos y guarda la reserva en una sola transacción.

        SELECT ... FOR UPDATE bloquea la fila del paquete hasta el commit, así
        dos clientes que reservan al mismo tiempo no pueden sobrevender cupos.
        """
        with self._bd.transaccion() as cursor:
            cursor.execute(
                "SELECT cupos_totales - cupos_reservados FROM paquetes WHERE id = %s FOR UPDATE",
                (reserva.paquete.id,))
            fila = cursor.fetchone()
            if fila is None:
                raise ErrorPersistencia("El paquete ya no existe.")
            if fila[0] < reserva.personas:
                raise CuposInsuficientesError(fila[0])
            cursor.execute(
                "UPDATE paquetes SET cupos_reservados = cupos_reservados + %s WHERE id = %s",
                (reserva.personas, reserva.paquete.id))
            cursor.execute(
                "INSERT INTO reservas (cliente_id, paquete_id, fecha, personas, total, estado) "
                "VALUES (%s, %s, %s, %s, %s, %s) RETURNING id",
                (reserva.cliente.id, reserva.paquete.id, reserva.fecha, reserva.personas,
                 reserva.total, reserva.estado.value))
            nuevo_id = cursor.fetchone()[0]
        reserva.id = nuevo_id

    def actualizar(self, reserva: Reserva) -> None:
        """Persiste el cambio de estado. Al cancelar, libera los cupos en la misma transacción."""
        with self._bd.transaccion() as cursor:
            cursor.execute(
                "SELECT estado, personas, paquete_id FROM reservas WHERE id = %s FOR UPDATE",
                (reserva.id,))
            fila = cursor.fetchone()
            if fila is None or fila[0] != EstadoReserva.CONFIRMADA.value:
                raise ReservaNoModificableError("La reserva no existe o ya fue cancelada.")
            if reserva.estado is EstadoReserva.CANCELADA:
                _, personas, paquete_id = fila
                cursor.execute(
                    "UPDATE reservas SET estado = %s WHERE id = %s",
                    (EstadoReserva.CANCELADA.value, reserva.id))
                cursor.execute(
                    "UPDATE paquetes SET cupos_reservados = cupos_reservados - %s WHERE id = %s",
                    (personas, paquete_id))

    def eliminar(self, id: int) -> bool:
        """Solo se borran reservas canceladas: las confirmadas son historial vigente."""
        return self._ejecutar(
            "DELETE FROM reservas WHERE id = %s AND estado = 'CANCELADA'", (id,)) > 0

    def buscar_por_id(self, id: int) -> Reserva | None:
        fila = self._consultar_uno(SELECT_RESERVA + "WHERE r.id = %s", (id,))
        return self._a_objeto(fila) if fila else None

    def listar(self) -> list[Reserva]:
        return self.listar_todas()

    def listar_por_cliente(self, cliente: Cliente) -> list[Reserva]:
        """Historial del cliente, de la más reciente a la más antigua. RF-20."""
        filas = self._consultar(
            SELECT_RESERVA + "WHERE r.cliente_id = %s ORDER BY r.fecha DESC", (cliente.id,))
        return [self._a_objeto(f, cliente) for f in filas]

    def listar_todas(self, texto_cliente: str = "", paquete_id: int | None = None) -> list[Reserva]:
        """Todas las reservas, con filtros opcionales. RF-22.

        La consulta es fija: cada filtro se desactiva con un parámetro vacío/NULL
        en vez de armar el WHERE concatenando texto.
        """
        patron = f"%{texto_cliente.strip()}%"
        filas = self._consultar(
            SELECT_RESERVA
            + "WHERE (%s = '' OR u.nombre ILIKE %s OR u.rut ILIKE %s OR u.email ILIKE %s) "
            "AND (%s::integer IS NULL OR r.paquete_id = %s) ORDER BY r.fecha DESC",
            (texto_cliente.strip(), patron, patron, patron, paquete_id, paquete_id))
        return [self._a_objeto(f) for f in filas]
