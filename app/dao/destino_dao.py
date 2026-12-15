"""Persistencia de destinos."""
from app.dao.base_dao import BaseDAO
from app.modelo import Destino

# SQL 100 % fijo: los datos del usuario solo viajan como parámetros %s (RNF-02)
SELECT_DESTINO = "SELECT id, nombre, pais, ciudad, descripcion, costo_base FROM destinos "


class DestinoDAO(BaseDAO):

    @staticmethod
    def _a_objeto(fila: tuple) -> Destino:
        id_, nombre, pais, ciudad, descripcion, costo_base = fila
        return Destino(nombre, pais, ciudad, costo_base, descripcion, id=id_)

    def insertar(self, destino: Destino) -> None:
        fila = self._consultar_uno(
            "INSERT INTO destinos (nombre, pais, ciudad, descripcion, costo_base) "
            "VALUES (%s, %s, %s, %s, %s) RETURNING id",
            (destino.nombre, destino.pais, destino.ciudad, destino.descripcion, destino.costo_base),
        )
        destino.id = fila[0]

    def actualizar(self, destino: Destino) -> None:
        self._ejecutar(
            "UPDATE destinos SET nombre = %s, pais = %s, ciudad = %s, descripcion = %s, "
            "costo_base = %s WHERE id = %s",
            (destino.nombre, destino.pais, destino.ciudad, destino.descripcion,
             destino.costo_base, destino.id),
        )

    def eliminar(self, id: int) -> bool:
        return self._ejecutar("DELETE FROM destinos WHERE id = %s", (id,)) > 0

    def buscar_por_id(self, id: int) -> Destino | None:
        fila = self._consultar_uno(SELECT_DESTINO + "WHERE id = %s", (id,))
        return self._a_objeto(fila) if fila else None

    def listar(self) -> list[Destino]:
        return [self._a_objeto(f) for f in
                self._consultar(SELECT_DESTINO + "ORDER BY nombre")]

    def buscar(self, texto: str) -> list[Destino]:
        """Filtra por nombre o país, sin distinguir mayúsculas. RF-10."""
        patron = f"%{texto.strip()}%"
        return [self._a_objeto(f) for f in self._consultar(
            SELECT_DESTINO + "WHERE nombre ILIKE %s OR pais ILIKE %s ORDER BY nombre",
            (patron, patron))]

    def paquetes_donde_es_unico(self, id: int) -> list[str]:
        """Nombres de los paquetes que quedarían sin destinos si se borra este."""
        filas = self._consultar(
            "SELECT p.nombre FROM paquetes p JOIN paquete_destino pd ON pd.paquete_id = p.id "
            "WHERE pd.destino_id = %s AND (SELECT count(*) FROM paquete_destino x "
            "WHERE x.paquete_id = p.id) = 1 ORDER BY p.nombre", (id,))
        return [f[0] for f in filas]

    def tiene_reservas_activas(self, id: int) -> bool:
        """True si el destino está en algún paquete con reservas confirmadas. RF-08."""
        fila = self._consultar_uno(
            "SELECT EXISTS (SELECT 1 FROM paquete_destino pd "
            "JOIN reservas r ON r.paquete_id = pd.paquete_id "
            "WHERE pd.destino_id = %s AND r.estado = 'CONFIRMADA')", (id,))
        return bool(fila[0])
