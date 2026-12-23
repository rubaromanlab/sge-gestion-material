"""
flechas.py
----------
Los botones de deshacer (flecha a la izquierda) y rehacer (a la derecha). Están arriba a la derecha en TODAS las ventanas.

  - En la ventana principal y en las de consulta deshacen lo último que se ha guardado
    (ver historial.py).
  - En los formularios deshacen lo que se va cambiando antes de guardar (ver dialogo.py).
"""

import tkinter as tk
from pathlib import Path
from tkinter import ttk

ICONOS = Path(__file__).parent / "iconos"


class Flechas(ttk.Frame):

    def __init__(self, padre, deshacer, rehacer):
        """deshacer y rehacer: funciones sin parámetros."""
        super().__init__(padre)
        # Son imágenes y no letras porque cada ordenador dibuja las flechas de su fuente a su
        # manera. Se guardan en self: si no, Python las borra y el botón se queda vacío.
        self.imagenes = {nombre: tk.PhotoImage(master=self, file=ICONOS / f"{nombre}.png")
                         for nombre in ("deshacer", "deshacer_gris", "rehacer", "rehacer_gris")}
        self.etiqueta = ttk.Label(self, style="Suave.TLabel")
        self.etiqueta.pack(side="left", padx=10)
        self.boton_deshacer = self._boton("deshacer", deshacer)
        self.boton_deshacer.pack(side="left", padx=4)
        self.boton_rehacer = self._boton("rehacer", rehacer)
        self.boton_rehacer.pack(side="left")
        # También con el teclado, en la ventana donde estén estas flechas
        ventana = self.winfo_toplevel()
        ventana.bind("<Control-z>", lambda evento: self.boton_deshacer.invoke())
        ventana.bind("<Control-y>", lambda evento: self.boton_rehacer.invoke())
        self.activar(False, False)

    def _boton(self, nombre, funcion):
        """La imagen gris es la que se ve cuando el botón está desactivado."""
        return ttk.Button(self, style="Flecha.TButton", command=funcion,
                          image=(self.imagenes[nombre], "disabled", self.imagenes[nombre + "_gris"]))

    def activar(self, se_puede_deshacer, se_puede_rehacer):
        """En gris cuando no hay nada que deshacer o rehacer."""
        self.boton_deshacer.config(state="normal" if se_puede_deshacer else "disabled")
        self.boton_rehacer.config(state="normal" if se_puede_rehacer else "disabled")

    def poner_texto(self, texto):
        self.etiqueta.config(text=texto)
