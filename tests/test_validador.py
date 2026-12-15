"""Pruebas del Validador (RNF-04, RNF-05)."""
import unittest
from datetime import date, timedelta
from decimal import Decimal

from app.servicios.excepciones import ErrorValidacion
from app.servicios.validador import Validador


class PruebasValidador(unittest.TestCase):
    def test_rut_valido_en_varios_formatos(self):
        for entrada in ("12.345.678-5", "12345678-5", "123456785", " 12345678-5 "):
            self.assertEqual(Validador.validar_rut(entrada), "12345678-5")

    def test_rut_con_k(self):
        self.assertEqual(Validador.validar_rut("10.000.013-k"), "10000013-K")

    def test_rut_con_digito_incorrecto(self):
        with self.assertRaises(ErrorValidacion):
            Validador.validar_rut("12345678-9")

    def test_rut_mal_formado(self):
        for entrada in ("", "abc", "123-4", "12345678-55"):
            with self.assertRaises(ErrorValidacion):
                Validador.validar_rut(entrada)

    def test_email(self):
        self.assertEqual(Validador.validar_email(" Ana@Correo.CL "), "ana@correo.cl")
        for malo in ("ana", "ana@", "@correo.cl", "ana@correo", "ana correo@x.cl"):
            with self.assertRaises(ErrorValidacion):
                Validador.validar_email(malo)

    def test_password(self):
        self.assertEqual(Validador.validar_password("Andes2027x"), "Andes2027x")
        for mala in ("corta1", "sinnumeros", "12345678", "a1" * 40, " Andes2027x"):
            with self.assertRaises(ErrorValidacion):
                Validador.validar_password(mala)

    def test_password_comun_o_predecible(self):
        for mala in ("Clave123", "Password1", "Qwerty2024!", "CONTRASEÑA1", "12345678a",
                     "aaaa1111", "Admin2027", "ViajesAventura1"):
            with self.assertRaisesRegex(ErrorValidacion, "común o predecible", msg=mala):
                Validador.validar_password(mala)

    def test_password_con_datos_personales(self):
        datos = ("José Muñoz", "jmunoz.viajero@correo.cl", "12345678-5")
        for mala in ("Munoz2027x", "jose.2027X", "Viajero#1x", "x12345678x"):
            with self.assertRaises(ErrorValidacion, msg=mala):
                Validador.validar_password(mala, datos)
        self.assertEqual(Validador.validar_password("Patagonia88", datos), "Patagonia88")

    def test_monto_formatos_chilenos(self):
        self.assertEqual(Validador.validar_monto("150000", "c"), Decimal("150000"))
        self.assertEqual(Validador.validar_monto("$150.000", "c"), Decimal("150000"))
        self.assertEqual(Validador.validar_monto("150.000,50", "c"), Decimal("150000.50"))
        self.assertEqual(Validador.validar_monto("1.250.000", "c"), Decimal("1250000"))
        self.assertEqual(Validador.validar_monto("99.5", "c"), Decimal("99.5"))

    def test_monto_invalido(self):
        for malo in ("", "abc", "0", "-5", "NaN", "Infinity"):
            with self.assertRaises(ErrorValidacion):
                Validador.validar_monto(malo, "c")

    def test_entero_positivo(self):
        self.assertEqual(Validador.validar_entero_positivo("5", "cupos"), 5)
        for malo in ("0", "-1", "2.5", "diez", "999999"):
            with self.assertRaises(ErrorValidacion):
                Validador.validar_entero_positivo(malo, "cupos")

    def test_porcentaje(self):
        self.assertEqual(Validador.validar_porcentaje("12,5"), Decimal("12.5"))
        for malo in ("-1", "101", "x"):
            with self.assertRaises(ErrorValidacion):
                Validador.validar_porcentaje(malo)

    def test_fechas(self):
        self.assertEqual(Validador.validar_fecha("15-12-2026", "f"), date(2026, 12, 15))
        self.assertEqual(Validador.validar_fecha("2026-12-15", "f"), date(2026, 12, 15))
        with self.assertRaises(ErrorValidacion):
            Validador.validar_fecha("31-02-2026", "f")

    def test_rango_fechas(self):
        manana = date.today() + timedelta(days=1)
        Validador.validar_rango_fechas(manana, manana + timedelta(days=3))
        with self.assertRaises(ErrorValidacion):
            Validador.validar_rango_fechas(manana + timedelta(days=3), manana)
        with self.assertRaises(ErrorValidacion):
            Validador.validar_rango_fechas(date.today(), manana)

    def test_telefono_opcional(self):
        self.assertEqual(Validador.validar_telefono(""), "")
        self.assertEqual(Validador.validar_telefono("+56 9 1234 5678"), "+56 9 1234 5678")
        with self.assertRaises(ErrorValidacion):
            Validador.validar_telefono("abc")


if __name__ == "__main__":
    unittest.main()
