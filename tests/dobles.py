"""Dobles de prueba: DAOs en memoria para probar los servicios sin PostgreSQL.

Si bcrypt no está instalado (por ejemplo, en un servidor de integración continua),
se registra un sustituto con la misma interfaz basado en hashlib. Con bcrypt
instalado se usa la librería real.
"""
import hashlib
import os
import sys
import types
from copy import deepcopy

try:
    import bcrypt  # noqa: F401
except ImportError:
    _sustituto = types.ModuleType("bcrypt")

    def _gensalt(rounds: int = 12) -> bytes:
        return f"$2b${rounds:02d}$".encode() + os.urandom(8).hex().encode()

    def _hashpw(clave: bytes, salt: bytes) -> bytes:
        sal = salt[:23]  # mismo formato que bcrypt: $2b$<costo>$<sal>
        return sal + hashlib.sha256(sal + clave).hexdigest().encode()

    def _checkpw(clave: bytes, hash_guardado: bytes) -> bool:
        return _hashpw(clave, hash_guardado) == hash_guardado

    _sustituto.gensalt, _sustituto.hashpw, _sustituto.checkpw = _gensalt, _hashpw, _checkpw
    sys.modules["bcrypt"] = _sustituto

try:
    import psycopg2  # noqa: F401
except ImportError:
    # Las pruebas unitarias no se conectan a la base; basta con las clases de error
    _pg = types.ModuleType("psycopg2")
    _pg.Error = type("Error", (Exception,), {})
    for _nombre in ("OperationalError", "IntegrityError"):
        setattr(_pg, _nombre, type(_nombre, (_pg.Error,), {}))
    sys.modules["psycopg2"] = _pg

from app.dao.reserva_dao import CuposInsuficientesError, ReservaNoModificableError  # noqa: E402
from app.modelo import EstadoReserva  # noqa: E402


class _Memoria:
    def __init__(self):
        self.datos = {}
        self.siguiente = 1

    def guardar(self, entidad):
        entidad.id = self.siguiente
        self.siguiente += 1
        self.datos[entidad.id] = entidad


class UsuarioDAOFalso:
    def __init__(self):
        self._m = _Memoria()

    def insertar(self, u):
        self._m.guardar(u)

    def buscar_por_email(self, email):
        return next((u for u in self._m.datos.values() if u.email == email.lower()), None)

    def existe_email(self, email):
        return self.buscar_por_email(email) is not None

    def existe_rut(self, rut):
        return any(u.rut == rut for u in self._m.datos.values())

    def actualizar_password(self, id, nuevo_hash):
        self.hashes_guardados.append((id, nuevo_hash))

    @property
    def hashes_guardados(self):
        if not hasattr(self, "_hashes"):
            self._hashes = []
        return self._hashes


class AccesoDAOFalso:
    """Misma regla de bloqueo que AccesoDAO, con un reloj controlable."""

    def __init__(self, reloj):
        self.eventos = []  # (instante, email, exito, motivo)
        self._reloj = reloj

    def registrar(self, email, exito, motivo):
        self.eventos.append((self._reloj(), email, exito, motivo))

    def segundos_bloqueo(self, email, max_intentos, minutos_ventana, minutos_bloqueo):
        ahora = self._reloj()
        ultimo_ok = max((t for t, e, ok, _ in self.eventos if e == email and ok), default=-1e18)
        fallos = [t for t, e, ok, m in self.eventos
                  if e == email and not ok and m != "BLOQUEADO"
                  and t > ahora - minutos_ventana * 60 and t > ultimo_ok]
        if len(fallos) < max_intentos:
            return 0.0
        return max(0.0, max(fallos) + minutos_bloqueo * 60 - ahora)

    def listar(self, limite=200):
        return list(reversed(self.eventos))[:limite]


class DestinoDAOFalso:
    def __init__(self):
        self._m = _Memoria()
        self.con_reservas: set[int] = set()

    def insertar(self, d):
        self._m.guardar(d)

    def actualizar(self, d):
        self._m.datos[d.id] = d

    def eliminar(self, id):
        return self._m.datos.pop(id, None) is not None

    def buscar_por_id(self, id):
        return self._m.datos.get(id)

    def listar(self):
        return list(self._m.datos.values())

    def buscar(self, texto):
        return [d for d in self._m.datos.values() if texto.lower() in d.nombre.lower()]

    def tiene_reservas_activas(self, id):
        return id in self.con_reservas

    def paquetes_donde_es_unico(self, id):
        return []


class PaqueteDAOFalso:
    def __init__(self):
        self._m = _Memoria()

    def insertar(self, p):
        self._m.guardar(p)

    def actualizar(self, p):
        self._m.datos[p.id] = p

    def eliminar(self, id):
        return self._m.datos.pop(id, None) is not None

    def buscar_por_id(self, id):
        # Copia, igual que la base: cada lectura entrega un objeto nuevo
        p = self._m.datos.get(id)
        return deepcopy(p) if p else None

    def listar(self):
        return list(self._m.datos.values())

    def listar_disponibles(self):
        return [p for p in self._m.datos.values() if p.esta_disponible()]

    def tiene_reservas_activas(self, id):
        return False


class ReservaDAOFalso:
    """Imita la transacción: verifica cupos sobre el paquete 'guardado'."""

    def __init__(self, paquete_dao: PaqueteDAOFalso):
        self._m = _Memoria()
        self._paquetes = paquete_dao

    def insertar(self, r):
        guardado = self._paquetes._m.datos[r.paquete.id]
        if guardado.cupos_disponibles() < r.personas:
            raise CuposInsuficientesError(guardado.cupos_disponibles())
        guardado._cupos_reservados += r.personas
        self._m.guardar(r)

    def actualizar(self, r):
        anterior = self._m.datos.get(r.id)
        if anterior is None or not anterior.esta_activa():
            raise ReservaNoModificableError("La reserva no existe o ya fue cancelada.")
        if r.estado is EstadoReserva.CANCELADA:
            self._paquetes._m.datos[r.paquete.id]._cupos_reservados -= r.personas
        self._m.datos[r.id] = deepcopy(r)

    def buscar_por_id(self, id):
        r = self._m.datos.get(id)
        return deepcopy(r) if r else None

    def listar_por_cliente(self, cliente):
        return [r for r in self._m.datos.values() if r.cliente.id == cliente.id]

    def listar_todas(self, texto_cliente="", paquete_id=None):
        return list(self._m.datos.values())
