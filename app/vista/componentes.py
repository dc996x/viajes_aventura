"""Componentes reutilizables de la interfaz y formato de datos."""
import logging
import tkinter as tk
import uuid
from datetime import date, datetime
from decimal import Decimal
from tkinter import messagebox, ttk

from app.dao.conexion_bd import ErrorConexion, ErrorPersistencia
from app.servicios.excepciones import ErrorAplicacion, ErrorSesionExpirada

REGISTRO = logging.getLogger("viajes.vista")

COLOR_FONDO = "#f4f6f8"
COLOR_PRIMARIO = "#1f6feb"


def formato_moneda(valor: Decimal) -> str:
    """150000.00 -> '$150.000' (peso chileno, sin decimales)."""
    entero = int(Decimal(valor).quantize(Decimal("1")))
    return "$" + f"{entero:,}".replace(",", ".")


def decimal_a_texto(valor: Decimal) -> str:
    """Decimal('180000.00') -> '180000'; Decimal('12.50') -> '12.5'.

    No se usa normalize() porque devuelve notación científica: Decimal('10.00').normalize() == '1E+1'.
    """
    texto = format(Decimal(valor), "f")
    return texto.rstrip("0").rstrip(".") if "." in texto else texto


def formato_fecha(valor: date | datetime) -> str:
    if isinstance(valor, datetime):
        return valor.strftime("%d-%m-%Y %H:%M")
    return valor.strftime("%d-%m-%Y")


def mostrar_error(error: Exception, ventana=None) -> None:
    """Traduce cada tipo de error a un mensaje comprensible (RNF-05, RNF-12).

    Los errores técnicos NO muestran su detalle (nombres de tablas, restricciones,
    SQL): eso ayudaría a un atacante. El detalle queda en logs/app.log con un código
    que el usuario puede informar a soporte.
    """
    if isinstance(error, ErrorSesionExpirada):
        messagebox.showwarning("Sesión expirada", str(error), parent=ventana)
        raiz = ventana.winfo_toplevel() if ventana is not None else None
        if raiz is not None and hasattr(raiz, "mostrar_login"):
            raiz.after(0, raiz.mostrar_login)  # se ejecuta al terminar el evento actual
    elif isinstance(error, ErrorAplicacion):
        messagebox.showwarning("Atención", str(error), parent=ventana)
    elif isinstance(error, ErrorConexion):
        REGISTRO.warning("Problema de conexión: %s", error.__cause__ or error)
        messagebox.showerror("Sin conexión", str(error), parent=ventana)
    else:
        codigo = uuid.uuid4().hex[:8].upper()
        REGISTRO.error("Incidente %s", codigo, exc_info=error)
        titulo = "Error de datos" if isinstance(error, ErrorPersistencia) else "Error inesperado"
        messagebox.showerror(titulo,
                             "No se pudo completar la operación.\n\n"
                             f"El detalle técnico quedó registrado con el código {codigo}.",
                             parent=ventana)


def configurar_estilos(raiz: tk.Tk) -> None:
    estilo = ttk.Style(raiz)
    if "clam" in estilo.theme_names():
        estilo.theme_use("clam")
    estilo.configure("TFrame", background=COLOR_FONDO)
    estilo.configure("TLabel", background=COLOR_FONDO, font=("Segoe UI", 10))
    estilo.configure("Titulo.TLabel", font=("Segoe UI", 16, "bold"))
    estilo.configure("Subtitulo.TLabel", font=("Segoe UI", 11, "bold"))
    estilo.configure("Ayuda.TLabel", foreground="#57606a", font=("Segoe UI", 9))
    estilo.configure("Total.TLabel", foreground=COLOR_PRIMARIO, font=("Segoe UI", 12, "bold"))
    estilo.configure("TLabelframe", background=COLOR_FONDO)
    estilo.configure("TLabelframe.Label", background=COLOR_FONDO, font=("Segoe UI", 10, "bold"))
    estilo.configure("Primario.TButton", foreground="white", background=COLOR_PRIMARIO)
    estilo.map("Primario.TButton", background=[("active", "#1a5fcc")])
    estilo.configure("Treeview", rowheight=24)


class Tabla(ttk.Frame):
    """Treeview con barra de desplazamiento. Cada fila guarda el id del objeto."""

    def __init__(self, padre, columnas: list[tuple[str, str, int]], alto: int = 12):
        super().__init__(padre)
        claves = [c[0] for c in columnas]
        self.arbol = ttk.Treeview(self, columns=claves, show="headings", height=alto,
                                  selectmode="browse")
        for clave, titulo, ancho in columnas:
            self.arbol.heading(clave, text=titulo)
            self.arbol.column(clave, width=ancho, anchor="w")
        barra = ttk.Scrollbar(self, orient="vertical", command=self.arbol.yview)
        self.arbol.configure(yscrollcommand=barra.set)
        self.arbol.grid(row=0, column=0, sticky="nsew")
        barra.grid(row=0, column=1, sticky="ns")
        self.columnconfigure(0, weight=1)
        self.rowconfigure(0, weight=1)

    def cargar(self, filas: list[tuple[int, tuple]]) -> None:
        """filas = [(id, (valor_columna_1, valor_columna_2, ...)), ...]"""
        self.arbol.delete(*self.arbol.get_children())
        for id_, valores in filas:
            self.arbol.insert("", "end", iid=str(id_), values=valores)

    def id_seleccionado(self) -> int | None:
        seleccion = self.arbol.selection()
        return int(seleccion[0]) if seleccion else None

    def al_seleccionar(self, funcion) -> None:
        self.arbol.bind("<<TreeviewSelect>>", lambda _evento: funcion())


class Encabezado(ttk.Frame):
    """Barra superior con título, usuario conectado, cambio de contraseña y cierre de sesión."""

    def __init__(self, padre, titulo: str, usuario, al_cerrar_sesion, al_cambiar_clave):
        super().__init__(padre, padding=(16, 12))
        ttk.Label(self, text=titulo, style="Titulo.TLabel").pack(side="left")
        ttk.Button(self, text="Cerrar sesión", command=al_cerrar_sesion).pack(side="right")
        ttk.Button(self, text="Cambiar contraseña", command=al_cambiar_clave).pack(side="right",
                                                                                padx=(0, 8))
        ttk.Label(self, text=f"{usuario.nombre} ({usuario.rol.lower()})",
                  style="Ayuda.TLabel").pack(side="right", padx=12)
