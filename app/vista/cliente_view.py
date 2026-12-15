"""Panel del cliente: catálogo con reserva e historial. CU-07 a CU-10."""
from tkinter import messagebox, ttk

from app.vista.cambio_clave_view import DialogoCambioClave
from app.vista.componentes import Encabezado, Tabla, formato_fecha, formato_moneda, mostrar_error


class ClienteView(ttk.Frame):
    def __init__(self, padre, app, usuario):
        super().__init__(padre)
        Encabezado(self, "Viajes Aventura", usuario, app.cerrar_sesion,
                   lambda: DialogoCambioClave(self, app)).pack(fill="x")
        pestanas = ttk.Notebook(self)
        pestanas.pack(fill="both", expand=True, padx=12, pady=(0, 12))
        self.catalogo = CatalogoTab(pestanas, app)
        self.historial = HistorialTab(pestanas, app)
        pestanas.add(self.catalogo, text="Paquetes disponibles")
        pestanas.add(self.historial, text="Mis reservas")
        pestanas.bind("<<NotebookTabChanged>>",
                      lambda _e: self.nametowidget(pestanas.select()).refrescar())


class CatalogoTab(ttk.Frame):
    """Lista de paquetes con cupos y formulario de reserva. RF-14, RF-16, RF-17 a RF-19."""

    def __init__(self, padre, app):
        super().__init__(padre, padding=12)
        self._paquetes_srv = app.paquetes
        self._reservas_srv = app.reservas
        self._paquetes = {}

        self._tabla = Tabla(self, [("nombre", "Paquete", 140), ("destinos", "Destinos", 220),
                                   ("inicio", "Inicio", 85), ("fin", "Término", 85),
                                   ("cupos", "Cupos libres", 85), ("costo", "Precio p/p", 95)])
        self._tabla.pack(fill="both", expand=True)
        self._tabla.al_seleccionar(self._actualizar_total)

        panel = ttk.LabelFrame(self, text="Reservar", padding=12)
        panel.pack(fill="x", pady=(12, 0))
        self._detalle = ttk.Label(panel, text="Seleccione un paquete de la lista.")
        self._detalle.grid(row=0, column=0, columnspan=4, sticky="w", pady=(0, 8))
        ttk.Label(panel, text="Personas:").grid(row=1, column=0, sticky="w")
        self._personas = ttk.Spinbox(panel, from_=1, to=20, width=6,
                                     command=self._actualizar_total)
        self._personas.set(1)
        self._personas.grid(row=1, column=1, padx=6)
        self._personas.bind("<KeyRelease>", lambda _e: self._actualizar_total())
        ttk.Label(panel, text="Total:").grid(row=1, column=2, padx=(24, 6))
        self._total = ttk.Label(panel, text="$0", style="Total.TLabel")
        self._total.grid(row=1, column=3, sticky="w")
        ttk.Button(panel, text="Reservar", style="Primario.TButton",
                   command=self._reservar).grid(row=1, column=4, padx=(24, 0))

    def refrescar(self) -> None:
        try:
            paquetes = self._paquetes_srv.listar_disponibles()
        except Exception as error:
            mostrar_error(error, self)
            return
        self._paquetes = {p.id: p for p in paquetes}
        self._tabla.cargar([
            (p.id, (p.nombre, ", ".join(d.nombre for d in p.destinos),
                    formato_fecha(p.fecha_inicio), formato_fecha(p.fecha_fin),
                    p.cupos_disponibles(), formato_moneda(p.calcular_costo())))
            for p in paquetes])
        self._detalle.config(text="Seleccione un paquete de la lista." if paquetes
                             else "No hay paquetes disponibles por ahora.")
        self._total.config(text="$0")

    def _actualizar_total(self) -> None:
        paquete = self._paquetes.get(self._tabla.id_seleccionado())
        if paquete is None:
            return
        self._detalle.config(text=f"{paquete.nombre}: {paquete.cupos_disponibles()} cupos libres, "
                                  f"{formato_moneda(paquete.calcular_costo())} por persona.")
        personas = self._personas.get().strip()
        if personas.isdigit() and int(personas) > 0:
            self._total.config(text=formato_moneda(paquete.calcular_costo() * int(personas)))
        else:
            self._total.config(text="$0")

    def _reservar(self) -> None:
        paquete_id = self._tabla.id_seleccionado()
        if paquete_id is None:
            messagebox.showinfo("Reservar", "Seleccione un paquete de la lista.", parent=self)
            return
        try:
            total = self._reservas_srv.cotizar(paquete_id, self._personas.get())
            paquete = self._paquetes[paquete_id]
            if not messagebox.askyesno(
                    "Confirmar reserva",
                    f"Paquete: {paquete.nombre}\nPersonas: {self._personas.get()}\n"
                    f"Total: {formato_moneda(total)}\n\n¿Confirma la reserva?", parent=self):
                return
            reserva = self._reservas_srv.reservar(paquete_id, self._personas.get())
        except Exception as error:
            mostrar_error(error, self)
            self.refrescar()
            return
        messagebox.showinfo("Reserva confirmada",
                            f"Reserva N.° {reserva.id} confirmada.\n"
                            f"{reserva.paquete.nombre}, {reserva.personas} persona(s).\n"
                            f"Total: {formato_moneda(reserva.total)}", parent=self)
        self._personas.set(1)
        self.refrescar()


class HistorialTab(ttk.Frame):
    """Historial de reservas del cliente con opción de cancelar. RF-20, RF-21."""

    def __init__(self, padre, app):
        super().__init__(padre, padding=12)
        self._servicio = app.reservas
        self._tabla = Tabla(self, [("id", "N.°", 50), ("fecha", "Reservada el", 125),
                                   ("paquete", "Paquete", 160), ("viaje", "Fechas del viaje", 160),
                                   ("personas", "Pers.", 50), ("total", "Total", 95),
                                   ("estado", "Estado", 95)], alto=14)
        self._tabla.pack(fill="both", expand=True)
        botones = ttk.Frame(self)
        botones.pack(fill="x", pady=(12, 0))
        ttk.Button(botones, text="Cancelar reserva seleccionada",
                   command=self._cancelar).pack(side="left")
        ttk.Button(botones, text="Actualizar", command=self.refrescar).pack(side="left", padx=8)

    def refrescar(self) -> None:
        try:
            reservas = self._servicio.historial()
        except Exception as error:
            mostrar_error(error, self)
            return
        self._tabla.cargar([
            (r.id, (r.id, formato_fecha(r.fecha), r.paquete.nombre,
                    f"{formato_fecha(r.paquete.fecha_inicio)} al {formato_fecha(r.paquete.fecha_fin)}",
                    r.personas, formato_moneda(r.total), r.estado.value.capitalize()))
            for r in reservas])

    def _cancelar(self) -> None:
        reserva_id = self._tabla.id_seleccionado()
        if reserva_id is None:
            messagebox.showinfo("Cancelar", "Seleccione una reserva de la lista.", parent=self)
            return
        if not messagebox.askyesno("Confirmar", f"¿Cancelar la reserva N.° {reserva_id}?\n"
                                   "Los cupos se liberarán para otros clientes.", parent=self):
            return
        try:
            self._servicio.cancelar(reserva_id)
        except Exception as error:
            mostrar_error(error, self)
            return
        messagebox.showinfo("Cancelar", "La reserva fue cancelada.", parent=self)
        self.refrescar()
