"""
tabla_filtrable.py
------------------
Tabla reutilizable (ttk.Treeview) que
  - se ordena al pulsar en la cabecera de una columna (otra vez = al revés),
  - tiene un buscador que no distingue mayúsculas ni tildes,
  - tiene un desplegable por cada campo de filtro, y se pueden combinar,
  - puede tener una casilla ("Solo con problemas").

La usan todas las pantallas. Así ordenar y filtrar está escrito UNA sola vez.

Ejemplo:
    tabla = TablaFiltrable(
        ventana,
        columnas=[("nombre", "Material", 200), ("categoria", "Categoría", 120)],
        filtros=[("categoria", "Categoría")],
    )
    tabla.cargar(lista_de_diccionarios)

Claves especiales de cada fila (diccionario):
  "tag"            color de la fila, configurado con configurar_color()
  "<clave>_orden"  valor con el que se ordena esa columna, si no vale el texto que se
                   ve (los días: Lunes, Martes... no van por orden alfabético)
"""

import tkinter as tk
from tkinter import ttk

from bd.conexion import normalizar   # quita tildes y mayúsculas

TODOS = "Todos"


class TablaFiltrable(ttk.Frame):

    def __init__(self, padre, columnas, filtros=(), casilla=None, buscador=True,
                 al_doble_click=None, al_seleccionar=None, altura=10):
        """
        columnas:       lista de tuplas (clave, título, ancho)
        filtros:        lista de tuplas (clave, título). El valor de la fila puede ser
                        un texto o una lista de textos (las categorías de una sesión)
        casilla:        tupla (texto, función). Marcada, solo salen las filas para las
                        que función(fila) es True
        al_doble_click: función que recibe la fila (diccionario)
        al_seleccionar: función que recibe la fila, o None si no hay ninguna
        """
        super().__init__(padre)
        self.columnas = columnas
        self.filtros = filtros
        self.casilla = casilla
        self.al_doble_click = al_doble_click
        self.al_seleccionar = al_seleccionar

        self.todas_las_filas = []    # todo lo que nos han pasado con cargar()
        self.indices_visibles = []   # posiciones de las que pasan los filtros, en orden
        self.columna_orden = None
        self.orden_descendente = False

        self.texto_busqueda = tk.StringVar()
        self.var_casilla = tk.BooleanVar(value=False)
        self.desplegables = {}       # {clave: Combobox}
        if buscador:
            self._crear_barra_filtros()
        self._crear_tabla(altura)

    # ---------------- Widgets ----------------
    def _crear_barra_filtros(self):
        barra = ttk.Frame(self)
        barra.pack(fill="x", pady=(0, 6))

        ttk.Label(barra, text="Buscar").pack(side="left")
        ttk.Entry(barra, textvariable=self.texto_busqueda, width=18).pack(side="left", padx=(4, 12))
        # trace_add: cada vez que cambia el texto se llama a _refrescar
        self.texto_busqueda.trace_add("write", self._refrescar)

        for clave, titulo in self.filtros:
            ttk.Label(barra, text=titulo).pack(side="left")
            combo = ttk.Combobox(barra, state="readonly", width=12, values=[TODOS])
            combo.set(TODOS)
            combo.bind("<<ComboboxSelected>>", self._refrescar)
            combo.pack(side="left", padx=(4, 12))
            self.desplegables[clave] = combo

        if len(self.filtros) >= 3:      # no cabe todo en una línea: se sigue en otra
            barra = ttk.Frame(self)
            barra.pack(fill="x", pady=(0, 6))
        if self.casilla:
            ttk.Checkbutton(barra, text=self.casilla[0], variable=self.var_casilla,
                            command=self._refrescar).pack(side="left", padx=(0, 12))
        ttk.Button(barra, text="Quitar filtros", command=self.quitar_filtros).pack(side="left")
        self.etiqueta_contador = ttk.Label(barra, style="Suave.TLabel")
        self.etiqueta_contador.pack(side="right")

    def _crear_tabla(self, altura):
        marco = ttk.Frame(self)
        marco.pack(fill="both", expand=True)
        claves = [c[0] for c in self.columnas]
        # show="headings" quita la primera columna vacía que trae el Treeview
        self.arbol = ttk.Treeview(marco, columns=claves, show="headings",
                                  selectmode="browse", height=altura)
        for clave, titulo, ancho in self.columnas:
            # "c=clave" guarda el valor de clave EN ESTE MOMENTO del bucle.
            # Sin él, todas las cabeceras ordenarían por la última columna.
            self.arbol.heading(clave, text=titulo, command=lambda c=clave: self.ordenar_por(c))
            self.arbol.column(clave, width=ancho, anchor="w")
        barra_scroll = ttk.Scrollbar(marco, orient="vertical", command=self.arbol.yview)
        self.arbol.configure(yscrollcommand=barra_scroll.set)
        barra_scroll.pack(side="right", fill="y")
        self.arbol.pack(side="left", fill="both", expand=True)
        self.arbol.bind("<Double-1>", self._doble_click)
        self.arbol.bind("<<TreeviewSelect>>", self._seleccion)

    # ---------------- Lo que usan las pantallas ----------------
    def cargar(self, filas):
        """Recibe una lista de diccionarios y la muestra (respeta filtros y orden)."""
        self.todas_las_filas = list(filas)
        for clave, combo in self.desplegables.items():
            valores = set()
            for fila in self.todas_las_filas:
                valores.update(self._valores_de_filtro(fila, clave))
            combo["values"] = [TODOS] + sorted(valores, key=normalizar)
            # Ancho según el texto más largo, para distinguir "Técnico Superior en..."
            combo.config(width=min(max(len(v) for v in combo["values"]) + 1, 36))
            if combo.get() not in combo["values"]:
                combo.set(TODOS)
        self._refrescar()

    def configurar_color(self, tag, color_fondo):
        self.arbol.tag_configure(tag, background=color_fondo)

    def fila_seleccionada(self):
        """El diccionario de la fila seleccionada, o None."""
        seleccion = self.arbol.selection()
        if not seleccion:
            return None
        return self.todas_las_filas[int(seleccion[0])]   # el iid es la posición

    def filas_visibles(self):
        """Lo que se ve ahora mismo, como {título: valor}. Sirve para exportarlo."""
        return [{titulo: self.todas_las_filas[i].get(clave) for clave, titulo, _ in self.columnas}
                for i in self.indices_visibles]

    def quitar_filtros(self):
        for combo in self.desplegables.values():
            combo.set(TODOS)
        self.var_casilla.set(False)
        self.texto_busqueda.set("")   # esto ya llama a _refrescar, por el trace

    def ordenar_por(self, clave):
        if self.columna_orden == clave:
            self.orden_descendente = not self.orden_descendente
        else:
            self.columna_orden = clave
            self.orden_descendente = False
        self._refrescar()

    # ---------------- Lógica interna ----------------
    @staticmethod
    def _valores_de_filtro(fila, clave):
        """Siempre una lista: ['Plató 1'] o ['Vídeo', 'Sonido']."""
        valor = fila.get(clave)
        if isinstance(valor, list):
            return valor
        return [str(valor)] if valor not in (None, "") else []

    def _pasa_los_filtros(self, fila):
        for clave, combo in self.desplegables.items():
            if combo.get() != TODOS and combo.get() not in self._valores_de_filtro(fila, clave):
                return False
        if self.casilla and self.var_casilla.get() and not self.casilla[1](fila):
            return False
        buscado = normalizar(self.texto_busqueda.get().strip())
        if not buscado:
            return True
        return any(buscado in (normalizar(fila.get(clave)) or "") for clave, _, _ in self.columnas)

    def _clave_para_ordenar(self, indice):
        """Los números se ordenan como números y el texto sin tildes ni mayúsculas."""
        fila = self.todas_las_filas[indice]
        valor = fila.get(self.columna_orden + "_orden", fila.get(self.columna_orden))
        if isinstance(valor, (int, float)):
            return (0, valor, "")
        return (1, 0, normalizar(valor) or "")

    def _refrescar(self, *args):
        # *args recoge los parámetros que mandan Tkinter y trace_add, que no hacen falta
        self.arbol.delete(*self.arbol.get_children())
        self.indices_visibles = [i for i, fila in enumerate(self.todas_las_filas)
                                 if self._pasa_los_filtros(fila)]
        if self.columna_orden is not None:
            self.indices_visibles.sort(key=self._clave_para_ordenar, reverse=self.orden_descendente)

        for i in self.indices_visibles:
            fila = self.todas_las_filas[i]
            valores = ["" if fila.get(clave) is None else fila[clave] for clave, _, _ in self.columnas]
            tags = (fila["tag"],) if fila.get("tag") else ()
            self.arbol.insert("", "end", iid=str(i), values=valores, tags=tags)

        for clave, titulo, _ in self.columnas:   # flecha en la columna que ordena
            flecha = (" ▼" if self.orden_descendente else " ▲") if clave == self.columna_orden else ""
            self.arbol.heading(clave, text=titulo + flecha)
        if self.desplegables or self.casilla:
            self.etiqueta_contador.config(
                text=f"{len(self.indices_visibles)} de {len(self.todas_las_filas)}")
        if self.al_seleccionar:
            self.al_seleccionar(None)            # al repintar se pierde la selección

    def _doble_click(self, evento):
        # Solo si es sobre una fila: doble clic en la cabecera es ordenar dos veces
        if self.arbol.identify_row(evento.y) and self.al_doble_click and self.fila_seleccionada():
            self.al_doble_click(self.fila_seleccionada())

    def _seleccion(self, evento):
        if self.al_seleccionar:
            self.al_seleccionar(self.fila_seleccionada())
