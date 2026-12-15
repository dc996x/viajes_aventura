"""Ventana para que cualquier usuario cambie su contraseña."""
import tkinter as tk
from tkinter import messagebox, ttk

from app.servicios.excepciones import ErrorSesionExpirada
from app.vista.componentes import mostrar_error

CAMPOS = [("actual", "Contraseña actual"), ("nueva", "Nueva contraseña"),
          ("confirmacion", "Repetir nueva contraseña")]


class DialogoCambioClave(tk.Toplevel):
    def __init__(self, padre, app):
        super().__init__(padre)
        self._app = app
        self._padre = padre
        self.title("Cambiar contraseña")
        self.resizable(False, False)
        self.transient(padre.winfo_toplevel())

        marco = ttk.Frame(self, padding=20)
        marco.pack(fill="both", expand=True)
        self._entradas: dict[str, ttk.Entry] = {}
        for fila, (clave, etiqueta) in enumerate(CAMPOS):
            ttk.Label(marco, text=etiqueta).grid(row=fila, column=0, sticky="w", pady=4, padx=(0, 12))
            entrada = ttk.Entry(marco, width=28, show="•")
            entrada.grid(row=fila, column=1, pady=4)
            self._entradas[clave] = entrada
        ttk.Label(marco, text="Mínimo 8 caracteres, con letras y números. No use su nombre,\n"
                              "email o RUT, ni contraseñas comunes como 'Clave123'.",
                  style="Ayuda.TLabel").grid(row=3, column=0, columnspan=2, sticky="w", pady=(4, 12))
        botones = ttk.Frame(marco)
        botones.grid(row=4, column=0, columnspan=2, sticky="e")
        ttk.Button(botones, text="Cancelar", command=self.destroy).pack(side="right")
        ttk.Button(botones, text="Guardar", style="Primario.TButton",
                   command=self._guardar).pack(side="right", padx=(0, 8))

        self._entradas["actual"].focus_set()
        self.grab_set()  # ventana modal: no se puede usar el panel hasta cerrarla

    def _guardar(self) -> None:
        datos = {clave: entrada.get() for clave, entrada in self._entradas.items()}
        try:
            self._app.auth.cambiar_password(**datos)
        except ErrorSesionExpirada as error:
            self.destroy()
            mostrar_error(error, self._padre)
            return
        except Exception as error:
            for entrada in self._entradas.values():
                entrada.delete(0, "end")  # no dejar claves escritas en pantalla
            mostrar_error(error, self)
            return
        messagebox.showinfo("Contraseña", "La contraseña se cambió correctamente.", parent=self)
        self.destroy()
