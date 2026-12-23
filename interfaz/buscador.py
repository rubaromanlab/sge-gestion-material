"""
buscador.py
-----------
BuscadorMaterial: un campo de texto que, al escribir, despliega debajo el material que
coincide. Al pulsar el campo vacío sale todo el inventario.

Con el teclado: flechas arriba y abajo para moverse, Intro para elegir, Escape para cerrar.
"""

import tkinter as tk
from tkinter import ttk

from bd.conexion import normalizar


class BuscadorMaterial(ttk.Entry):

    def __init__(self, padre, catalogo, texto_libres, al_elegir, al_confirmar):
        """
        catalogo:      lista de materiales (diccionarios de MaterialRepo)
        texto_libres:  función que recibe un id y devuelve lo que se pone al lado del nombre
        al_elegir:     función que se llama cuando se elige uno de la lista
        al_confirmar:  función que se llama al pulsar Intro con el nombre ya completo
        """
        self.texto = tk.StringVar()
        super().__init__(padre, textvariable=self.texto)
        self.catalogo = catalogo
        self.texto_libres = texto_libres
        self.al_elegir = al_elegir
        self.al_confirmar = al_confirmar
        self.resultados = []

        # La lista cuelga de la ventana, no del marco: así se ve por encima de lo demás
        ventana = self.winfo_toplevel()
        self.desplegable = tk.Frame(ventana, relief="solid", borderwidth=1)
        self.lista = tk.Listbox(self.desplegable, height=8, activestyle="none", relief="flat",
                                borderwidth=0, highlightthickness=0, font="TkDefaultFont",
                                selectbackground="#4a6984", selectforeground="white")
        barra = ttk.Scrollbar(self.desplegable, orient="vertical", command=self.lista.yview)
        self.lista.configure(yscrollcommand=barra.set)
        barra.pack(side="right", fill="y")
        self.lista.pack(side="left", fill="both", expand=True)

        self.texto.trace_add("write", self._al_escribir)
        self.bind("<Button-1>", lambda evento: self.abrir())
        self.bind("<Down>", lambda evento: self._mover(1))
        self.bind("<Up>", lambda evento: self._mover(-1))
        self.bind("<Return>", self._intro)
        self.bind("<Escape>", self._escape)
        self.bind("<FocusOut>", lambda evento: self.cerrar())
        self.lista.bind("<Button-1>", self._pulsar)
        ventana.bind("<Button-1>", self._pulsar_fuera, add="+")

    # ---------------- Abrir y cerrar ----------------
    def abierto(self):
        return bool(self.desplegable.winfo_ismapped())

    def abrir(self):
        buscado = normalizar(self.texto.get().strip())
        self.resultados = [m for m in self.catalogo
                           if buscado in normalizar(m["nombre_material"] + " " + m["nombre_categoria"])]
        self.lista.delete(0, "end")
        for m in self.resultados:
            libres = self.texto_libres(m["id_material"])
            self.lista.insert("end", f" {m['nombre_material']}" + (f"   ({libres})" if libres else ""))
        if not self.resultados:
            self.lista.insert("end", " No hay ningún material con ese nombre")
        self.lista.config(height=min(8, max(1, len(self.resultados))))   # sin hueco vacío debajo
        ventana = self.winfo_toplevel()
        self.desplegable.place(x=self.winfo_rootx() - ventana.winfo_rootx(),
                               y=self.winfo_rooty() - ventana.winfo_rooty() + self.winfo_height(),
                               width=self.winfo_width())
        self.desplegable.lift()

    def cerrar(self):
        self.desplegable.place_forget()

    # ---------------- Elegir ----------------
    def material(self):
        """El material escrito, o None si no coincide con ninguno."""
        buscado = normalizar(self.texto.get().strip())
        for m in self.catalogo:
            if normalizar(m["nombre_material"]) == buscado:
                return m
        return None

    def vaciar(self):
        self.texto.set("")
        self.cerrar()

    def _elegir(self, posicion):
        if posicion < len(self.resultados):
            self.texto.set(self.resultados[posicion]["nombre_material"])
            self.cerrar()
            self.al_elegir()

    def _al_escribir(self, *args):
        if self.focus_get() is self:     # no cuando el texto lo pone el programa
            self.abrir()

    def _mover(self, paso):
        if not self.abierto():
            self.abrir()
        elegida = self.lista.curselection()
        nueva = elegida[0] + paso if elegida else 0
        nueva = max(0, min(nueva, self.lista.size() - 1))
        self.lista.selection_clear(0, "end")
        self.lista.selection_set(nueva)
        self.lista.see(nueva)
        return "break"

    def _intro(self, evento):
        if not self.abierto():
            self.al_confirmar()
        elif self.lista.curselection():
            self._elegir(self.lista.curselection()[0])
        else:
            self._elegir(0)              # sin moverse con las flechas: el primero
        return "break"

    def _escape(self, evento):
        if self.abierto():
            self.cerrar()
            return "break"               # que no cierre también la ventana

    def _pulsar(self, evento):
        self._elegir(self.lista.nearest(evento.y))
        return "break"                   # que la lista no se quede con el foco

    def _pulsar_fuera(self, evento):
        """Pulsar en cualquier otro sitio de la ventana cierra la lista."""
        if evento.widget is not self and not str(evento.widget).startswith(str(self.desplegable)):
            self.cerrar()
