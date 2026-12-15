"""Panel del administrador: destinos, paquetes y reservas. CU-04, CU-05, CU-06, CU-11."""
import tkinter as tk
from tkinter import messagebox, ttk

from app.vista.cambio_clave_view import DialogoCambioClave
from app.vista.componentes import (Encabezado, Tabla, decimal_a_texto, formato_fecha,
                                   formato_moneda, mostrar_error)


class AdminView(ttk.Frame):
    def __init__(self, padre, app, usuario):
        super().__init__(padre)
        Encabezado(self, "Panel de administración", usuario, app.cerrar_sesion,
                   lambda: DialogoCambioClave(self, app)).pack(fill="x")
        pestanas = ttk.Notebook(self)
        pestanas.pack(fill="both", expand=True, padx=12, pady=(0, 12))

        self.destinos = DestinosTab(pestanas, app)
        self.paquetes = PaquetesTab(pestanas, app)
        self.reservas = ReservasTab(pestanas, app)
        self.seguridad = SeguridadTab(pestanas, app)
        pestanas.add(self.destinos, text="Destinos")
        pestanas.add(self.paquetes, text="Paquetes")
        pestanas.add(self.reservas, text="Reservas")
        pestanas.add(self.seguridad, text="Seguridad")
        # Al cambiar de pestaña se recargan los datos (ej.: destinos nuevos en paquetes)
        pestanas.bind("<<NotebookTabChanged>>",
                      lambda _e: self.nametowidget(pestanas.select()).refrescar())


class DestinosTab(ttk.Frame):
    """CRUD de destinos. RF-06 a RF-10."""

    def __init__(self, padre, app):
        super().__init__(padre, padding=12)
        self._servicio = app.destinos
        self._id_actual: int | None = None

        formulario = ttk.LabelFrame(self, text="Datos del destino", padding=12)
        formulario.pack(side="left", fill="y", padx=(0, 12))
        self._entradas: dict[str, ttk.Entry] = {}
        for fila, (clave, etiqueta) in enumerate(
                [("nombre", "Nombre"), ("pais", "País"), ("ciudad", "Ciudad"),
                 ("costo_base", "Costo base ($)")]):
            ttk.Label(formulario, text=etiqueta).grid(row=fila, column=0, sticky="w", pady=4)
            entrada = ttk.Entry(formulario, width=28)
            entrada.grid(row=fila, column=1, pady=4)
            self._entradas[clave] = entrada
        ttk.Label(formulario, text="Descripción").grid(row=4, column=0, sticky="nw", pady=4)
        self._descripcion = tk.Text(formulario, width=28, height=5, wrap="word", font=("Segoe UI", 10))
        self._descripcion.grid(row=4, column=1, pady=4)

        botones = ttk.Frame(formulario)
        botones.grid(row=5, column=0, columnspan=2, pady=(12, 0), sticky="ew")
        ttk.Button(botones, text="Nuevo", command=self._limpiar).pack(side="left", expand=True, fill="x")
        ttk.Button(botones, text="Guardar", style="Primario.TButton",
                   command=self._guardar).pack(side="left", expand=True, fill="x", padx=4)
        ttk.Button(botones, text="Eliminar", command=self._eliminar).pack(side="left", expand=True, fill="x")

        lado_derecho = ttk.Frame(self)
        lado_derecho.pack(side="left", fill="both", expand=True)
        busqueda = ttk.Frame(lado_derecho)
        busqueda.pack(fill="x", pady=(0, 8))
        ttk.Label(busqueda, text="Buscar por nombre o país:").pack(side="left")
        self._texto_busqueda = ttk.Entry(busqueda, width=24)
        self._texto_busqueda.pack(side="left", padx=6)
        self._texto_busqueda.bind("<Return>", lambda _e: self.refrescar())
        ttk.Button(busqueda, text="Buscar", command=self.refrescar).pack(side="left")

        self._tabla = Tabla(lado_derecho, [("nombre", "Nombre", 170), ("pais", "País", 90),
                                           ("ciudad", "Ciudad", 140), ("costo", "Costo base", 90)])
        self._tabla.pack(fill="both", expand=True)
        self._tabla.al_seleccionar(self._cargar_seleccion)
        self._destinos = {}

    def refrescar(self) -> None:
        try:
            destinos = self._servicio.buscar(self._texto_busqueda.get())
        except Exception as error:
            mostrar_error(error, self)
            return
        self._destinos = {d.id: d for d in destinos}
        self._tabla.cargar([(d.id, (d.nombre, d.pais, d.ciudad, formato_moneda(d.costo_base)))
                            for d in destinos])

    def _cargar_seleccion(self) -> None:
        destino = self._destinos.get(self._tabla.id_seleccionado())
        if destino is None:
            return
        self._limpiar(deseleccionar=False)
        self._id_actual = destino.id
        valores = {"nombre": destino.nombre, "pais": destino.pais, "ciudad": destino.ciudad,
                   "costo_base": decimal_a_texto(destino.costo_base)}
        for clave, valor in valores.items():
            self._entradas[clave].delete(0, "end")  # evita mezclar con valores por defecto
            self._entradas[clave].insert(0, valor)
        self._descripcion.insert("1.0", destino.descripcion)

    def _limpiar(self, deseleccionar: bool = True) -> None:
        self._id_actual = None
        for entrada in self._entradas.values():
            entrada.delete(0, "end")
        self._descripcion.delete("1.0", "end")
        if deseleccionar:
            self._tabla.arbol.selection_remove(self._tabla.arbol.selection())

    def _guardar(self) -> None:
        datos = {clave: e.get() for clave, e in self._entradas.items()}
        datos["descripcion"] = self._descripcion.get("1.0", "end")
        try:
            if self._id_actual is None:
                self._servicio.crear(**datos)
                mensaje = "Destino registrado."
            else:
                self._servicio.actualizar(self._id_actual, **datos)
                mensaje = "Destino actualizado."
        except Exception as error:
            mostrar_error(error, self)
            return
        messagebox.showinfo("Destinos", mensaje, parent=self)
        self._limpiar()
        self.refrescar()

    def _eliminar(self) -> None:
        if self._id_actual is None:
            messagebox.showinfo("Destinos", "Seleccione un destino de la tabla.", parent=self)
            return
        if not messagebox.askyesno("Confirmar", "¿Eliminar el destino seleccionado?", parent=self):
            return
        try:
            self._servicio.eliminar(self._id_actual)
        except Exception as error:
            mostrar_error(error, self)
            return
        self._limpiar()
        self.refrescar()


