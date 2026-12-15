"""Pruebas de los servicios con DAOs en memoria (sin PostgreSQL)."""
import unittest
from datetime import date, timedelta
from decimal import Decimal

from tests.dobles import (AccesoDAOFalso, DestinoDAOFalso, PaqueteDAOFalso, ReservaDAOFalso,
                          UsuarioDAOFalso)
from app.modelo import Administrador, EstadoReserva
from app.servicios.auth_service import (MAX_INTENTOS, MINUTOS_BLOQUEO, MINUTOS_SESION,
                                       AuthService)
from app.servicios.destino_service import DestinoService
from app.servicios.excepciones import (ErrorAutenticacion, ErrorNegocio, ErrorPermiso,
                                       ErrorSesionExpirada, ErrorValidacion)
from app.servicios.paquete_service import PaqueteService
from app.servicios.reserva_service import ReservaService

INICIO = (date.today() + timedelta(days=10)).strftime("%d-%m-%Y")
FIN = (date.today() + timedelta(days=15)).strftime("%d-%m-%Y")


class Escenario(unittest.TestCase):
    """Arma servicios conectados a DAOs falsos, con un admin y un cliente."""

    def setUp(self):
        self.usuarios = UsuarioDAOFalso()
        self.destinos_dao = DestinoDAOFalso()
        self.paquetes_dao = PaqueteDAOFalso()
        self.reservas_dao = ReservaDAOFalso(self.paquetes_dao)
        self.instante = [1_000_000.0]  # reloj simulado (segundos)
        self.accesos = AccesoDAOFalso(self.reloj)
        self.auth = AuthService(self.usuarios, self.accesos, self.reloj)
        self.destinos = DestinoService(self.auth, self.destinos_dao)
        self.paquetes = PaqueteService(self.auth, self.paquetes_dao, self.destinos_dao)
        self.reservas = ReservaService(self.auth, self.reservas_dao, self.paquetes_dao)

        self.usuarios.insertar(Administrador("Admin", "11111111-1", "admin@va.cl",
                                             AuthService.generar_hash("Gestor2027x")))
        self.auth.registrar("Ana Pérez", "12.345.678-5", "ana@correo.cl", "", "Andes2027x", "Andes2027x")

    def reloj(self):
        return self.instante[0]

    def avanzar(self, minutos):
        self.instante[0] += minutos * 60

    def como_admin(self):
        self.auth.cerrar_sesion()
        self.auth.iniciar_sesion("admin@va.cl", "Gestor2027x")

    def como_cliente(self):
        self.auth.cerrar_sesion()
        self.auth.iniciar_sesion("ana@correo.cl", "Andes2027x")

    def crear_paquete(self, cupos="5"):
        self.como_admin()
        d1 = self.destinos.crear("Atacama", "Chile", "San Pedro", "", "100.000")
        d2 = self.destinos.crear("Cusco", "Perú", "Cusco", "", "200000")
        return self.paquetes.crear("Ruta Andina", INICIO, FIN, cupos, "10", [d1.id, d2.id])


class PruebasAuth(Escenario):
    def test_registro_guarda_hash_y_no_la_clave(self):
        ana = self.usuarios.buscar_por_email("ana@correo.cl")
        self.assertNotEqual(ana.password_hash, "Andes2027x")
        self.assertNotIn("Andes2027x", ana.password_hash)

    def test_registro_duplicado(self):
        with self.assertRaises(ErrorValidacion):
            self.auth.registrar("Otra", "11.111.111-1", "ana@correo.cl", "", "Andes2027x", "Andes2027x")
        with self.assertRaises(ErrorValidacion):
            self.auth.registrar("Otra", "12345678-5", "otra@correo.cl", "", "Andes2027x", "Andes2027x")

    def test_confirmacion_distinta(self):
        with self.assertRaises(ErrorValidacion):
            self.auth.registrar("B", "11.111.111-1", "b@b.cl", "", "Andes2027x", "Andes2028x")

    def test_login_correcto_e_incorrecto(self):
        self.assertEqual(self.auth.iniciar_sesion("ANA@correo.cl", "Andes2027x").nombre, "Ana Pérez")
        with self.assertRaises(ErrorAutenticacion):
            self.auth.iniciar_sesion("ana@correo.cl", "mala")
        with self.assertRaises(ErrorAutenticacion):
            self.auth.iniciar_sesion("noexiste@correo.cl", "Andes2027x")

    def test_email_inexistente_tambien_verifica_hash(self):
        """Evita distinguir por tiempo de respuesta si un email está registrado."""
        llamadas = []
        ficticio = self.auth._usuario_ficticio()
        original = ficticio.verificar_password
        ficticio.verificar_password = lambda c: llamadas.append(c) or original(c)
        with self.assertRaises(ErrorAutenticacion):
            self.auth.iniciar_sesion("noexiste@correo.cl", "Andes2027x")
        self.assertEqual(llamadas, ["Andes2027x"])

    def test_bloqueo_por_intentos(self):
        for _ in range(MAX_INTENTOS):
            with self.assertRaises(ErrorAutenticacion):
                self.auth.iniciar_sesion("ana@correo.cl", "mala")
        with self.assertRaisesRegex(ErrorAutenticacion, "bloqueado"):
            self.auth.iniciar_sesion("ana@correo.cl", "Andes2027x")  # ni la clave correcta entra
        self.avanzar(MINUTOS_BLOQUEO + 1)
        self.assertEqual(self.auth.iniciar_sesion("ana@correo.cl", "Andes2027x").nombre, "Ana Pérez")


