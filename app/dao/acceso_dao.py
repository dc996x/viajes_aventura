"""Registro de auditoría de accesos y cálculo del bloqueo por intentos fallidos.

La tabla 'accesos' es de solo agregado: la aplicación inserta y consulta, pero
nunca modifica ni borra registros (con el usuario de privilegios mínimos, la
base de datos ni siquiera lo permite: ver sql/03_privilegios_minimos.sql).
"""
from datetime import datetime

from app.dao.base_dao import BaseDAO

# Motivos que se registran (nunca se guarda la contraseña intentada)
OK = "OK"
CLAVE_INCORRECTA = "CLAVE_INCORRECTA"
EMAIL_DESCONOCIDO = "EMAIL_DESCONOCIDO"
BLOQUEADO = "BLOQUEADO"
CAMBIO_CLAVE = "CAMBIO_CLAVE"
CAMBIO_CLAVE_FALLIDO = "CAMBIO_CLAVE_FALLIDO"


class AccesoDAO(BaseDAO):

    def registrar(self, email: str, exito: bool, motivo: str) -> None:
        self._ejecutar(
            "INSERT INTO accesos (email, exito, motivo) VALUES (%s, %s, %s)",
            (email[:120], exito, motivo))

    def segundos_bloqueo(self, email: str, max_intentos: int, minutos_ventana: int,
                         minutos_bloqueo: int) -> float:
        """Segundos que faltan para desbloquear el email (0 si no está bloqueado).

        Cuenta los fallos dentro de la ventana de tiempo y posteriores al último
        acceso correcto. Todo se calcula con el reloj de PostgreSQL, así el bloqueo
        sigue vigente aunque se cierre y vuelva a abrir la aplicación.
        """
        fila = self._consultar_uno(
            "SELECT count(*), COALESCE(EXTRACT(EPOCH FROM "
            "(max(fecha) + make_interval(mins => %s) - NOW())), 0) "
            "FROM accesos WHERE email = %s AND NOT exito AND motivo <> 'BLOQUEADO' "
            "AND fecha > NOW() - make_interval(mins => %s) "
            "AND fecha > COALESCE((SELECT max(a.fecha) FROM accesos a "
            "WHERE a.email = %s AND a.exito), '-infinity'::timestamp)",
            (minutos_bloqueo, email, minutos_ventana, email))
        fallos, restante = int(fila[0]), float(fila[1])
        return restante if fallos >= max_intentos and restante > 0 else 0.0

    def listar(self, limite: int = 200) -> list[tuple[datetime, str, bool, str]]:
        """Últimos eventos: (fecha, email, exito, motivo)."""
        return self._consultar(
            "SELECT fecha, email, exito, motivo FROM accesos ORDER BY fecha DESC, id DESC "
            "LIMIT %s", (limite,))

    # --- Contrato de BaseDAO ---
    def insertar(self, registro: dict) -> None:
        self.registrar(registro["email"], registro["exito"], registro["motivo"])

    def buscar_por_id(self, id: int):
        return self._consultar_uno(
            "SELECT fecha, email, exito, motivo FROM accesos WHERE id = %s", (id,))

    def actualizar(self, entidad) -> None:
        raise PermissionError("El registro de accesos es de auditoría: no se modifica.")

    def eliminar(self, id: int) -> bool:
        raise PermissionError("El registro de accesos es de auditoría: no se elimina.")
