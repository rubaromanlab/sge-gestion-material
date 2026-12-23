"""
catalogo.py
-----------
Ventanas del menú "Datos": espacios, grupos, titulaciones, módulos y categorías.

Las cinco hacen lo mismo (listar, crear, editar y borrar), así que hay UNA sola
ventana y UN solo formulario. Lo que cambia de una tabla a otra está en CATALOGOS.
"""

import sqlite3
import tkinter as tk
from tkinter import messagebox, ttk

from bd.repositorios import TURNOS
from interfaz.dialogo import Dialogo, Formulario
from interfaz.tabla_filtrable import TablaFiltrable
from interfaz.utilidades import comprobar_texto, explicar_error_bd

# Cada campo del formulario es (columna, etiqueta, tipo, extra):
#   "texto"       extra = largo máximo
#   "opcional"    texto que se puede dejar vacío; extra = largo máximo
#   "lista"       extra = valores posibles
#   "titulacion"  desplegable con las titulaciones; se guarda su id
#   "casilla"     sí o no; se guarda 1 o 0
CATALOGOS = {
    "espacios": {
        "titulo": "Espacios", "clave": "id_espacio",
        "columnas": [("nombre_espacio", "Espacio", 160), ("equipamiento_fijo", "Equipamiento fijo", 330),
                     ("comprueba_solape_texto", "Avisa si se solapa", 130)],
        "campos": [("nombre_espacio", "Nombre", "texto", 45),
                   ("equipamiento_fijo", "Equipamiento fijo", "opcional", 200),
                   ("comprueba_solape", "Avisar si dos sesiones coinciden aquí", "casilla", None)],
    },
    "grupos": {
        "titulo": "Grupos", "clave": "id_grupo",
        "columnas": [("codigo_grupo", "Grupo", 90), ("curso", "Curso", 90), ("turno", "Turno", 90),
                     ("nombre_titulacion", "Titulación", 420)],
        "campos": [("codigo_grupo", "Código", "texto", 20), ("curso", "Curso", "texto", 20),
                   ("turno", "Turno", "lista", TURNOS), ("id_titulacion", "Titulación", "titulacion", None)],
    },
    "titulaciones": {
        "titulo": "Titulaciones", "clave": "id_titulacion",
        "columnas": [("nombre_titulacion", "Titulación", 520)],
        "campos": [("nombre_titulacion", "Nombre", "texto", 100)],
    },
    "modulos": {
        "titulo": "Módulos", "clave": "id_modulo",
        "columnas": [("nombre_modulo", "Módulo", 240), ("nombre_titulacion", "Titulación", 420)],
        "campos": [("nombre_modulo", "Nombre", "texto", 100), ("id_titulacion", "Titulación", "titulacion", None)],
    },
    "categorias": {
        "titulo": "Categorías de material", "clave": "id_categoria",
        "columnas": [("nombre_categoria", "Categoría", 420)],
        "campos": [("nombre_categoria", "Nombre", "texto", 45)],
    },
}


class VentanaCatalogo(Dialogo):

    def __init__(self, padre, datos, nombre, al_cambiar):
        """nombre: una clave de CATALOGOS, que también es el atributo de Datos ('espacios')."""
        self.config_tabla = CATALOGOS[nombre]
        super().__init__(padre, self.config_tabla["titulo"], redimensionable=True)
        self.datos = datos
        self.repo = getattr(datos, nombre)     # datos.espacios, datos.grupos...
        self.al_cambiar = al_cambiar

        botones = ttk.Frame(self.cuerpo)
        botones.pack(side="bottom", fill="x", pady=(10, 0))
        ttk.Button(botones, text="+  Añadir", style="Principal.TButton",
                   command=lambda: self._abrir(None)).pack(side="left")
        ttk.Button(botones, text="Cerrar", command=self.destroy).pack(side="right")
        ttk.Button(botones, text="Borrar", command=self.borrar).pack(side="right", padx=6)
        ttk.Button(botones, text="Editar", command=self.editar).pack(side="right")

        self.tabla = TablaFiltrable(self.cuerpo, self.config_tabla["columnas"], al_doble_click=self._abrir)
        self.tabla.pack(fill="both", expand=True)
        self.recargar()
        self.mostrar()

    def recargar(self):
        filas = self.repo.listar(orden=self.config_tabla["campos"][0][0])
        for fila in filas:
            if "comprueba_solape" in fila:
                fila["comprueba_solape_texto"] = "Sí" if fila["comprueba_solape"] else "No"
        self.tabla.cargar(filas)

    def al_deshacer(self):
        self.recargar()

    def _guardado(self):
        self.recargar()
        self.al_cambiar("cambiar " + self.config_tabla["titulo"].lower())

    def _abrir(self, fila):
        FormCatalogo(self, self.datos, self.repo, self.config_tabla, self._guardado, fila)

    def _seleccionada(self):
        fila = self.tabla.fila_seleccionada()
        if fila is None:
            messagebox.showinfo(self.config_tabla["titulo"], "Selecciona primero una fila.", parent=self)
        return fila

    def editar(self):
        fila = self._seleccionada()
        if fila:
            self._abrir(fila)

    def borrar(self):
        fila = self._seleccionada()
        if not fila or not messagebox.askyesno(
                "Borrar", f"¿Borrar «{fila[self.config_tabla['campos'][0][0]]}»?", default="no", parent=self):
            return
        try:
            self.repo.borrar(fila[self.config_tabla["clave"]])
        except sqlite3.IntegrityError as error:
            messagebox.showerror("No se puede borrar", explicar_error_bd(error), parent=self)
            return
        self._guardado()


