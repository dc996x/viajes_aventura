"""Gestión de destinos (CRUD). RF-06 a RF-10."""
from app.dao.destino_dao import DestinoDAO
from app.modelo import Destino
from app.servicios.auth_service import AuthService
from app.servicios.excepciones import ErrorNegocio, ErrorValidacion
from app.servicios.validador import Validador

PERMISO = "gestionar_destinos"


class DestinoService:
    def __init__(self, auth: AuthService, destino_dao: DestinoDAO | None = None):
        self._auth = auth
        self._dao = destino_dao or DestinoDAO()

    @staticmethod
    def _datos_validos(nombre, pais, ciudad, descripcion, costo_base) -> dict:
        return {
            "nombre": Validador.requerido(nombre, "nombre", 100),
            "pais": Validador.requerido(pais, "país", 60),
            "ciudad": Validador.requerido(ciudad, "ciudad", 60),
            "descripcion": str(descripcion or "").strip(),
            "costo_base": Validador.validar_monto(costo_base, "costo base"),
        }

    def crear(self, nombre, pais, ciudad, descripcion, costo_base) -> Destino:
        self._auth.exigir_permiso(PERMISO)
        destino = Destino(**self._datos_validos(nombre, pais, ciudad, descripcion, costo_base))
        self._dao.insertar(destino)
        return destino

    def actualizar(self, id: int, nombre, pais, ciudad, descripcion, costo_base) -> Destino:
        self._auth.exigir_permiso(PERMISO)
        destino = self._obtener(id)
        datos = self._datos_validos(nombre, pais, ciudad, descripcion, costo_base)
        for atributo, valor in datos.items():
            setattr(destino, atributo, valor)
        self._dao.actualizar(destino)
        return destino

    def eliminar(self, id: int) -> None:
        self._auth.exigir_permiso(PERMISO)
        self._obtener(id)
        if self._dao.tiene_reservas_activas(id):
            raise ErrorNegocio(
                "No se puede eliminar: el destino forma parte de un paquete con reservas activas.")
        huerfanos = self._dao.paquetes_donde_es_unico(id)
        if huerfanos:
            # Si no, esos paquetes quedarían sin destinos y con costo $0
            raise ErrorNegocio(
                "No se puede eliminar: es el único destino de " + ", ".join(huerfanos)
                + ". Agregue otro destino a ese paquete o elimínelo primero.")
        self._dao.eliminar(id)

    def listar(self) -> list[Destino]:
        self._auth.exigir_permiso(PERMISO)
        return self._dao.listar()

    def buscar(self, texto: str) -> list[Destino]:
        self._auth.exigir_permiso(PERMISO)
        texto = str(texto or "").strip()
        return self._dao.buscar(texto) if texto else self._dao.listar()

    def _obtener(self, id: int) -> Destino:
        destino = self._dao.buscar_por_id(id)
        if destino is None:
            raise ErrorValidacion("El destino seleccionado ya no existe.")
        return destino