class PruebasSeguridad(Escenario):
    def test_bloqueo_tambien_para_emails_inexistentes(self):
        """Si solo se bloquearan cuentas reales, el bloqueo revelaría qué emails existen."""
        for _ in range(MAX_INTENTOS):
            with self.assertRaises(ErrorAutenticacion):
                self.auth.iniciar_sesion("nadie@correo.cl", "Andes2027x")
        with self.assertRaisesRegex(ErrorAutenticacion, "bloqueado"):
            self.auth.iniciar_sesion("nadie@correo.cl", "Andes2027x")

    def test_fallos_antiguos_no_cuentan(self):
        for _ in range(MAX_INTENTOS - 1):
            with self.assertRaises(ErrorAutenticacion):
                self.auth.iniciar_sesion("ana@correo.cl", "mala")
        self.avanzar(20)  # fuera de la ventana de 15 minutos
        with self.assertRaisesRegex(ErrorAutenticacion, "incorrectos"):
            self.auth.iniciar_sesion("ana@correo.cl", "mala")
        self.auth.iniciar_sesion("ana@correo.cl", "Andes2027x")

    def test_acceso_correcto_reinicia_el_conteo(self):
        for _ in range(MAX_INTENTOS - 1):
            with self.assertRaises(ErrorAutenticacion):
                self.auth.iniciar_sesion("ana@correo.cl", "mala")
        self.auth.iniciar_sesion("ana@correo.cl", "Andes2027x")
        with self.assertRaisesRegex(ErrorAutenticacion, "incorrectos"):
            self.auth.iniciar_sesion("ana@correo.cl", "mala")

    def test_auditoria_no_guarda_contrasenas(self):
        with self.assertRaises(ErrorAutenticacion):
            self.auth.iniciar_sesion("ana@correo.cl", "MiSecreta99")
        self.auth.iniciar_sesion("ana@correo.cl", "Andes2027x")
        self.assertEqual([e[3] for e in self.accesos.eventos], ["CLAVE_INCORRECTA", "OK"])
        self.assertNotIn("MiSecreta99", repr(self.accesos.eventos))

    def test_clave_de_mas_de_72_bytes_no_se_trunca(self):
        with self.assertRaises(ErrorAutenticacion):
            self.auth.iniciar_sesion("ana@correo.cl", "Andes2027x" + "z" * 80)

    def test_sesion_expira_por_inactividad(self):
        self.como_admin()
        self.avanzar(MINUTOS_SESION + 1)
        with self.assertRaises(ErrorSesionExpirada):
            self.destinos.listar()
        self.assertIsNone(self.auth.usuario_actual)

    def test_actividad_mantiene_la_sesion(self):
        self.como_admin()
        self.avanzar(MINUTOS_SESION - 1)
        self.auth.registrar_actividad()
        self.avanzar(MINUTOS_SESION - 1)
        self.destinos.listar()  # no lanza

    def test_cambiar_password(self):
        self.como_cliente()
        with self.assertRaises(ErrorAutenticacion):
            self.auth.cambiar_password("incorrecta", "Patagonia88", "Patagonia88")
        with self.assertRaises(ErrorValidacion):
            self.auth.cambiar_password("Andes2027x", "Password1", "Password1")  # común
        with self.assertRaises(ErrorValidacion):
            self.auth.cambiar_password("Andes2027x", "Andes2027x", "Andes2027x")  # igual
        self.auth.cambiar_password("Andes2027x", "Patagonia88", "Patagonia88")
        self.auth.cerrar_sesion()
        self.assertTrue(self.usuarios.buscar_por_email("ana@correo.cl").verificar_password("Patagonia88"))
        self.assertIn("CAMBIO_CLAVE", [e[3] for e in self.accesos.eventos])

    def test_hash_antiguo_se_refuerza_al_entrar(self):
        import bcrypt
        ana = self.usuarios.buscar_por_email("ana@correo.cl")
        ana.actualizar_hash(bcrypt.hashpw(b"Andes2027x", bcrypt.gensalt(rounds=10)).decode())
        self.auth.iniciar_sesion("ana@correo.cl", "Andes2027x")
        _, nuevo = self.usuarios.hashes_guardados[-1]
        self.assertTrue(nuevo.startswith("$2b$12$"))

    def test_registro_rechaza_datos_personales_en_la_clave(self):
        with self.assertRaisesRegex(ErrorValidacion, "nombre, email ni RUT"):
            self.auth.registrar("Benjamín Iglesias", "11.111.111-1", "benja@correo.cl", "",
                                "Iglesias2027", "Iglesias2027")

    def test_solo_el_admin_ve_la_auditoria(self):
        self.como_cliente()
        with self.assertRaises(ErrorPermiso):
            self.auth.listar_accesos()
        self.como_admin()
        self.assertGreater(len(self.auth.listar_accesos()), 0)


