"""Persistencia de usuarios."""
from app.dao.base_dao import BaseDAO
from app.modelo import Administrador, Cliente, Usuario

# SQL 100 % fijo: los datos del usuario solo viajan como parámetros %s (RNF-02)
SELECT_USUARIO = "SELECT id, nombre, rut, email, telefono, password_hash, rol FROM usuarios "


class UsuarioDAO(BaseDAO):

    @staticmethod
    def _a_objeto(fila: tuple) -> Usuario:
        """Crea el objeto de la subclase correcta según el rol guardado."""
        id_, nombre, rut, email, telefono, password_hash, rol = fila
        if rol == Administrador.ROL:
            return Administrador(nombre, rut, email, password_hash, id=id_)
        return Cliente(nombre, rut, email, password_hash, telefono or "", id=id_)

    def insertar(self, usuario: Usuario) -> None:
        telefono = usuario.telefono if isinstance(usuario, Cliente) else None
        fila = self._consultar_uno(
            "INSERT INTO usuarios (nombre, rut, email, telefono, password_hash, rol) "
            "VALUES (%s, %s, %s, %s, %s, %s) RETURNING id",
            (usuario.nombre, usuario.rut, usuario.email, telefono,
             usuario.password_hash, usuario.rol),
        )
        usuario.id = fila[0]

    def actualizar(self, usuario: Usuario) -> None:
        telefono = usuario.telefono if isinstance(usuario, Cliente) else None
        self._ejecutar(
            "UPDATE usuarios SET nombre = %s, email = %s, telefono = %s WHERE id = %s",
            (usuario.nombre, usuario.email, telefono, usuario.id),
        )

    def actualizar_password(self, id: int, nuevo_hash: str) -> None:
        self._ejecutar("UPDATE usuarios SET password_hash = %s WHERE id = %s", (nuevo_hash, id))

    def eliminar(self, id: int) -> bool:
        return self._ejecutar("DELETE FROM usuarios WHERE id = %s", (id,)) > 0

    def buscar_por_id(self, id: int) -> Usuario | None:
        fila = self._consultar_uno(SELECT_USUARIO + "WHERE id = %s", (id,))
        return self._a_objeto(fila) if fila else None

    def buscar_por_email(self, email: str) -> Usuario | None:
        fila = self._consultar_uno(SELECT_USUARIO + "WHERE email = %s", (email.strip().lower(),))
        return self._a_objeto(fila) if fila else None

    def existe_email(self, email: str) -> bool:
        fila = self._consultar_uno(
            "SELECT EXISTS (SELECT 1 FROM usuarios WHERE email = %s)", (email.strip().lower(),))
        return bool(fila[0])

    def existe_rut(self, rut: str) -> bool:
        fila = self._consultar_uno(
            "SELECT EXISTS (SELECT 1 FROM usuarios WHERE rut = %s)", (rut.strip().upper(),))
        return bool(fila[0])

    def listar(self) -> list[Usuario]:
        return [self._a_objeto(f) for f in
                self._consultar(SELECT_USUARIO + "ORDER BY nombre")]