class PaquetesTab(ttk.Frame):
    """Creación y mantención de paquetes con costo calculado automáticamente. RF-11 a RF-15."""

    def __init__(self, padre, app):
        super().__init__(padre, padding=12)
        self._servicio = app.paquetes
        self._servicio_destinos = app.destinos
        self._id_actual: int | None = None
        self._ids_destinos: list[int] = []  # posición en la lista -> id del destino
        self._paquetes = {}

        formulario = ttk.LabelFrame(self, text="Datos del paquete", padding=12)
        formulario.pack(side="left", fill="y", padx=(0, 12))
        self._entradas: dict[str, ttk.Entry] = {}
        for fila, (clave, etiqueta) in enumerate(
                [("nombre", "Nombre"), ("fecha_inicio", "Inicio (DD-MM-AAAA)"),
                 ("fecha_fin", "Término (DD-MM-AAAA)"), ("cupos", "Cupos"),
                 ("cargo", "Cargo agencia (%)")]):
            ttk.Label(formulario, text=etiqueta).grid(row=fila, column=0, sticky="w", pady=4)
            entrada = ttk.Entry(formulario, width=24)
            entrada.grid(row=fila, column=1, pady=4)
            self._entradas[clave] = entrada
        self._entradas["cargo"].insert(0, "10")
        self._entradas["cargo"].bind("<KeyRelease>", lambda _e: self._actualizar_costo())

        ttk.Label(formulario, text="Destinos (Ctrl+clic\npara elegir varios)").grid(
            row=5, column=0, sticky="nw", pady=4)
        self._lista_destinos = tk.Listbox(formulario, selectmode="extended", height=7,
                                          width=30, exportselection=False)
        self._lista_destinos.grid(row=5, column=1, pady=4)
        self._lista_destinos.bind("<<ListboxSelect>>", lambda _e: self._actualizar_costo())

        ttk.Label(formulario, text="Costo por persona").grid(row=6, column=0, sticky="w", pady=(8, 0))
        self._costo = ttk.Label(formulario, text="$0", style="Total.TLabel")
        self._costo.grid(row=6, column=1, sticky="w", pady=(8, 0))

        botones = ttk.Frame(formulario)
        botones.grid(row=7, column=0, columnspan=2, pady=(12, 0), sticky="ew")
        ttk.Button(botones, text="Nuevo", command=self._limpiar).pack(side="left", expand=True, fill="x")
        ttk.Button(botones, text="Guardar", style="Primario.TButton",
                   command=self._guardar).pack(side="left", expand=True, fill="x", padx=4)
        ttk.Button(botones, text="Eliminar", command=self._eliminar).pack(side="left", expand=True, fill="x")

        self._tabla = Tabla(self, [("nombre", "Nombre", 140), ("inicio", "Inicio", 85),
                                   ("fin", "Término", 85), ("cupos", "Disp./Total", 80),
                                   ("destinos", "Destinos", 190), ("costo", "Costo p/p", 90)])
        self._tabla.pack(side="left", fill="both", expand=True)
        self._tabla.al_seleccionar(self._cargar_seleccion)

    def refrescar(self) -> None:
        try:
            destinos = self._servicio_destinos.listar()
            paquetes = self._servicio.listar()
        except Exception as error:
            mostrar_error(error, self)
            return
        self._ids_destinos = [d.id for d in destinos]
        self._lista_destinos.delete(0, "end")
        for destino in destinos:
            self._lista_destinos.insert("end", f"{destino.nombre} - {formato_moneda(destino.costo_base)}")
        self._paquetes = {p.id: p for p in paquetes}
        self._tabla.cargar([
            (p.id, (p.nombre, formato_fecha(p.fecha_inicio), formato_fecha(p.fecha_fin),
                    f"{p.cupos_disponibles()}/{p.cupos_totales}",
                    ", ".join(d.nombre for d in p.destinos), formato_moneda(p.calcular_costo())))
            for p in paquetes])
        self._limpiar()

    def _ids_seleccionados(self) -> list[int]:
        return [self._ids_destinos[i] for i in self._lista_destinos.curselection()]

    def _actualizar_costo(self) -> None:
        costo = self._servicio.calcular_costo_preliminar(self._ids_seleccionados(),
                                                         self._entradas["cargo"].get())
        self._costo.config(text=formato_moneda(costo))

    def _cargar_seleccion(self) -> None:
        paquete = self._paquetes.get(self._tabla.id_seleccionado())
        if paquete is None:
            return
        self._limpiar(deseleccionar=False)
        self._id_actual = paquete.id
        valores = {"nombre": paquete.nombre, "fecha_inicio": formato_fecha(paquete.fecha_inicio),
                   "fecha_fin": formato_fecha(paquete.fecha_fin), "cupos": str(paquete.cupos_totales),
                   "cargo": decimal_a_texto(paquete.cargo_agencia)}
        for clave, valor in valores.items():
            self._entradas[clave].delete(0, "end")  # evita mezclar con valores por defecto
            self._entradas[clave].insert(0, valor)
        ids_del_paquete = {d.id for d in paquete.destinos}
        for posicion, id_destino in enumerate(self._ids_destinos):
            if id_destino in ids_del_paquete:
                self._lista_destinos.selection_set(posicion)
        self._actualizar_costo()

    def _limpiar(self, deseleccionar: bool = True) -> None:
        self._id_actual = None
        for entrada in self._entradas.values():
            entrada.delete(0, "end")
        self._entradas["cargo"].insert(0, "10")
        self._lista_destinos.selection_clear(0, "end")
        self._costo.config(text="$0")
        if deseleccionar:
            self._tabla.arbol.selection_remove(self._tabla.arbol.selection())

    def _guardar(self) -> None:
        datos = {clave: e.get() for clave, e in self._entradas.items()}
        datos["ids_destinos"] = self._ids_seleccionados()
        try:
            if self._id_actual is None:
                self._servicio.crear(**datos)
                mensaje = "Paquete creado."
            else:
                self._servicio.actualizar(self._id_actual, **datos)
                mensaje = "Paquete actualizado."
        except Exception as error:
            mostrar_error(error, self)
            return
        messagebox.showinfo("Paquetes", mensaje, parent=self)
        self.refrescar()

    def _eliminar(self) -> None:
        if self._id_actual is None:
            messagebox.showinfo("Paquetes", "Seleccione un paquete de la tabla.", parent=self)
            return
        if not messagebox.askyesno("Confirmar", "¿Eliminar el paquete seleccionado?", parent=self):
            return
        try:
            self._servicio.eliminar(self._id_actual)
        except Exception as error:
            mostrar_error(error, self)
            return
        self.refrescar()


