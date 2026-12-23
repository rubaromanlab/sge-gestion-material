"""
plantillas.py
-------------
Pestaña "Plantillas": las hojas de práctica que se repiten cada año, con el material
que pide cada una. Al seleccionar una plantilla se ve su material debajo.
"""

import sqlite3
import tkinter as tk
from tkinter import messagebox, ttk

from bd.repositorios import TIPOS_PLANTILLA
from interfaz.datos import sincronizar_material
from interfaz.dialogo import Formulario
from interfaz.editor_material import EditorMaterial
from interfaz.practicas import es_automatica, nombre_plantilla
from interfaz.tabla_filtrable import TablaFiltrable
from interfaz.utilidades import comprobar_texto, explicar_error_bd

SIN_MODULO = "Sin módulo"


class VistaPlantillas(ttk.Frame):

    def __init__(self, padre, datos, al_cambiar):
        """al_cambiar: función que se llama al guardar o borrar, con un texto que dice qué."""
        super().__init__(padre, padding=12)
        self.datos = datos
        self.al_cambiar = al_cambiar

        cabecera = ttk.Frame(self)
        cabecera.pack(fill="x", pady=(0, 10))
        ttk.Label(cabecera, text="Plantillas de práctica", style="Titulo.TLabel").pack(side="left")
        ttk.Button(cabecera, text="+  Nueva plantilla", style="Principal.TButton",
                   command=lambda: self._abrir(None)).pack(side="right")

        # Se crea primero la tabla de material porque la de plantillas la usa al cargar
        self.titulo_material = ttk.Label(self, style="Subtitulo.TLabel")
        self.tabla_material = TablaFiltrable(
            self, buscador=False, altura=8,
            columnas=[("nombre_material", "Material", 260), ("nombre_categoria", "Categoría", 120),
                      ("cantidad", "Cantidad", 80), ("nota", "Nota (alternativas)", 320)])
        self.tabla = TablaFiltrable(
            self, altura=8,
            columnas=[("codigo_plantilla_P", "Código", 90), ("nombre_plantilla_P", "Nombre", 220),
                      ("tipo", "Tipo", 80), ("nombre_modulo", "Módulo", 200),
                      ("nombre_titulacion", "Titulación", 300), ("num_material", "Nº material", 90)],
            filtros=[("nombre_titulacion", "Titulación"), ("nombre_modulo", "Módulo"), ("tipo", "Tipo")],
            al_doble_click=self._abrir, al_seleccionar=self._mostrar_material)
        self.tabla.pack(fill="both", expand=True)

        botones = ttk.Frame(self)
        botones.pack(fill="x", pady=8)
        ttk.Button(botones, text="Borrar", command=self.borrar).pack(side="right")
        ttk.Button(botones, text="Editar", command=self.editar).pack(side="right", padx=6)

        self.titulo_material.pack(anchor="w", pady=(0, 4))
        self.tabla_material.pack(fill="both", expand=True)
        self.recargar()

    def recargar(self):
        # Las automáticas son de una sola sesión: aquí solo estorbarían
        filas = [p for p in self.datos.plantillas.listar(orden="codigo_plantilla_P") if not es_automatica(p)]
        for p in filas:
            p["nombre_modulo"] = p["nombre_modulo"] or SIN_MODULO
            p["num_material"] = len(self.datos.plantillas.material(p["id_plantilla_P"]))
        self.tabla.cargar(filas)

    def _mostrar_material(self, plantilla):
        if plantilla is None:
            self.titulo_material.config(text="Selecciona una plantilla para ver su material")
            self.tabla_material.cargar([])
        else:
            self.titulo_material.config(text=f"Material de «{nombre_plantilla(plantilla)}»")
            self.tabla_material.cargar(self.datos.plantillas.material(plantilla["id_plantilla_P"]))

    def _seleccionada(self):
        fila = self.tabla.fila_seleccionada()
        if fila is None:
            messagebox.showinfo("Plantillas", "Selecciona primero una plantilla.", parent=self)
        return fila

    def _abrir(self, plantilla):
        FormPlantilla(self, self.datos, self.al_cambiar, plantilla)

    def editar(self):
        fila = self._seleccionada()
        if fila:
            self._abrir(fila)

    def borrar(self):
        fila = self._seleccionada()
        if not fila or not messagebox.askyesno(
                "Borrar plantilla", f"¿Borrar la plantilla «{nombre_plantilla(fila)}» y su lista de material?",
                default="no", parent=self):
            return
        try:
            self.datos.plantillas.borrar(fila["id_plantilla_P"])
        except sqlite3.IntegrityError:
            messagebox.showerror("No se puede borrar", "Hay sesiones que usan esta plantilla.", parent=self)
            return
        self.al_cambiar("borrar la plantilla " + nombre_plantilla(fila))


