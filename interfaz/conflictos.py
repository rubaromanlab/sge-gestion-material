"""
conflictos.py
-------------
Ventana "Conflictos": los choques entre dos fechas, sin repetir el mismo dos veces.
Doble clic abre la primera sesión implicada para resolverlo.
"""

from datetime import timedelta
import tkinter as tk
from tkinter import messagebox, ttk

from interfaz.dialogo import Dialogo
from interfaz.tabla_filtrable import TablaFiltrable
from interfaz.utilidades import describir_sesiones, iso_a_texto, texto_a_iso


class VentanaConflictos(Dialogo):

    def __init__(self, padre, datos, lunes, al_abrir_sesion):
        """lunes: semana que se está viendo. Se buscan conflictos en ella y en la siguiente."""
        super().__init__(padre, "Conflictos", redimensionable=True)
        self.datos = datos
        self.al_abrir_sesion = al_abrir_sesion
        self.var_desde = tk.StringVar(value=f"{lunes:%d/%m/%Y}")
        self.var_hasta = tk.StringVar(value=f"{lunes + timedelta(days=13):%d/%m/%Y}")

        barra = ttk.Frame(self.cuerpo)
        barra.pack(fill="x", pady=(0, 10))
        ttk.Label(barra, text="Desde").pack(side="left")
        ttk.Entry(barra, textvariable=self.var_desde, width=11).pack(side="left", padx=6)
        ttk.Label(barra, text="hasta").pack(side="left")
        ttk.Entry(barra, textvariable=self.var_hasta, width=11).pack(side="left", padx=6)
        ttk.Button(barra, text="Buscar", command=self.buscar).pack(side="left")
        ttk.Label(self.cuerpo, text="Doble clic para abrir la primera sesión del conflicto",
                  style="Suave.TLabel").pack(side="bottom", anchor="w", pady=(8, 0))
        self.tabla = TablaFiltrable(
            self.cuerpo, filtros=[("tipo", "Tipo")], al_doble_click=self._abrir,
            columnas=[("fecha_texto", "Fecha", 90), ("tipo", "Tipo", 80), ("recurso", "Qué choca", 190),
                      ("falta", "Faltan", 60), ("implicadas", "Sesiones", 560)])
        self.tabla.pack(fill="both", expand=True)
        self.buscar()
        self.mostrar()

    def buscar(self):
        try:
            desde, hasta = texto_a_iso(self.var_desde.get()), texto_a_iso(self.var_hasta.get())
        except ValueError:
            messagebox.showwarning("Fechas", "Escribe las fechas así: 07/12/2026", parent=self)
            return
        filas = self.datos.disponibilidad.conflictos(desde, hasta)
        for c in filas:
            c["fecha_texto"] = iso_a_texto(c["fecha"])
            c["fecha_texto_orden"] = c["fecha"]
            c["recurso"] = c["nombre_material"] if c["tipo"] == "material" else c["nombre_espacio"]
            c["implicadas"] = describir_sesiones(self.datos, c["sesiones"])
        self.tabla.cargar(filas)

    def al_deshacer(self):
        self.buscar()

    def _abrir(self, conflicto):
        self.destroy()
        self.al_abrir_sesion(conflicto["sesiones"][0])