class ReservasTab(ttk.Frame):
    """Consulta de todas las reservas con filtro por cliente. RF-22."""

    def __init__(self, padre, app):
        super().__init__(padre, padding=12)
        self._servicio = app.reservas
        filtro = ttk.Frame(self)
        filtro.pack(fill="x", pady=(0, 8))
        ttk.Label(filtro, text="Cliente (nombre, RUT o email):").pack(side="left")
        self._texto = ttk.Entry(filtro, width=28)
        self._texto.pack(side="left", padx=6)
        self._texto.bind("<Return>", lambda _e: self.refrescar())
        ttk.Button(filtro, text="Filtrar", command=self.refrescar).pack(side="left")
        self._resumen = ttk.Label(filtro, style="Ayuda.TLabel")
        self._resumen.pack(side="right")

        self._tabla = Tabla(self, [("id", "N.°", 50), ("fecha", "Fecha", 120),
                                   ("cliente", "Cliente", 160), ("rut", "RUT", 95),
                                   ("paquete", "Paquete", 150), ("personas", "Pers.", 50),
                                   ("total", "Total", 95), ("estado", "Estado", 95)], alto=16)
        self._tabla.pack(fill="both", expand=True)

    def refrescar(self) -> None:
        try:
            reservas = self._servicio.listar_todas(self._texto.get())
        except Exception as error:
            mostrar_error(error, self)
            return
        self._tabla.cargar([
            (r.id, (r.id, formato_fecha(r.fecha), r.cliente.nombre, r.cliente.rut, r.paquete.nombre,
                    r.personas, formato_moneda(r.total), r.estado.value.capitalize()))
            for r in reservas])
        activas = sum(1 for r in reservas if r.esta_activa())
        self._resumen.config(text=f"{len(reservas)} reservas ({activas} confirmadas)")


