"""Clase abstracta BaseDAO: contrato CRUD común y ejecución segura de SQL.

Todas las consultas se ejecutan con parámetros (%s) que psycopg2 escapa,
nunca concatenando texto del usuario. Así se previene la inyección SQL (RNF-02).
"""
from abc import ABC, abstractmethod

from app.dao.conexion_bd import ConexionBD


class BaseDAO(ABC):
    def __init__(self, conexion: ConexionBD | None = None):
        self._bd = conexion or ConexionBD()

    # --- Contrato CRUD que toda subclase debe cumplir ---
    @abstractmethod
    def insertar(self, entidad) -> None: ...

    @abstractmethod
    def actualizar(self, entidad) -> None: ...

    @abstractmethod
    def eliminar(self, id: int) -> bool: ...

    @abstractmethod
    def buscar_por_id(self, id: int): ...

    @abstractmethod
    def listar(self) -> list: ...

    # --- Ayudantes para las subclases ---
    def _consultar(self, sql: str, parametros: tuple = ()) -> list[tuple]:
        with self._bd.transaccion() as cursor:
            cursor.execute(sql, parametros)
            return cursor.fetchall()

    def _consultar_uno(self, sql: str, parametros: tuple = ()) -> tuple | None:
        with self._bd.transaccion() as cursor:
            cursor.execute(sql, parametros)
            return cursor.fetchone()

    def _ejecutar(self, sql: str, parametros: tuple = ()) -> int:
        """Ejecuta INSERT/UPDATE/DELETE y devuelve la cantidad de filas afectadas."""
        with self._bd.transaccion() as cursor:
            cursor.execute(sql, parametros)
            return cursor.rowcount
