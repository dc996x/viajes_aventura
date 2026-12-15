"""Pruebas de las clases del dominio (no requieren base de datos)."""
import unittest
from datetime import date, timedelta
from decimal import Decimal

from tests import dobles  # noqa: F401  (registra bcrypt sustituto si falta)
from app.modelo import (Administrador, Cliente, Destino, EstadoReserva, PaqueteTuristico,
                        Reserva, Usuario)

MANANA = date.today() + timedelta(days=1)
EN_UNA_SEMANA = date.today() + timedelta(days=7)


def destino(nombre="Atacama", costo=100000, id=None):
    return Destino(nombre, "Chile", "San Pedro", costo, id=id)


def paquete(destinos=None, cupos=10, cargo=10, inicio=MANANA, fin=EN_UNA_SEMANA):
    return PaqueteTuristico("Norte", inicio, fin, cupos, cargo, destinos or [destino(id=1)])


def cliente():
    return Cliente("Ana Pérez", "12345678-5", "ana@correo.cl", "hash", id=1)


class PruebasUsuario(unittest.TestCase):
    def test_usuario_es_abstracto(self):
        with self.assertRaises(TypeError):
            Usuario("X", "1-9", "x@x.cl", "h")

    def test_permisos_polimorficos(self):
        admin = Administrador("Admin", "11111111-1", "a@a.cl", "h")
        self.assertTrue(admin.tiene_permiso("gestionar_destinos"))
        self.assertFalse(cliente().tiene_permiso("gestionar_destinos"))
        self.assertTrue(cliente().tiene_permiso("reservar"))

    def test_email_se_normaliza(self):
        self.assertEqual(Cliente("A", "1-9", "  ANA@Correo.CL ", "h").email, "ana@correo.cl")

    def test_nombre_vacio_falla(self):
        with self.assertRaises(ValueError):
            Cliente("   ", "1-9", "a@a.cl", "h")

    def test_verificar_password(self):
        import bcrypt
        h = bcrypt.hashpw(b"Andes2027x", bcrypt.gensalt()).decode()
        u = Cliente("A", "1-9", "a@a.cl", h)
        self.assertTrue(u.verificar_password("Andes2027x"))
        self.assertFalse(u.verificar_password("otra"))
        self.assertFalse(u.verificar_password(""))


class PruebasDestino(unittest.TestCase):
    def test_costo_debe_ser_positivo(self):
        with self.assertRaises(ValueError):
            destino(costo=0)
        with self.assertRaises(ValueError):
            destino(costo="abc")

    def test_costo_usa_decimal(self):
        self.assertEqual(destino(costo="1500.505").costo_base, Decimal("1500.51"))


class PruebasPaquete(unittest.TestCase):
    def test_calcular_costo_con_cargo(self):
        p = paquete([destino("A", 100000, 1), destino("B", 50000, 2)], cargo=10)
        self.assertEqual(p.calcular_costo(), Decimal("165000.00"))

    def test_costo_sin_cargo(self):
        self.assertEqual(paquete(cargo=0).calcular_costo(), Decimal("100000.00"))

    def test_no_admite_destino_repetido(self):
        d = destino(id=1)
        p = paquete([d])
        with self.assertRaises(ValueError):
            p.agregar_destino(destino(id=1))

    def test_destinos_no_se_modifican_desde_fuera(self):
        p = paquete()
        self.assertIsInstance(p.destinos, tuple)

    def test_fechas_invertidas_fallan(self):
        with self.assertRaises(ValueError):
            paquete(inicio=EN_UNA_SEMANA, fin=MANANA)

    def test_cupos_disponibles_y_disponibilidad(self):
        p = PaqueteTuristico("N", MANANA, EN_UNA_SEMANA, 10, 10, [destino(id=1)], cupos_reservados=8)
        self.assertEqual(p.cupos_disponibles(), 2)
        self.assertTrue(p.esta_disponible(2))
        self.assertFalse(p.esta_disponible(3))

    def test_no_bajar_cupos_bajo_reservados(self):
        p = PaqueteTuristico("N", MANANA, EN_UNA_SEMANA, 10, 10, [destino(id=1)], cupos_reservados=8)
        with self.assertRaises(ValueError):
            p.cupos_totales = 5

    def test_paquete_pasado_no_vigente(self):
        ayer = date.today() - timedelta(days=1)
        p = paquete(inicio=ayer, fin=EN_UNA_SEMANA)
        self.assertFalse(p.esta_vigente())
        self.assertFalse(p.esta_disponible(1))

    def test_cargo_fuera_de_rango(self):
        with self.assertRaises(ValueError):
            paquete(cargo=150)


class PruebasReserva(unittest.TestCase):
    def test_total_es_costo_por_personas(self):
        r = Reserva(cliente(), paquete(cargo=10), 3)
        self.assertEqual(r.total, Decimal("330000.00"))

    def test_total_historico_se_respeta(self):
        r = Reserva(cliente(), paquete(), 2, total="99999")
        self.assertEqual(r.total, Decimal("99999.00"))

    def test_cancelar_una_sola_vez(self):
        r = Reserva(cliente(), paquete(), 1)
        r.cancelar()
        self.assertEqual(r.estado, EstadoReserva.CANCELADA)
        with self.assertRaises(ValueError):
            r.cancelar()

    def test_personas_invalidas(self):
        for valor in (0, -1, "dos"):
            with self.assertRaises(ValueError):
                Reserva(cliente(), paquete(), valor)

    def test_solo_clientes_reservan(self):
        admin = Administrador("Admin", "11111111-1", "a@a.cl", "h")
        with self.assertRaises(TypeError):
            Reserva(admin, paquete(), 1)


if __name__ == "__main__":
    unittest.main()
