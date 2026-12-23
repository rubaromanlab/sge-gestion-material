"""
vista_semanal.py
----------------
Pestaña "Semana": las sesiones de una semana con el semáforo.

El color lo decide Disponibilidad (bloque A). Aquí solo se pinta.
Al seleccionar una sesión, la franja de abajo explica qué le pasa.
"""

from datetime import date, timedelta
import tkinter as tk
from tkinter import messagebox, ttk

from interfaz import informes
from interfaz.franja import FranjaAviso
from interfaz.form_sesion import FormSesion
from interfaz.practicas import limpiar_automaticas, nombre_plantilla
from interfaz.tabla_filtrable import TablaFiltrable
from interfaz.utilidades import (COLORES, explicar_disponibilidad, lunes_de, nombre_dia)


class VistaSemanal(ttk.Frame):

    def __init__(self, padre, datos, al_cambiar):
        """al_cambiar(texto, fecha): función que se llama al guardar o borrar una sesión."""
        super().__init__(padre, padding=12)
        self.datos = datos
        self.al_cambiar = al_cambiar
        self.lunes = lunes_de(date.today())
        self.aviso_inicial = ""
        self._elegir_semana_inicial()

        self._crear_cabecera()
        self._crear_tabla()
        self._crear_pie()
        self.recargar()

    def _elegir_semana_inicial(self):
        """Si esta semana no hay sesiones, se empieza en la última que tenga alguna."""
        if self.datos.sesiones.semana(self.lunes):
            return
        ultimas = self.datos.sesiones.listar(orden="fecha_sesion", descendente=True)
        if ultimas:
            self.lunes = lunes_de(date.fromisoformat(ultimas[0]["fecha_sesion"]))
            self.aviso_inicial = "Esta semana no hay sesiones: se muestra la última semana que tiene. "

    # ---------------- Widgets ----------------
    def _crear_cabecera(self):
        barra = ttk.Frame(self)
        barra.pack(fill="x", pady=(0, 10))
        ttk.Button(barra, text="◀", width=4, command=lambda: self._mover(-7)).pack(side="left")
        self.etiqueta_semana = ttk.Label(barra, style="Titulo.TLabel", width=34, anchor="center")
        self.etiqueta_semana.pack(side="left", padx=6)
        ttk.Button(barra, text="▶", width=4, command=lambda: self._mover(7)).pack(side="left")
        ttk.Button(barra, text="Hoy", width=6, command=self._ir_a_hoy).pack(side="left", padx=10)
        ttk.Button(barra, text="+  Nueva sesión", style="Principal.TButton",
                   command=self.nueva_sesion).pack(side="right")

    def _crear_tabla(self):
        self.tabla = TablaFiltrable(
            self,
            columnas=[("dia", "Día", 110), ("horario", "Horario", 95), ("practica", "Práctica", 230),
                      ("nombre_espacio", "Espacio", 95), ("codigo_grupo", "Grupo", 80),
                      ("profesor", "Profesor", 200), ("estado", "Estado", 90)],
            filtros=[("nombre_espacio", "Espacio"), ("nombre_titulacion", "Titulación"),
                     ("categorias", "Usa material de")],
            casilla=("Solo con problemas", lambda fila: fila["tag"] in ("rojo", "ambar")),
            al_doble_click=lambda fila: self.editar_sesion(fila["id_sesion"]),
            al_seleccionar=self._explicar,
        )
        for color, fondo in COLORES.items():
            self.tabla.configurar_color(color, fondo)

    def _crear_pie(self):
        # Lo de abajo se coloca antes que la tabla: así, si la ventana es pequeña,
        # encoge la tabla y no desaparecen los botones.
        leyenda = ttk.Frame(self)
        leyenda.pack(side="bottom", fill="x", pady=(8, 0))
        for color, texto in (("verde", "Todo cabe"), ("ambar", "Va justo"),
                             ("rojo", "Falta material o espacio"), ("cancelada", "Cancelada")):
            tk.Label(leyenda, text="  ", bg=COLORES[color], relief="solid", borderwidth=1).pack(side="left")
            ttk.Label(leyenda, text=texto, style="Suave.TLabel").pack(side="left", padx=(5, 15))
        ttk.Button(leyenda, text="Borrar", command=self.borrar_sesion).pack(side="right")
        ttk.Button(leyenda, text="Editar", command=self._editar_seleccionada).pack(side="right", padx=6)
        ttk.Button(leyenda, text="Ficha PDF", command=self.ficha_pdf).pack(side="right")

        self.franja = FranjaAviso(self)
        self.franja.pack(side="bottom", fill="x", pady=(8, 0))
        self.tabla.pack(fill="both", expand=True)

    # ---------------- Semana ----------------
    def _mover(self, dias):
        self.lunes += timedelta(days=dias)
        self.aviso_inicial = ""
        self.recargar()

    def _ir_a_hoy(self):
        self.ir_a(date.today().isoformat())

    def ir_a(self, fecha_iso):
        """Muestra la semana de esa fecha (también se usa desde el calendario)."""
        self.lunes = lunes_de(date.fromisoformat(fecha_iso))
        self.aviso_inicial = ""
        self.recargar()

    def recargar(self):
        domingo = self.lunes + timedelta(days=6)
        self.etiqueta_semana.config(text=f"Semana del {self.lunes:%d/%m/%Y} al {domingo:%d/%m/%Y}")
        filas = []
        for s in self.datos.sesiones.semana(self.lunes):
            fila = dict(s)
            fila["resultado"] = self.datos.disponibilidad.comprobar_sesion(s["id_sesion"])
            fila["tag"] = fila["resultado"]["semaforo"]
            fila["dia"] = f"{nombre_dia(s['fecha_sesion'])} {s['fecha_sesion'][8:]}"
            fila["dia_orden"] = s["fecha_sesion"] + s["hora_inicio_sesion"]
            fila["horario"] = f"{s['hora_inicio_sesion']}–{s['hora_fin_sesion']}"
            fila["practica"] = nombre_plantilla(s)
            fila["categorias"] = sorted({m["nombre_categoria"] for m in s["material"]})
            filas.append(fila)
        self.tabla.cargar(filas)

    def _explicar(self, fila):
        """Escribe en la franja qué le pasa a la sesión seleccionada."""
        if fila is not None:
            self.franja.poner(explicar_disponibilidad(self.datos, fila["resultado"]), COLORES[fila["tag"]])
        elif self.tabla.todas_las_filas:
            self.franja.poner([self.aviso_inicial + "Selecciona una sesión para ver si tiene problemas."])
        else:
            self.franja.poner(["No hay sesiones esta semana."])

    # ---------------- Botones ----------------
    def _seleccionada(self):
        fila = self.tabla.fila_seleccionada()
        if fila is None:
            messagebox.showinfo("Semana", "Selecciona primero una sesión de la tabla.", parent=self)
        return fila

    def nueva_sesion(self):
        FormSesion(self, self.datos, al_guardar=self.al_cambiar, fecha=self.lunes.isoformat())

    def editar_sesion(self, id_sesion):
        FormSesion(self, self.datos, al_guardar=self.al_cambiar, id_sesion=id_sesion)

    def _editar_seleccionada(self):
        fila = self._seleccionada()
        if fila:
            self.editar_sesion(fila["id_sesion"])

    def borrar_sesion(self):
        fila = self._seleccionada()
        if fila and messagebox.askyesno(
                "Borrar sesión",
                f"¿Borrar {fila['practica']} del {fila['dia'].lower()} ({fila['horario']})?\n\n"
                "Si solo se ha suspendido, es mejor cambiar su estado a «cancelada».",
                default="no", parent=self):
            self.datos.sesiones.borrar(fila["id_sesion"])
            limpiar_automaticas(self.datos)
            self.al_cambiar("borrar la sesión " + fila["practica"], fila["fecha_sesion"])

    def ficha_pdf(self):
        fila = self._seleccionada()
        if fila:
            informes.guardar_ficha(self, self.datos, fila)