class PruebasPermisos(Escenario):
    def test_cliente_no_gestiona_destinos(self):
        self.como_cliente()
        with self.assertRaises(ErrorPermiso):
            self.destinos.crear("X", "Chile", "Y", "", "1000")

    def test_sin_sesion_no_hay_acceso(self):
        self.auth.cerrar_sesion()
        with self.assertRaises(ErrorPermiso):
            self.paquetes.listar_disponibles()

    def test_admin_no_reserva(self):
        paquete = self.crear_paquete()
        with self.assertRaises(ErrorPermiso):
            self.reservas.reservar(paquete.id, "1")


class PruebasCatalogo(Escenario):
    def test_paquete_calcula_costo(self):
        paquete = self.crear_paquete()
        self.assertEqual(paquete.calcular_costo(), Decimal("330000.00"))

    def test_paquete_sin_destinos(self):
        self.como_admin()
        with self.assertRaises(ErrorValidacion):
            self.paquetes.crear("Vacío", INICIO, FIN, "5", "10", [])

    def test_paquete_con_fecha_pasada(self):
        self.como_admin()
        d = self.destinos.crear("A", "Chile", "B", "", "1000")
        ayer = (date.today() - timedelta(days=1)).strftime("%d-%m-%Y")
        with self.assertRaises(ErrorValidacion):
            self.paquetes.crear("P", ayer, FIN, "5", "10", [d.id])

    def test_costo_preliminar(self):
        self.como_admin()
        d = self.destinos.crear("A", "Chile", "B", "", "1000")
        self.assertEqual(self.paquetes.calcular_costo_preliminar([d.id], "50"), Decimal("1500.00"))
        self.assertEqual(self.paquetes.calcular_costo_preliminar([], "50"), Decimal("0"))

    def test_no_eliminar_destino_con_reservas(self):
        self.como_admin()
        d = self.destinos.crear("A", "Chile", "B", "", "1000")
        self.destinos_dao.con_reservas.add(d.id)
        with self.assertRaises(ErrorNegocio):
            self.destinos.eliminar(d.id)

    def test_actualizar_destino(self):
        self.como_admin()
        d = self.destinos.crear("A", "Chile", "B", "", "1000")
        self.destinos.actualizar(d.id, "A2", "Perú", "Lima", "desc", "2000")
        self.assertEqual(self.destinos_dao.buscar_por_id(d.id).nombre, "A2")


class PruebasReservas(Escenario):
    def test_reserva_descuenta_cupos_y_congela_total(self):
        paquete = self.crear_paquete(cupos="5")
        self.como_cliente()
        reserva = self.reservas.reservar(paquete.id, "2")
        self.assertEqual(reserva.total, Decimal("660000.00"))
        self.assertEqual(self.paquetes_dao.buscar_por_id(paquete.id).cupos_disponibles(), 3)

    def test_reserva_sin_cupos(self):
        paquete = self.crear_paquete(cupos="2")
        self.como_cliente()
        with self.assertRaises(ErrorNegocio):
            self.reservas.reservar(paquete.id, "3")

    def test_carrera_entre_dos_clientes(self):
        """El servicio ve cupos, pero otro cliente los toma antes del commit."""
        paquete = self.crear_paquete(cupos="2")
        self.como_cliente()
        self.paquetes_dao._m.datos[paquete.id]._cupos_reservados = 0
        original = self.paquetes_dao.buscar_por_id

        def lectura_desactualizada(id):
            copia = original(id)
            self.paquetes_dao._m.datos[id]._cupos_reservados = 2  # alguien reservó todo
            return copia

        self.paquetes_dao.buscar_por_id = lectura_desactualizada
        with self.assertRaisesRegex(ErrorNegocio, "Otro cliente"):
            self.reservas.reservar(paquete.id, "1")

    def test_cancelar_libera_cupos(self):
        paquete = self.crear_paquete(cupos="5")
        self.como_cliente()
        reserva = self.reservas.reservar(paquete.id, "2")
        cancelada = self.reservas.cancelar(reserva.id)
        self.assertEqual(cancelada.estado, EstadoReserva.CANCELADA)
        self.assertEqual(self.paquetes_dao.buscar_por_id(paquete.id).cupos_disponibles(), 5)
        with self.assertRaises(ErrorNegocio):
            self.reservas.cancelar(reserva.id)

    def test_historial(self):
        paquete = self.crear_paquete()
        self.como_cliente()
        self.reservas.reservar(paquete.id, "1")
        self.reservas.reservar(paquete.id, "2")
        self.assertEqual(len(self.reservas.historial()), 2)

    def test_personas_fuera_de_rango(self):
        paquete = self.crear_paquete()
        self.como_cliente()
        for malo in ("0", "abc", "21"):
            with self.assertRaises(ErrorValidacion):
                self.reservas.reservar(paquete.id, malo)


if __name__ == "__main__":
    unittest.main()
