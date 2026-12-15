"""Pantalla de inicio de sesión. CU-02."""
from tkinter import ttk

from app.vista.componentes import mostrar_error


class LoginView(ttk.Frame):
    def __init__(self, padre, app):
        super().__init__(padre, padding=40)
        self._app = app

        caja = ttk.Frame(self)
        caja.place(relx=0.5, rely=0.45, anchor="center")

        ttk.Label(caja, text="Viajes Aventura", style="Titulo.TLabel").grid(
            row=0, column=0, columnspan=2, pady=(0, 4))
        ttk.Label(caja, text="Inicie sesión para continuar", style="Ayuda.TLabel").grid(
            row=1, column=0, columnspan=2, pady=(0, 20))

        ttk.Label(caja, text="Email").grid(row=2, column=0, sticky="w", pady=4)
        self.email = ttk.Entry(caja, width=32)
        self.email.grid(row=2, column=1, pady=4)

        ttk.Label(caja, text="Contraseña").grid(row=3, column=0, sticky="w", pady=4)
        self.clave = ttk.Entry(caja, width=32, show="•")
        self.clave.grid(row=3, column=1, pady=4)

        ttk.Button(caja, text="Ingresar", style="Primario.TButton",
                   command=self._ingresar).grid(row=4, column=0, columnspan=2,
                                               sticky="ew", pady=(16, 6))
        ttk.Button(caja, text="¿No tiene cuenta? Regístrese",
                   command=app.mostrar_registro).grid(row=5, column=0, columnspan=2, sticky="ew")

        self.email.focus_set()
        self.clave.bind("<Return>", lambda _e: self._ingresar())
        self.email.bind("<Return>", lambda _e: self.clave.focus_set())

    def _ingresar(self) -> None:
        try:
            usuario = self._app.auth.iniciar_sesion(self.email.get(), self.clave.get())
        except Exception as error:
            self.clave.delete(0, "end")
            mostrar_error(error, self)
            return
        self._app.mostrar_panel(usuario)
