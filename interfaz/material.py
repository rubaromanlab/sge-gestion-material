"""
material.py
-----------
Pestaña "Material": el inventario del CES, con crear, editar y borrar.
En amarillo, lo que tiene unidades en reparación. En gris, los consumibles.
"""

import sqlite3
import tkinter as tk
from tkinter import messagebox, ttk

from interfaz.dialogo import Formulario
from interfaz.tabla_filtrable import TablaFiltrable
from interfaz.utilidades import COLORES, comprobar_texto, explicar_error_bd


class VistaMaterial(ttk.Frame):

    def __init__(self, padre, datos, al_cambiar):
        super().__init__(padre, padding=12)
        self.datos = datos
        self.al_cambiar = al_cambiar

        cabecera = ttk.Frame(self)
        cabecera.pack(fill="x", pady=(0, 10))
        ttk.Label(cabecera, text="Material del CES", style="Titulo.TLabel").pack(side="left")
        ttk.Button(cabecera, text="+  Nuevo material", style="Principal.TButton",
                   command=lambda: self._abrir(None)).pack(side="right")

        pie = ttk.Frame(self)
        pie.pack(side="bottom", fill="x", pady=(8, 0))
        for color, texto in (("ambar", "Tiene unidades en reparación"),
                             ("cancelada", "Consumible (no se controla el stock)")):
            tk.Label(pie, text="  ", bg=COLORES[color], relief="solid", borderwidth=1).pack(side="left")
            ttk.Label(pie, text=texto, style="Suave.TLabel").pack(side="left", padx=(5, 15))
        ttk.Button(pie, text="Borrar", command=self.borrar).pack(side="right")
        ttk.Button(pie, text="Editar", command=self.editar).pack(side="right", padx=6)

        self.tabla = TablaFiltrable(
            self,
            columnas=[("id_material", "Nº", 50), ("nombre_material", "Material", 300),
                      ("nombre_categoria", "Categoría", 130), ("stock", "Stock", 80),
                      ("reparacion", "En reparación", 110), ("disponible", "Disponible", 90)],
            filtros=[("nombre_categoria", "Categoría")],
            casilla=("Solo con unidades en reparación", lambda fila: fila["en_reparacion"] > 0),
            al_doble_click=self._abrir)
        self.tabla.configurar_color("ambar", COLORES["ambar"])
        self.tabla.configurar_color("cancelada", COLORES["cancelada"])
        self.tabla.pack(fill="both", expand=True)
        self.recargar()

    def recargar(self):
        filas = self.datos.materiales.listar(orden="nombre_material")
        for m in filas:
            if m["es_consumible"]:
                m["stock"] = m["reparacion"] = m["disponible"] = "—"
                m["tag"] = "cancelada"
            else:
                m["stock"], m["reparacion"] = m["stock_total"], m["en_reparacion"]
                m["disponible"] = m["disponibles"]
                m["tag"] = "ambar" if m["en_reparacion"] else ""
        self.tabla.cargar(filas)

    def _seleccionado(self):
        fila = self.tabla.fila_seleccionada()
        if fila is None:
            messagebox.showinfo("Material", "Selecciona primero un material.", parent=self)
        return fila

    def _abrir(self, material):
        FormMaterial(self, self.datos, self.al_cambiar, material)

    def editar(self):
        fila = self._seleccionado()
        if fila:
            self._abrir(fila)

    def borrar(self):
        fila = self._seleccionado()
        if not fila or not messagebox.askyesno("Borrar material", f"¿Borrar «{fila['nombre_material']}»?",
                                               default="no", parent=self):
            return
        try:
            self.datos.materiales.borrar(fila["id_material"])
        except sqlite3.IntegrityError:
            messagebox.showerror("No se puede borrar",
                                 "Este material se está usando en alguna plantilla o sesión.", parent=self)
            return
        self.al_cambiar("borrar el material " + fila["nombre_material"])