class FormPlantilla(Formulario):

    def __init__(self, padre, datos, al_guardar, plantilla=None):
        super().__init__(padre, "Nueva plantilla" if plantilla is None else "Editar plantilla")
        self.datos = datos
        self.al_guardar = al_guardar
        self.id_plantilla = plantilla["id_plantilla_P"] if plantilla else None
        self.modulos = {SIN_MODULO: None}
        for m in datos.modulos.listar(orden="nombre_modulo"):
            self.modulos[f"{m['nombre_modulo']} ({m['nombre_titulacion']})"] = m["id_modulo"]

        self.var_codigo = tk.StringVar()
        self.var_nombre = tk.StringVar()
        self.var_tipo = tk.StringVar(value=TIPOS_PLANTILLA[0])
        self.var_modulo = tk.StringVar(value=SIN_MODULO)
        self._crear_campos()
        self.botones_guardar()
        ttk.Label(self.cuerpo, text="Los cambios no afectan a las sesiones que ya están creadas.",
                  style="Suave.TLabel").pack(side="bottom", anchor="w", pady=(8, 0))
        ttk.Label(self.cuerpo, text="Material que pide",
                  style="Subtitulo.TLabel").pack(anchor="w", pady=(12, 4))
        self.editor = EditorMaterial(self.cuerpo, datos, con_nota=True, al_cambiar=self.anotar)
        self.editor.pack(fill="both", expand=True)

        if plantilla:
            self.var_codigo.set(plantilla["codigo_plantilla_P"])
            self.var_nombre.set(plantilla["nombre_plantilla_P"] or "")
            self.var_tipo.set(plantilla["tipo"])
            for texto, id_modulo in self.modulos.items():
                if id_modulo == plantilla["id_modulo"]:
                    self.var_modulo.set(texto)
            self.editor.cargar(datos.plantillas.material(self.id_plantilla))
        self.seguir_cambios({"codigo": self.var_codigo, "nombre": self.var_nombre, "tipo": self.var_tipo,
                             "modulo": self.var_modulo}, self.editor)
        self.mostrar()

    def _crear_campos(self):
        marco = ttk.Frame(self.cuerpo)
        marco.pack(fill="x")
        ttk.Label(marco, text="Código").grid(row=0, column=0, sticky="w", pady=4, padx=(0, 8))
        ttk.Entry(marco, textvariable=self.var_codigo, width=16).grid(row=0, column=1, sticky="w")
        ttk.Label(marco, text="Tipo").grid(row=0, column=2, sticky="e", padx=8)
        ttk.Combobox(marco, textvariable=self.var_tipo, values=TIPOS_PLANTILLA, state="readonly",
                     width=12).grid(row=0, column=3, sticky="w")
        ttk.Label(marco, text="Nombre").grid(row=1, column=0, sticky="w", pady=4)
        ttk.Entry(marco, textvariable=self.var_nombre, width=60).grid(row=1, column=1, columnspan=3, sticky="w")
        ttk.Label(marco, text="Módulo").grid(row=2, column=0, sticky="w", pady=4)
        ttk.Combobox(marco, textvariable=self.var_modulo, values=list(self.modulos), state="readonly",
                     width=70).grid(row=2, column=1, columnspan=3, sticky="w")

    def guardar(self):
        codigo, nombre = self.var_codigo.get().strip(), self.var_nombre.get().strip()
        errores = []
        comprobar_texto(codigo, "Código", 20, errores)
        comprobar_texto(nombre, "Nombre", 45, errores, obligatorio=False)
        self.editor.terminar()
        if not self.editor.lista:
            errores.append("Añade al menos un material.")
        if errores:
            messagebox.showwarning("Revisa los datos", "\n".join(errores), parent=self)
            return
        plantilla = {"codigo_plantilla_P": codigo, "nombre_plantilla_P": nombre or None,
                     "tipo": self.var_tipo.get(), "id_modulo": self.modulos[self.var_modulo.get()]}
        try:
            if self.id_plantilla is None:
                self.id_plantilla = self.datos.plantillas.crear(plantilla)
            else:
                self.datos.plantillas.actualizar(self.id_plantilla, plantilla)
            sincronizar_material(self.datos.plantillas, self.id_plantilla, self.editor.lista, con_nota=True)
        except sqlite3.IntegrityError as error:
            messagebox.showerror("No se ha guardado", explicar_error_bd(error), parent=self)
            return
        self.destroy()
        self.al_guardar("guardar la plantilla " + nombre_plantilla(plantilla))
