"""Ventana principal: crea los servicios y cambia entre pantallas."""
import tkinter as tk
from tkinter import messagebox, ttk

from app.dao.conexion_bd import ConexionBD, ErrorConexion
from app.modelo import Administrador
from app.servicios.auth_service import AuthService
from app.servicios.destino_service import DestinoService
from app.servicios.paquete_service import PaqueteService
from app.servicios.reserva_service import ReservaService
from app.vista.admin_view import AdminView
from app.vista.cliente_view import ClienteView
from app.vista.componentes import configurar_estilos, mostrar_error
from app.vista.login_view import LoginView
from app.vista.registro_view import RegistroView

SEGUNDOS_REVISION_SESION = 30


class AplicacionViajes(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Viajes Aventura - Sistema de gestión")
        self.geometry("1100x650")
        self.minsize(960, 580)
        configurar_estilos(self)

        # Inyección de dependencias: la vista recibe servicios, nunca DAO ni SQL
        self.auth = AuthService()
        self.destinos = DestinoService(self.auth)
        self.paquetes = PaqueteService(self.auth)
        self.reservas = ReservaService(self.auth)

        self._contenedor = ttk.Frame(self)
        self._contenedor.pack(fill="both", expand=True)
        self._pantalla: ttk.Frame | None = None
        self.protocol("WM_DELETE_WINDOW", self._salir)
        # Cualquier tecla o clic cuenta como actividad para la expiración de la sesión
        self.bind_all("<Any-KeyPress>", lambda _e: self.auth.registrar_actividad(), add="+")
        self.bind_all("<Any-ButtonPress>", lambda _e: self.auth.registrar_actividad(), add="+")
        self.mostrar_login()
        self.after(200, self._verificar_conexion)
        self.after(SEGUNDOS_REVISION_SESION * 1000, self._vigilar_sesion)

    def _vigilar_sesion(self) -> None:
        """Cada 30 s revisa si la sesión expiró por inactividad y vuelve al login."""
        if self.auth.sesion_expirada():
            self.cerrar_sesion()
            messagebox.showwarning("Sesión expirada",
                                   "Su sesión se cerró por inactividad. Inicie sesión nuevamente.",
                                   parent=self)
        self.after(SEGUNDOS_REVISION_SESION * 1000, self._vigilar_sesion)

    def report_callback_exception(self, tipo, valor, traza):
        """Cualquier error no previsto se muestra en un aviso y la app sigue abierta (RNF-12)."""
        mostrar_error(valor, self)

    def _verificar_conexion(self) -> None:
        try:
            ConexionBD().obtener_conexion()
        except ErrorConexion as error:
            messagebox.showerror("Sin conexión", str(error), parent=self)

    def _cambiar_pantalla(self, pantalla: ttk.Frame) -> None:
        if self._pantalla is not None:
            self._pantalla.destroy()
        self._pantalla = pantalla
        pantalla.pack(fill="both", expand=True)

    def mostrar_login(self) -> None:
        self._cambiar_pantalla(LoginView(self._contenedor, self))

    def mostrar_registro(self) -> None:
        self._cambiar_pantalla(RegistroView(self._contenedor, self))

    def mostrar_panel(self, usuario) -> None:
        """Muestra el panel según el tipo de usuario (polimorfismo de roles, RF-03)."""
        if isinstance(usuario, Administrador):
            panel = AdminView(self._contenedor, self, usuario)
            self._cambiar_pantalla(panel)
            panel.destinos.refrescar()
        else:
            panel = ClienteView(self._contenedor, self, usuario)
            self._cambiar_pantalla(panel)
            panel.catalogo.refrescar()

    def cerrar_sesion(self) -> None:
        self.auth.cerrar_sesion()
        self.mostrar_login()

    def _salir(self) -> None:
        ConexionBD().cerrar()
        self.destroy()
