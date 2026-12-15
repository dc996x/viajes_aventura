"""Persistencia de paquetes turísticos y de su relación con los destinos."""
from collections import defaultdict

from app.dao.base_dao import BaseDAO
from app.modelo import Destino, PaqueteTuristico

# SQL 100 % fijo: los datos del usuario solo viajan como parámetros %s (RNF-02)
SELECT_PAQUETE = ("SELECT p.id, p.nombre, p.fecha_inicio, p.fecha_fin, p.cupos_totales, "
                  "p.cupos_reservados, p.cargo_agencia FROM paquetes p ")
ORDEN = "ORDER BY p.fecha_inicio, p.nombre"
SQL_TODOS = SELECT_PAQUETE + ORDEN
SQL_POR_ID = SELECT_PAQUETE + "WHERE p.id = %s"
SQL_DISPONIBLES = (SELECT_PAQUETE + "WHERE p.fecha_inicio > CURRENT_DATE "
                   "AND p.cupos_reservados < p.cupos_totales " + ORDEN)


class PaqueteDAO(BaseDAO):

    # --- Conversión fila <-> objeto ---
    @staticmethod
    def _a_objeto(fila: tuple, destinos: list[Destino]) -> PaqueteTuristico:
        id_, nombre, inicio, fin, cupos_totales, cupos_reservados, cargo = fila
        return PaqueteTuristico(nombre, inicio, fin, cupos_totales, cargo, destinos,
                                cupos_reservados=cupos_reservados, id=id_)

    def _destinos_por_paquete(self, ids_paquete: list[int]) -> dict[int, list[Destino]]:
        """Carga los destinos de varios paquetes en UNA consulta (evita N+1 consultas)."""
        resultado: dict[int, list[Destino]] = defaultdict(list)
        if not ids_paquete:
            return resultado
        filas = self._consultar(
            "SELECT pd.paquete_id, d.id, d.nombre, d.pais, d.ciudad, d.descripcion, d.costo_base "
            "FROM paquete_destino pd JOIN destinos d ON d.id = pd.destino_id "
            "WHERE pd.paquete_id = ANY(%s) ORDER BY d.nombre", (list(ids_paquete),))
        for paquete_id, id_, nombre, pais, ciudad, descripcion, costo in filas:
            resultado[paquete_id].append(Destino(nombre, pais, ciudad, costo, descripcion, id=id_))
        return resultado

    def _listar(self, sql: str, parametros: tuple = ()) -> list[PaqueteTuristico]:
        """sql es siempre una de las constantes SQL_* de este módulo, nunca texto del usuario."""
        filas = self._consultar(sql, parametros)
        destinos = self._destinos_por_paquete([f[0] for f in filas])
        return [self._a_objeto(f, destinos[f[0]]) for f in filas]

    # --- CRUD ---
    def insertar(self, paquete: PaqueteTuristico) -> None:
        """Guarda el paquete y sus destinos en una sola transacción."""
        with self._bd.transaccion() as cursor:
            cursor.execute(
                "INSERT INTO paquetes (nombre, fecha_inicio, fecha_fin, cupos_totales, "
                "cupos_reservados, cargo_agencia) VALUES (%s, %s, %s, %s, %s, %s) RETURNING id",
                (paquete.nombre, paquete.fecha_inicio, paquete.fecha_fin, paquete.cupos_totales,
                 paquete.cupos_reservados, paquete.cargo_agencia))
            nuevo_id = cursor.fetchone()[0]
            self._guardar_destinos(cursor, nuevo_id, paquete)
        paquete.id = nuevo_id  # solo se asigna si la transacción se confirmó

    def actualizar(self, paquete: PaqueteTuristico) -> None:
        """Actualiza datos y destinos. Los cupos reservados no se tocan aquí."""
        with self._bd.transaccion() as cursor:
            cursor.execute(
                "UPDATE paquetes SET nombre = %s, fecha_inicio = %s, fecha_fin = %s, "
                "cupos_totales = %s, cargo_agencia = %s WHERE id = %s",
                (paquete.nombre, paquete.fecha_inicio, paquete.fecha_fin,
                 paquete.cupos_totales, paquete.cargo_agencia, paquete.id))
            cursor.execute("DELETE FROM paquete_destino WHERE paquete_id = %s", (paquete.id,))
            self._guardar_destinos(cursor, paquete.id, paquete)

    @staticmethod
    def _guardar_destinos(cursor, paquete_id: int, paquete: PaqueteTuristico) -> None:
        for destino in paquete.destinos:
            cursor.execute(
                "INSERT INTO paquete_destino (paquete_id, destino_id) VALUES (%s, %s)",
                (paquete_id, destino.id))

    def eliminar(self, id: int) -> bool:
        """Borra el paquete y su historial de reservas CANCELADAS.

        Si quedara alguna reserva CONFIRMADA, la clave foránea (ON DELETE RESTRICT)
        impide el borrado: es una segunda barrera además de la regla del servicio.
        """
        with self._bd.transaccion() as cursor:
            cursor.execute(
                "DELETE FROM reservas WHERE paquete_id = %s AND estado = 'CANCELADA'", (id,))
            cursor.execute("DELETE FROM paquetes WHERE id = %s", (id,))
            return cursor.rowcount > 0

    def buscar_por_id(self, id: int) -> PaqueteTuristico | None:
        paquetes = self._listar(SQL_POR_ID, (id,))
        return paquetes[0] if paquetes else None

    def listar(self) -> list[PaqueteTuristico]:
        return self._listar(SQL_TODOS)

    def listar_disponibles(self) -> list[PaqueteTuristico]:
        """Paquetes vigentes y con cupos, los que puede ver un cliente. RF-14, RF-16."""
        return self._listar(SQL_DISPONIBLES)

    def tiene_reservas_activas(self, id: int) -> bool:
        fila = self._consultar_uno(
            "SELECT EXISTS (SELECT 1 FROM reservas WHERE paquete_id = %s "
            "AND estado = 'CONFIRMADA')", (id,))
        return bool(fila[0])
