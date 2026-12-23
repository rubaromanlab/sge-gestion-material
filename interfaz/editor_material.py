"""
editor_material.py
------------------
Para elegir material: arriba un buscador para añadir y debajo la lista de lo elegido.
La usan el formulario de sesión y el de plantilla, que solo cambian en la última
columna (unidades libres en la sesión, nota en la plantilla).
"""

import tkinter as tk
from tkinter import messagebox, ttk

from interfaz.buscador import BuscadorMaterial
from interfaz.utilidades import COLORES


class EditorMaterial(ttk.Frame):

    def __init__(self, padre, datos, con_nota=False, al_cambiar=None):
        """
        con_nota:    True para las plantillas: la última columna es una nota
        al_cambiar:  función que se llama cuando el usuario cambia la lista
        """
        super().__init__(padre)
        self.con_nota = con_nota
        self.al_cambiar = al_cambiar
        self.lista = []       # lo elegido: id_material, nombre_material, cantidad...
        self.ultimo = None    # el último material que se ha tocado, para los avisos
        self.libres = {}      # {id_material: unidades}: las que se ven en la última columna
        self.palabra = "libres"   # lo que son esas unidades: "libres" o "en total"
        self.campo = None     # el Entry que se pone encima de una celda para escribir en ella
        self.catalogo = datos.materiales.listar(orden="nombre_material")

        self._crear_fila_anadir()
        self._crear_tabla()
        self.pintar()

    # ---------------- Widgets ----------------
    def _crear_fila_anadir(self):
        fila = ttk.Frame(self)
        fila.pack(fill="x", pady=(0, 8))
        ttk.Label(fila, text="Buscar material").pack(side="left")
        self.var_anadir = tk.StringVar(value="1")
        self.cantidad = ttk.Spinbox(fila, from_=1, to=999, textvariable=self.var_anadir, width=5)
        self.buscador = BuscadorMaterial(fila, self.catalogo, self._texto_libres_largo,
                                         al_elegir=self._ir_a_cantidad, al_confirmar=self.anadir)
        # Se colocan de derecha a izquierda para que el buscador ocupe lo que sobre
        ttk.Button(fila, text="Añadir a la lista", command=self.anadir).pack(side="right")
        self.cantidad.pack(side="right", padx=(6, 10))
        ttk.Label(fila, text="Cantidad").pack(side="right", padx=(12, 0))
        self.buscador.pack(side="left", fill="x", expand=True, padx=(8, 0))
        self.cantidad.bind("<Return>", lambda evento: self.anadir())

    def _crear_tabla(self):
        pie = ttk.Frame(self)
        pie.pack(side="bottom", fill="x", pady=(4, 0))
        ayuda = "Doble clic en la cantidad o en la nota para escribirla" if self.con_nota else \
            "Doble clic en la cantidad para escribirla"
        ttk.Label(pie, text=ayuda, style="Suave.TLabel").pack(side="left")
        self.etiqueta_total = ttk.Label(pie, style="Suave.TLabel")
        self.etiqueta_total.pack(side="right")

        botones = ttk.Frame(self)
        botones.pack(side="right", fill="y", padx=(10, 0))
        ttk.Button(botones, text="+ 1", command=lambda: self.sumar(1)).pack(fill="x")
        ttk.Button(botones, text="− 1", command=lambda: self.sumar(-1)).pack(fill="x", pady=6)
        ttk.Button(botones, text="Quitar", command=self.quitar).pack(fill="x")

        ultima = ("nota", "Nota (alternativas)", 260) if self.con_nota else ("libres", "Libres a esa hora", 150)
        columnas = [("nombre_material", "Material", 330), ("cantidad", "Cantidad", 100), ultima]
        self.arbol = ttk.Treeview(self, columns=[c[0] for c in columnas], show="headings",
                                  height=6, selectmode="browse")
        for clave, titulo, ancho in columnas:
            self.arbol.heading(clave, text=titulo)
            self.arbol.column(clave, width=ancho, anchor="w")
        barra = ttk.Scrollbar(self, orient="vertical", command=self.arbol.yview)
        self.arbol.configure(yscrollcommand=barra.set)
        barra.pack(side="right", fill="y")
        self.arbol.pack(side="left", fill="both", expand=True)
        for color in ("rojo", "ambar"):
            self.arbol.tag_configure(color, background=COLORES[color])
        self.arbol.bind("<Double-1>", self._doble_click)

    # ---------------- Lo que usan los formularios ----------------
    def cargar(self, lista):
        self._cerrar_campo()
        self.ultimo = None
        self.lista = [dict(m) for m in lista]
        self.pintar()

    def poner_libres(self, libres, colores, con_horario=True):
        """
        libres:      {id_material: unidades}
        colores:     {id_material: 'rojo' o 'ambar'} para pintar las filas
        con_horario: False si aún no hay fecha y hora: las unidades son todas las del CES
        """
        self.libres = libres
        self.palabra = "libres" if con_horario else "en total"
        self.arbol.heading("libres", text="Libres a esa hora" if con_horario else "Hay en total")
        self.pintar(colores)

    def terminar(self):
        """Si se está escribiendo dentro de la tabla, se da por bueno lo escrito."""
        if self.campo:
            self.confirmar_campo()

    def _texto_libres(self, id_material):
        if not self.libres:
            return ""
        # Los consumibles no están en la lista de libres: no se controla su stock
        return self.libres.get(id_material, "no se controla")

    def _texto_libres_largo(self, id_material):
        """Lo que se ve en el buscador, al lado del nombre: '3 libres'."""
        libres = self._texto_libres(id_material)
        return f"{libres} {self.palabra}" if isinstance(libres, int) else libres

    def pintar(self, colores=None):
        """Vuelve a llenar la tabla, sin perder la fila seleccionada."""
        colores = colores or {}
        elegida, posicion = self.arbol.selection(), self.arbol.yview()[0]
        self.arbol.delete(*self.arbol.get_children())
        for m in self.lista:
            ultima = (m.get("nota") or "") if self.con_nota else self._texto_libres(m["id_material"])
            self.arbol.insert("", "end", iid=str(m["id_material"]), tags=(colores.get(m["id_material"], ""),),
                              values=(m["nombre_material"], m["cantidad"], ultima))
        self.arbol.yview_moveto(posicion)
        if elegida and self.arbol.exists(elegida[0]):
            self.arbol.selection_set(elegida)
            if not self.campo:       # si se está escribiendo en una celda, que no se mueva
                self.arbol.see(elegida[0])
        unidades = sum(m["cantidad"] for m in self.lista)
        self.etiqueta_total.config(text=f"Total: {unidades} unidades de {len(self.lista)} materiales")

    def _ha_cambiado(self, material):
        self.ultimo = material
        self.pintar()
        if self.al_cambiar:
            self.al_cambiar()

    # ---------------- Añadir ----------------
    def _ir_a_cantidad(self):
        self.cantidad.focus_set()
        self.cantidad.selection_range(0, "end")    # así al escribir se sustituye el 1

    def _leer_cantidad(self, texto):
        """El número escrito, o None (y avisa) si no vale."""
        texto = texto.strip()
        if not texto.isdecimal() or int(texto) == 0:
            messagebox.showwarning("Cantidad", "La cantidad tiene que ser un número mayor que 0.", parent=self)
            return None
        return int(texto)

    def anadir(self):
        """Añade el material del buscador. Si ya estaba en la lista, suma."""
        self.terminar()
        material = self.buscador.material()
        if material is None:
            messagebox.showinfo("Añadir material", "Escribe un material y elígelo de la lista que sale debajo.",
                                parent=self)
            return
        cantidad = self._leer_cantidad(self.var_anadir.get())
        if cantidad is None:
            return
        id_material = material["id_material"]
        for m in self.lista:
            if m["id_material"] == id_material:
                m["cantidad"] += cantidad
                break
        else:                         # el bucle acaba sin break: no estaba
            m = {"id_material": id_material, "nombre_material": material["nombre_material"],
                 "nombre_categoria": material["nombre_categoria"], "cantidad": cantidad}
            self.lista.append(m)
        self.buscador.vaciar()
        self.var_anadir.set("1")
        self._ha_cambiado(m)
        self.arbol.selection_set(str(id_material))
        self.arbol.see(str(id_material))
        self.buscador.focus_set()     # listo para buscar el siguiente

    # ---------------- Cambiar y quitar ----------------
    def _fila_elegida(self):
        """El material seleccionado en la tabla. Si no hay ninguno, avisa y devuelve None."""
        seleccion = self.arbol.selection()
        for m in self.lista:
            if seleccion and str(m["id_material"]) == seleccion[0]:
                return m
        messagebox.showinfo("Material", "Selecciona primero un material de la lista.", parent=self)
        return None

    def sumar(self, unidades):
        self.terminar()
        m = self._fila_elegida()
        if m and m["cantidad"] + unidades > 0:     # para dejarlo a cero está Quitar
            m["cantidad"] += unidades
            self._ha_cambiado(m)

    def quitar(self):
        self._cerrar_campo()
        m = self._fila_elegida()
        if m:
            self.lista.remove(m)
            self._ha_cambiado(m)

    # ---------------- Escribir dentro de la tabla ----------------
    def _doble_click(self, evento):
        """El Treeview no deja escribir en sus celdas: se pone un Entry justo encima."""
        fila, columna = self.arbol.identify_row(evento.y), self.arbol.identify_column(evento.x)
        clave = {"#2": "cantidad", "#3": "nota" if self.con_nota else None}.get(columna)
        if not fila or not clave:
            return
        self.terminar()
        x, y, ancho, alto = self.arbol.bbox(fila, columna)
        material = next(m for m in self.lista if str(m["id_material"]) == fila)
        antes = material.get(clave)
        escrito = tk.StringVar(value=self.arbol.set(fila, columna))
        self.campo = ttk.Entry(self.arbol, textvariable=escrito)
        self.confirmar_campo = lambda: self._guardar_campo(material, clave, antes)
        self.campo.selection_range(0, "end")
        self.campo.place(x=x, y=y, width=ancho, height=alto)
        self.campo.focus_set()
        self.campo.bind("<Return>", lambda e: self.terminar())
        self.campo.bind("<FocusOut>", lambda e: self.terminar())
        self.campo.bind("<Escape>", lambda e: self._escape_campo(material, clave, antes))
        if clave == "cantidad":      # los avisos cambian mientras se escribe
            escrito.trace_add("write", lambda *args: self._al_escribir_cantidad(material, escrito.get()))
        return "break"

    def _al_escribir_cantidad(self, material, texto):
        texto = texto.strip()
        if self.campo and texto.isdecimal() and int(texto) > 0:
            material["cantidad"] = int(texto)
            self._ha_cambiado(material)

    def _escape_campo(self, material, clave, antes):
        """Se deja la celda como estaba."""
        self._cerrar_campo()
        material[clave] = antes
        self._ha_cambiado(material)
        return "break"               # que no cierre también la ventana

    def _cerrar_campo(self):
        if self.campo:
            campo, self.campo = self.campo, None   # antes de destroy, que provoca un FocusOut
            campo.destroy()

    def _guardar_campo(self, material, clave, antes):
        texto = self.campo.get()
        self._cerrar_campo()
        valor = (texto.strip() or None) if clave == "nota" else self._leer_cantidad(texto)
        if clave == "cantidad" and valor is None:
            valor = antes
        if valor != antes or material.get(clave) != antes:
            material[clave] = valor
            self._ha_cambiado(material)