class FormCatalogo(Formulario):

    def __init__(self, padre, datos, repo, config_tabla, al_guardar, fila=None):
        super().__init__(padre, "Añadir" if fila is None else "Editar")
        self.ventana_padre = padre
        self.repo = repo
        self.campos = config_tabla["campos"]
        self.al_guardar = al_guardar
        self.id_fila = fila[config_tabla["clave"]] if fila else None
        self.titulaciones = {t["nombre_titulacion"]: t["id_titulacion"]
                             for t in datos.titulaciones.listar(orden="nombre_titulacion")}
        variables = {}    # {columna: variable de Tkinter}

        marco = ttk.Frame(self.cuerpo)
        marco.pack(fill="x")
        for i, (columna, etiqueta, tipo, extra) in enumerate(self.campos):
            valor = fila[columna] if fila else None
            if tipo == "casilla":
                variable = tk.BooleanVar(value=True if valor is None else bool(valor))
                widget = ttk.Checkbutton(marco, text=etiqueta, variable=variable)
            else:
                ttk.Label(marco, text=etiqueta).grid(row=i, column=0, sticky="w", pady=4, padx=(0, 8))
                if tipo == "titulacion":
                    variable = tk.StringVar(value=fila["nombre_titulacion"] if fila else "")
                    widget = ttk.Combobox(marco, textvariable=variable, values=list(self.titulaciones),
                                          state="readonly", width=66)
                elif tipo == "lista":
                    variable = tk.StringVar(value=valor or extra[0])
                    widget = ttk.Combobox(marco, textvariable=variable, values=extra, state="readonly", width=15)
                else:
                    variable = tk.StringVar(value=valor or "")
                    widget = ttk.Entry(marco, textvariable=variable, width=50)
            widget.grid(row=i, column=1, sticky="w", pady=4)
            variables[columna] = variable
        self.botones_guardar()
        self.seguir_cambios(variables)
        self.mostrar()

    def destroy(self):
        """Al cerrar, la ventana de la lista vuelve a ser la activa."""
        super().destroy()
        if self.ventana_padre.winfo_exists():
            self.ventana_padre.grab_set()

    def guardar(self):
        registro, errores = {}, []
        for columna, etiqueta, tipo, extra in self.campos:
            valor = self.variables[columna].get()
            if tipo == "casilla":
                registro[columna] = int(valor)
            elif tipo == "titulacion":
                registro[columna] = self.titulaciones.get(valor)
                if not valor:
                    errores.append("Elige una titulación.")
            elif tipo == "lista":
                registro[columna] = valor
            else:
                valor = valor.strip()
                comprobar_texto(valor, etiqueta, extra, errores, obligatorio=(tipo == "texto"))
                registro[columna] = valor or None
        if errores:
            messagebox.showwarning("Revisa los datos", "\n".join(errores), parent=self)
            return
        try:
            if self.id_fila is None:
                self.repo.crear(registro)
            else:
                self.repo.actualizar(self.id_fila, registro)
        except sqlite3.IntegrityError as error:
            messagebox.showerror("No se ha guardado", explicar_error_bd(error), parent=self)
            return
        self.destroy()
        self.al_guardar()
