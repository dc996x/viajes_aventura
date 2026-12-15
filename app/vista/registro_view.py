"""Pantalla de registro de clientes. CU-01."""
from tkinter import messagebox, ttk

from app.vista.componentes import mostrar_error

CAMPOS = [
    ("nombre", "Nombre completo", {}),
    ("rut", "RUT (12345678-9)", {}),
    ("email", "Email", {}),
    ("telefono", "Teléfono (opcional)", {}),
    ("clave", "Contraseña", {"show": "•"}),
    ("confirmacion", "Repetir contraseña", {"show": "•"}),
]


class RegistroView(ttk.Frame):
    def __init__(self, padre, app):
        super().__init__(padre, padding=40)
        self._app = app
        self._entradas: dict[str, ttk.Entry] = {}

        caja = ttk.Frame(self)
        caja.place(relx=0.5, rely=0.45, anchor="center")
        ttk.Label(caja, text="Crear cuenta de cliente", style="Titulo.TLabel").grid(
            row=0, column=0, columnspan=2, pady=(0, 16))

        for fila, (clave, etiqueta, opciones) in enumerate(CAMPOS, start=1):
            ttk.Label(caja, text=etiqueta).grid(row=fila, column=0, sticky="w", pady=4, padx=(0, 12))
            entrada = ttk.Entry(caja, width=34, **opciones)
            entrada.grid(row=fila, column=1, pady=4)
            self._entradas[clave] = entrada

        ttk.Label(caja, text="Mínimo 8 caracteres, con al menos una letra y un número.",
                  style="Ayuda.TLabel").grid(row=len(CAMPOS) + 1, column=0, columnspan=2,
                                             sticky="w", pady=(4, 12))
        ttk.Button(caja, text="Registrarme", style="Primario.TButton",
                   command=self._registrar).grid(row=len(CAMPOS) + 2, column=0, columnspan=2,
                                                 sticky="ew", pady=(0, 6))
        ttk.Button(caja, text="Volver al inicio de sesión",
                   command=app.mostrar_login).grid(row=len(CAMPOS) + 3, column=0, columnspan=2,
                                                   sticky="ew")
        self._entradas["nombre"].focus_set()

    def _registrar(self) -> None:
        datos = {clave: entrada.get() for clave, entrada in self._entradas.items()}
        try:
            cliente = self._app.auth.registrar(**datos)
        except Exception as error:
            mostrar_error(error, self)
            return
        messagebox.showinfo("Cuenta creada",
                            f"Bienvenido/a, {cliente.nombre}. Ya puede iniciar sesión.", parent=self)
        self._app.mostrar_login()