class FormMaterial(Formulario):

    def __init__(self, padre, datos, al_guardar, material=None):
        super().__init__(padre, "Nuevo material" if material is None else "Editar material")
        self.datos = datos
        self.al_guardar = al_guardar
        self.id_material = material["id_material"] if material else None
        self.categorias = {c["nombre_categoria"]: c["id_categoria"]
                           for c in datos.categorias.listar(orden="nombre_categoria")}

        self.var_nombre = tk.StringVar(value=material["nombre_material"] if material else "")
        self.var_categoria = tk.StringVar(value=material["nombre_categoria"] if material else "")
        self.var_stock = tk.StringVar(value=material["stock_total"] if material else "1")
        self.var_reparacion = tk.StringVar(value=material["en_reparacion"] if material else "0")
        self.var_consumible = tk.BooleanVar(value=bool(material and material["es_consumible"]))

        marco = ttk.Frame(self.cuerpo)
        marco.pack(fill="x")
        ttk.Label(marco, text="Nombre").grid(row=0, column=0, sticky="w", pady=4, padx=(0, 8))
        ttk.Entry(marco, textvariable=self.var_nombre, width=42).grid(row=0, column=1, columnspan=3, sticky="w")
        ttk.Label(marco, text="Categoría").grid(row=1, column=0, sticky="w", pady=4)
        ttk.Combobox(marco, textvariable=self.var_categoria, values=list(self.categorias),
                     state="readonly", width=20).grid(row=1, column=1, columnspan=3, sticky="w")
        ttk.Label(marco, text="Stock total").grid(row=2, column=0, sticky="w", pady=4)
        ttk.Spinbox(marco, from_=0, to=999, textvariable=self.var_stock, width=6).grid(row=2, column=1, sticky="w")
        ttk.Label(marco, text="En reparación").grid(row=2, column=2, sticky="w", padx=8)
        ttk.Spinbox(marco, from_=0, to=999, textvariable=self.var_reparacion, width=6).grid(row=2, column=3, sticky="w")
        ttk.Checkbutton(self.cuerpo, text="Es consumible (no controlar stock)",
                        variable=self.var_consumible).pack(anchor="w", pady=8)
        self.aviso = tk.Label(self.cuerpo, bg="#e3ecfa", anchor="w", padx=8, pady=6)
        self.aviso.pack(fill="x")
        self.botones_guardar()

        for variable in (self.var_stock, self.var_reparacion, self.var_consumible):
            variable.trace_add("write", self._calcular)
        self._calcular()
        self.seguir_cambios({"nombre": self.var_nombre, "categoria": self.var_categoria, "stock": self.var_stock,
                             "reparacion": self.var_reparacion, "consumible": self.var_consumible})
        self.mostrar()

    def _numeros(self):
        """(stock, en reparación) o None si no son números o no cuadran."""
        stock, reparacion = self.var_stock.get().strip(), self.var_reparacion.get().strip()
        if not (stock.isdecimal() and reparacion.isdecimal()) or int(reparacion) > int(stock):
            return None
        return int(stock), int(reparacion)

    def _calcular(self, *args):
        numeros = self._numeros()
        if self.var_consumible.get():
            texto = "No se comprobará si hay unidades suficientes."
        elif numeros is None:
            texto = "En reparación no puede haber más unidades que en el stock."
        else:
            texto = f"Disponible = {numeros[0]} − {numeros[1]} = {numeros[0] - numeros[1]} unidades"
        self.aviso.config(text=texto)

    def guardar(self):
        nombre = self.var_nombre.get().strip()
        errores = []
        comprobar_texto(nombre, "Nombre", 45, errores)
        if not self.var_categoria.get():
            errores.append("Elige una categoría.")
        if self._numeros() is None:
            errores.append("El stock y las unidades en reparación tienen que ser números enteros, "
                           "y no puede haber más en reparación que en el stock.")
        if errores:
            messagebox.showwarning("Revisa los datos", "\n".join(errores), parent=self)
            return
        stock, reparacion = self._numeros()
        material = {"nombre_material": nombre, "id_categoria": self.categorias[self.var_categoria.get()],
                    "stock_total": stock, "en_reparacion": reparacion,
                    "es_consumible": int(self.var_consumible.get())}
        try:
            if self.id_material is None:
                self.datos.materiales.crear(material)
            else:
                self.datos.materiales.actualizar(self.id_material, material)
        except sqlite3.IntegrityError as error:
            messagebox.showerror("No se ha guardado", explicar_error_bd(error), parent=self)
            return
        self.destroy()
        self.al_guardar("guardar el material " + nombre)
