"""
calendario.py
-------------
Pestaña "Mes": un calendario con los días que tienen sesiones en verde.
Al pulsar un día se abre su semana en la pestaña Semana.
"""

import calendar
from datetime import date
import tkinter as tk
from tkinter import ttk

from interfaz.utilidades import COLORES, DIAS_SEMANA

MESES = ["Enero", "Febrero", "Marzo", "Abril", "Mayo", "Junio", "Julio", "Agosto",
         "Septiembre", "Octubre", "Noviembre", "Diciembre"]
FONDO_OTRO_MES = "#ececec"
BORDE = "#b8b5ae"
BORDE_HOY = "#1d3d8f"


class VistaMes(ttk.Frame):

    def __init__(self, padre, datos, al_elegir_dia, dia_inicial):
        """al_elegir_dia: función que recibe la fecha pulsada ('AAAA-MM-DD')."""
        super().__init__(padre, padding=12)
        self.datos = datos
        self.al_elegir_dia = al_elegir_dia
        self.anio, self.mes = dia_inicial.year, dia_inicial.month

        cabecera = ttk.Frame(self)
        cabecera.pack(fill="x", pady=(0, 10))
        ttk.Button(cabecera, text="◀", width=4, command=lambda: self._mover(-1)).pack(side="left")
        self.etiqueta = ttk.Label(cabecera, style="Titulo.TLabel", width=20, anchor="center")
        self.etiqueta.pack(side="left", padx=6)
        ttk.Button(cabecera, text="▶", width=4, command=lambda: self._mover(1)).pack(side="left")
        ttk.Button(cabecera, text="Hoy", width=6, command=self._ir_a_hoy).pack(side="left", padx=10)

        pie = ttk.Frame(self)
        pie.pack(side="bottom", fill="x", pady=(8, 0))
        tk.Label(pie, text="  ", bg=COLORES["verde"], relief="solid", borderwidth=1).pack(side="left")
        ttk.Label(pie, text="Hay sesiones ese día", style="Suave.TLabel").pack(side="left", padx=5)
        ttk.Label(pie, text="Pulsa un día para ver su semana", style="Suave.TLabel").pack(side="right")

        self.rejilla = ttk.Frame(self)
        self.rejilla.pack(fill="both", expand=True)
        for columna, dia in enumerate(DIAS_SEMANA):
            # uniform: las siete columnas miden siempre lo mismo
            self.rejilla.columnconfigure(columna, weight=1, uniform="dias")
            ttk.Label(self.rejilla, text=dia, style="Subtitulo.TLabel").grid(row=0, column=columna, pady=(0, 4))
        self.casillas = []
        self.recargar()

    def _mover(self, meses):
        # Se cuentan los meses seguidos desde el año 0: así diciembre + 1 pasa a enero
        total = self.anio * 12 + (self.mes - 1) + meses
        self.anio, self.mes = total // 12, total % 12 + 1
        self.recargar()

    def _ir_a_hoy(self):
        self.anio, self.mes = date.today().year, date.today().month
        self.recargar()

    def _sesiones_por_dia(self, desde, hasta):
        """{'2026-12-10': 3}. Las canceladas no cuentan: ese día está libre."""
        cuenta = {}
        for s in self.datos.sesiones.listar():
            if desde <= s["fecha_sesion"] <= hasta and s["estado"] != "cancelada":
                cuenta[s["fecha_sesion"]] = cuenta.get(s["fecha_sesion"], 0) + 1
        return cuenta

    def recargar(self):
        self.etiqueta.config(text=f"{MESES[self.mes - 1]} {self.anio}")
        for casilla in self.casillas:
            casilla.destroy()
        self.casillas = []

        # monthdatescalendar da las semanas completas, de lunes a domingo
        semanas = calendar.Calendar().monthdatescalendar(self.anio, self.mes)
        cuenta = self._sesiones_por_dia(semanas[0][0].isoformat(), semanas[-1][-1].isoformat())
        for fila in range(1, 7):     # un mes ocupa como mucho 6 semanas
            hay_semana = fila <= len(semanas)
            self.rejilla.rowconfigure(fila, weight=1 if hay_semana else 0,
                                      uniform="semanas" if hay_semana else "")
        for fila, semana in enumerate(semanas, start=1):
            for columna, dia in enumerate(semana):
                self._crear_casilla(fila, columna, dia, cuenta.get(dia.isoformat(), 0))

    def _crear_casilla(self, fila, columna, dia, sesiones):
        del_mes = dia.month == self.mes
        fondo = COLORES["verde"] if sesiones else ("white" if del_mes else FONDO_OTRO_MES)
        texto = str(dia.day)
        if sesiones:
            texto += "\n1 sesión" if sesiones == 1 else f"\n{sesiones} sesiones"
        hoy = dia == date.today()
        casilla = tk.Label(self.rejilla, text=texto, bg=fondo, fg="#1a1f2b" if del_mes else "#8a8a8a",
                           anchor="nw", justify="left", padx=8, pady=5, cursor="hand2",
                           highlightthickness=2 if hoy else 1,
                           highlightbackground=BORDE_HOY if hoy else BORDE)
        casilla.grid(row=fila, column=columna, sticky="nsew", padx=1, pady=1)
        # "d=dia" guarda el día de esta vuelta (ver tabla_filtrable.py)
        casilla.bind("<Button-1>", lambda evento, d=dia: self.al_elegir_dia(d.isoformat()))
        self.casillas.append(casilla)
