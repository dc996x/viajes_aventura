"""Pruebas de integración contra PostgreSQL real.

Usan una base SEPARADA (se borra y se recrea en cada ejecución). Para activarlas,
defina en el .env o en la consola:

    DB_NAME_TEST=viajes_test

y ejecute:  python -m unittest tests.test_integracion_bd -v
"""
import os
import unittest
from datetime import date, timedelta
from decimal import Decimal

from tests import dobles  # noqa: F401  (bcrypt sustituto solo si no está instalado)
from app.config import RAIZ_PROYECTO, cargar_env

cargar_env()
BASE_PRUEBAS = os.getenv("DB_NAME_TEST")


@unittest.skipUnless(BASE_PRUEBAS, "Defina DB_NAME_TEST para ejecutar las pruebas con PostgreSQL")
class PruebasIntegracion(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        os.environ["DB_NAME"] = BASE_PRUEBAS  # nunca tocar la base real
        from app.dao.conexion_bd import ConexionBD
        cls.bd = ConexionBD()
        cls.bd.cerrar()
        esquema = (RAIZ_PROYECTO / "sql" / "01_esquema.sql").read_text(encoding="utf-8")
        with cls.bd.transaccion() as cursor:
            cursor.execute(esquema)

    @classmethod
    def tearDownClass(cls):
        cls.bd.cerrar()

    def setUp(self):
        from app.dao.destino_dao import DestinoDAO
        from app.dao.paquete_dao import PaqueteDAO
        from app.dao.reserva_dao import ReservaDAO
        from app.dao.usuario_dao import UsuarioDAO
        from app.modelo import Administrador
        from app.servicios.auth_service import AuthService
        from app.servicios.destino_service import DestinoService
        from app.servicios.paquete_service import PaqueteService
        from app.servicios.reserva_service import ReservaService

        with self.bd.transaccion() as cursor:
            cursor.execute("TRUNCATE accesos, reservas, paquete_destino, paquetes, destinos, usuarios "
                           "RESTART IDENTITY CASCADE")
        self.usuario_dao, self.destino_dao = UsuarioDAO(), DestinoDAO()
        self.paquete_dao, self.reserva_dao = PaqueteDAO(), ReservaDAO()
        self.auth = AuthService(self.usuario_dao)
        self.destinos = DestinoService(self.auth, self.destino_dao)
        self.paquetes = PaqueteService(self.auth, self.paquete_dao, self.destino_dao)
        self.reservas = ReservaService(self.auth, self.reserva_dao, self.paquete_dao)

        self.usuario_dao.insertar(Administrador("Admin", "11111111-1", "admin@va.cl",
                                                AuthService.generar_hash("Gestor2027x")))
        self.auth.registrar("Bernardo O'Higgins", "12.345.678-5", "bernardo@correo.cl",
                            "+56 9 1234 5678", "Andes2027x", "Andes2027x")
        self.inicio = (date.today() + timedelta(days=30)).strftime("%d-%m-%Y")
        self.fin = (date.today() + timedelta(days=37)).strftime("%d-%m-%Y")

    # --- Ayudantes ---
    def entrar(self, email, clave):
        self.auth.cerrar_sesion()
        self.auth.iniciar_sesion(email, clave)

    def armar_paquete(self, cupos="4"):
        self.entrar("admin@va.cl", "Gestor2027x")
        d1 = self.destinos.crear("Torres del Paine", "Chile", "Puerto Natales", "Trekking", "180.000")
        d2 = self.destinos.crear("Bariloche", "Argentina", "Bariloche", "", "230000")
        paquete = self.paquetes.crear("Patagonia Total", self.inicio, self.fin, cupos, "12",
                                      [d1.id, d2.id])
        return paquete, d1, d2

    def cupos_en_bd(self, paquete_id):
        return self.paquete_dao.buscar_por_id(paquete_id).cupos_disponibles()

    # --- Pruebas ---
    def test_usuario_persistido_con_hash_y_rol(self):
        from app.modelo import Cliente
        cliente = self.usuario_dao.buscar_por_email("BERNARDO@correo.cl")
        self.assertIsInstance(cliente, Cliente)
        self.assertEqual(cliente.nombre, "Bernardo O'Higgins")  # comilla guardada sin romper el SQL
        self.assertNotEqual(cliente.password_hash, "Andes2027x")
        self.assertTrue(cliente.verificar_password("Andes2027x"))

    def test_restriccion_unique_en_la_base(self):
        from app.dao.conexion_bd import ErrorIntegridad
        from app.modelo import Cliente
        duplicado = Cliente("Otro", "12345678-5", "otro@correo.cl", "hash")
        with self.assertRaises(ErrorIntegridad):
            self.usuario_dao.insertar(duplicado)
        self.assertIsNone(duplicado.id)

    def test_crud_destinos(self):
        self.entrar("admin@va.cl", "Gestor2027x")
        d = self.destinos.crear("Cusco", "Perú", "Cusco", "Ciudad inca", "260.000")
        self.assertEqual(self.destino_dao.buscar_por_id(d.id).costo_base, Decimal("260000.00"))
        self.destinos.actualizar(d.id, "Cusco y Machu Picchu", "Perú", "Cusco", "", "300000")
        self.assertEqual(self.destino_dao.buscar_por_id(d.id).nombre, "Cusco y Machu Picchu")
        self.assertEqual([x.nombre for x in self.destinos.buscar("perú")], ["Cusco y Machu Picchu"])
        self.destinos.eliminar(d.id)
        self.assertEqual(self.destinos.listar(), [])

    def test_inyeccion_sql_no_tiene_efecto(self):
        self.entrar("admin@va.cl", "Gestor2027x")
        self.destinos.crear("Atacama", "Chile", "San Pedro", "", "150000")
        self.assertEqual(self.destinos.buscar("' OR 1=1 --"), [])
        self.assertEqual(self.destinos.buscar("x'); DROP TABLE destinos; --"), [])
        self.assertEqual(len(self.destinos.listar()), 1)

    def test_paquete_con_destinos_y_costo(self):
        paquete, d1, d2 = self.armar_paquete()
        leido = self.paquete_dao.buscar_por_id(paquete.id)
        self.assertEqual({d.id for d in leido.destinos}, {d1.id, d2.id})
        self.assertEqual(leido.calcular_costo(), Decimal("459200.00"))  # 410000 x 1,12
        self.assertEqual(len(self.paquete_dao.listar_disponibles()), 1)

    def test_actualizar_paquete_cambia_destinos(self):
        paquete, d1, _ = self.armar_paquete()
        self.paquetes.actualizar(paquete.id, "Solo Paine", self.inicio, self.fin, "10", "0", [d1.id])
        leido = self.paquete_dao.buscar_por_id(paquete.id)
        self.assertEqual([d.id for d in leido.destinos], [d1.id])
        self.assertEqual(leido.calcular_costo(), Decimal("180000.00"))

    def test_flujo_completo_de_reserva(self):
        paquete, _, _ = self.armar_paquete(cupos="4")
        self.entrar("bernardo@correo.cl", "Andes2027x")
        self.assertEqual(self.reservas.cotizar(paquete.id, "3"), Decimal("1377600.00"))
        reserva = self.reservas.reservar(paquete.id, "3")
        self.assertEqual(self.cupos_en_bd(paquete.id), 1)

        historial = self.reservas.historial()
        self.assertEqual([r.id for r in historial], [reserva.id])
        self.assertEqual(historial[0].total, Decimal("1377600.00"))

        from app.servicios.excepciones import ErrorNegocio
        with self.assertRaises(ErrorNegocio):
            self.reservas.reservar(paquete.id, "2")  # solo queda 1 cupo
        self.assertEqual(self.cupos_en_bd(paquete.id), 1)

        self.reservas.cancelar(reserva.id)
        self.assertEqual(self.cupos_en_bd(paquete.id), 4)
        with self.assertRaises(ErrorNegocio):
            self.reservas.cancelar(reserva.id)

    def test_transaccion_revierte_si_no_hay_cupos(self):
        """Simula la carrera: la reserva llega a la BD cuando ya no hay cupos."""
        from app.dao.reserva_dao import CuposInsuficientesError
        from app.modelo import Reserva
        paquete, _, _ = self.armar_paquete(cupos="2")
        cliente = self.usuario_dao.buscar_por_email("bernardo@correo.cl")
        self.reserva_dao.insertar(Reserva(cliente, paquete, 2))
        tardia = Reserva(cliente, paquete, 1)  # objeto con datos desactualizados
        with self.assertRaises(CuposInsuficientesError):
            self.reserva_dao.insertar(tardia)
        self.assertIsNone(tardia.id)
        self.assertEqual(len(self.reserva_dao.listar_por_cliente(cliente)), 1)
        self.assertEqual(self.cupos_en_bd(paquete.id), 0)

    def test_check_de_la_base_impide_sobreventa(self):
        from app.dao.conexion_bd import ErrorIntegridad
        paquete, _, _ = self.armar_paquete(cupos="2")
        with self.assertRaises(ErrorIntegridad):
            with self.bd.transaccion() as cursor:
                cursor.execute("UPDATE paquetes SET cupos_reservados = 5 WHERE id = %s", (paquete.id,))
        self.assertEqual(self.cupos_en_bd(paquete.id), 2)

    def test_reglas_de_eliminacion(self):
        from app.servicios.excepciones import ErrorNegocio
        paquete, d1, _ = self.armar_paquete()
        self.entrar("bernardo@correo.cl", "Andes2027x")
        reserva = self.reservas.reservar(paquete.id, "1")

        self.entrar("admin@va.cl", "Gestor2027x")
        with self.assertRaises(ErrorNegocio):
            self.destinos.eliminar(d1.id)
        with self.assertRaises(ErrorNegocio):
            self.paquetes.eliminar(paquete.id)

        self.entrar("bernardo@correo.cl", "Andes2027x")
        self.reservas.cancelar(reserva.id)
        self.entrar("admin@va.cl", "Gestor2027x")
        self.paquetes.eliminar(paquete.id)  # ahora sí: solo tenía una reserva cancelada
        self.assertIsNone(self.paquete_dao.buscar_por_id(paquete.id))

    def test_no_eliminar_unico_destino_de_un_paquete(self):
        from app.servicios.excepciones import ErrorNegocio
        paquete, d1, d2 = self.armar_paquete()
        self.destinos.eliminar(d2.id)  # el paquete conserva a d1: se permite
        with self.assertRaisesRegex(ErrorNegocio, "único destino de Patagonia Total"):
            self.destinos.eliminar(d1.id)
        self.assertEqual(len(self.paquete_dao.buscar_por_id(paquete.id).destinos), 1)

    def test_bloqueo_persiste_al_reiniciar_la_aplicacion(self):
        from app.servicios.auth_service import MAX_INTENTOS, AuthService
        from app.servicios.excepciones import ErrorAutenticacion
        for _ in range(MAX_INTENTOS):
            with self.assertRaises(ErrorAutenticacion):
                self.auth.iniciar_sesion("bernardo@correo.cl", "mala")
        nueva_instancia = AuthService()  # como si se cerrara y abriera el programa
        with self.assertRaisesRegex(ErrorAutenticacion, "bloqueado"):
            nueva_instancia.iniciar_sesion("bernardo@correo.cl", "Andes2027x")
        with self.bd.transaccion() as cursor:
            cursor.execute("SELECT motivo, count(*) FROM accesos GROUP BY motivo ORDER BY motivo")
            self.assertEqual(cursor.fetchall(), [("BLOQUEADO", 1), ("CLAVE_INCORRECTA", 5)])

    def test_cambio_de_password_persistido(self):
        from app.servicios.auth_service import AuthService
        self.entrar("bernardo@correo.cl", "Andes2027x")
        self.auth.cambiar_password("Andes2027x", "Patagonia88", "Patagonia88")
        otra = AuthService()
        self.assertEqual(otra.iniciar_sesion("bernardo@correo.cl", "Patagonia88").rut, "12345678-5")

    def test_auditoria_es_de_solo_agregado(self):
        from app.dao.acceso_dao import AccesoDAO
        with self.assertRaises(PermissionError):
            AccesoDAO().eliminar(1)

    def test_admin_ve_y_filtra_todas_las_reservas(self):
        paquete, _, _ = self.armar_paquete()
        self.entrar("bernardo@correo.cl", "Andes2027x")
        self.reservas.reservar(paquete.id, "1")
        self.entrar("admin@va.cl", "Gestor2027x")
        self.assertEqual(len(self.reservas.listar_todas()), 1)
        self.assertEqual(len(self.reservas.listar_todas("o'higgins")), 1)
        self.assertEqual(len(self.reservas.listar_todas("nadie")), 0)
        self.assertEqual(len(self.reservas.listar_todas(paquete_id=paquete.id)), 1)


if __name__ == "__main__":
    unittest.main()
