"""
cierre.py
---------
Ventana "Cierre de curso": usa la clase CierreCurso de Johan.

Cerrar un curso crea la tabla historico_AAAA_AA, copia ahí las sesiones y vacía la
tabla de sesiones. Es un cambio muy grande, así que siempre se pregunta antes. Solo se
puede deshacer con la flecha mientras el programa siga abierto.
"""

import sqlite3
import tkinter as tk
from tkinter import messagebox, ttk

from interfaz.dialogo import Dialogo
from interfaz.practicas import limpiar_automaticas
from salidas.cierre_curso import CierreCurso


class VentanaCierre(Dialogo):

    def __init__(self, padre, datos, al_cambiar):
        super().__init__(padre, "Cierre de curso")
        self.datos = datos
        self.al_cambiar = al_cambiar
        self.cierre = CierreCurso(datos.conexion.con)
        self.var_curso = tk.StringVar(value=self.cierre.curso_actual())

        ttk.Label(self.cuerpo, text="Cerrar un curso", style="Subtitulo.TLabel").pack(anchor="w")
        ttk.Label(self.cuerpo, wraplength=430, justify="left",
                  text="Guarda todas las sesiones en un histórico y deja la agenda vacía para "
                       "empezar el curso siguiente. El material y las plantillas no se tocan."
                  ).pack(anchor="w", pady=4)
        fila = ttk.Frame(self.cuerpo)
        fila.pack(fill="x", pady=(4, 16))
        ttk.Label(fila, text="Curso").pack(side="left")
        ttk.Entry(fila, textvariable=self.var_curso, width=10).pack(side="left", padx=6)
        ttk.Button(fila, text="Cerrar curso…", command=self.cerrar_curso).pack(side="left")

        ttk.Label(self.cuerpo, text="Cursos guardados", style="Subtitulo.TLabel").pack(anchor="w")
        self.lista = tk.Listbox(self.cuerpo, height=5)
        self.lista.pack(fill="x", pady=4)
        ttk.Button(self.cuerpo, text="Borrar histórico…", command=self.borrar).pack(side="left", pady=(8, 0))
        ttk.Button(self.cuerpo, text="Salir", command=self.destroy).pack(side="right", pady=(8, 0))
        self._recargar()
        self.mostrar()

    def _recargar(self):
        self.lista.delete(0, "end")
        self.lista.insert("end", *self.cierre.listar_historicos())

    def al_deshacer(self):
        self._recargar()

    def cerrar_curso(self):
        curso = self.var_curso.get().strip()
        total = len(self.datos.sesiones.listar())
        if not messagebox.askyesno(
                "Cerrar curso", f"Se archivarán {total} sesiones en el histórico {curso} y la agenda "
                "quedará vacía.\n\nCuando cierres el programa ya no se podrá deshacer. ¿Seguir?",
                icon="warning", default="no", parent=self):
            return
        try:
            hecho = self.cierre.cerrar(curso)
        except (ValueError, RuntimeError, sqlite3.Error) as error:
            messagebox.showerror("No se ha cerrado el curso", str(error), parent=self)
            return
        messagebox.showinfo("Curso cerrado", f"Sesiones archivadas: {hecho['sesiones']}", parent=self)
        limpiar_automaticas(self.datos)
        self._recargar()
        self.al_cambiar("cerrar el curso " + curso)

    def borrar(self):
        seleccion = self.lista.curselection()
        if not seleccion:
            messagebox.showinfo("Borrar histórico", "Selecciona primero un curso de la lista.", parent=self)
            return
        curso = self.lista.get(seleccion[0])
        if not messagebox.askyesno("Borrar histórico", f"¿Borrar el histórico {curso}?",
                                   icon="warning", default="no", parent=self):
            return
        try:
            self.cierre.borrar_historico(curso)
        except (ValueError, RuntimeError, sqlite3.Error) as error:
            messagebox.showerror("No se ha borrado", str(error), parent=self)
            return
        self._recargar()
        self.al_cambiar("borrar el histórico " + curso)