MOTIVOS = {
    "OK": "Inicio de sesión",
    "CLAVE_INCORRECTA": "Contraseña incorrecta",
    "EMAIL_DESCONOCIDO": "Email no registrado",
    "BLOQUEADO": "Intento durante bloqueo",
    "CAMBIO_CLAVE": "Cambio de contraseña",
    "CAMBIO_CLAVE_FALLIDO": "Cambio de contraseña rechazado",
}


class SeguridadTab(ttk.Frame):
    """Registro de auditoría de accesos: permite detectar ataques de fuerza bruta."""

    def __init__(self, padre, app):
        super().__init__(padre, padding=12)
        self._auth = app.auth
        barra = ttk.Frame(self)
        barra.pack(fill="x", pady=(0, 8))
        ttk.Label(barra, text="Últimos 200 eventos de acceso (no se guardan contraseñas).",
                  style="Ayuda.TLabel").pack(side="left")
        ttk.Button(barra, text="Actualizar", command=self.refrescar).pack(side="right")
        self._resumen = ttk.Label(barra, style="Ayuda.TLabel")
        self._resumen.pack(side="right", padx=12)
        self._tabla = Tabla(self, [("fecha", "Fecha y hora", 140), ("email", "Email", 220),
                                   ("resultado", "Resultado", 90), ("detalle", "Detalle", 220)],
                            alto=16)
        self._tabla.pack(fill="both", expand=True)

    def refrescar(self) -> None:
        try:
            eventos = self._auth.listar_accesos()
        except Exception as error:
            mostrar_error(error, self)
            return
        self._tabla.cargar([
            (i, (fecha.strftime("%d-%m-%Y %H:%M:%S"), email, "Correcto" if exito else "Fallido",
                 MOTIVOS.get(motivo, motivo)))
            for i, (fecha, email, exito, motivo) in enumerate(eventos)])
        fallidos = sum(1 for e in eventos if not e[2])
        self._resumen.config(text=f"{fallidos} fallidos de {len(eventos)}")
