"""
franja.py
---------
FranjaAviso: el recuadro de color que explica qué le pasa a una sesión.
Es un tk.Text que no se puede editar: si hay muchos avisos, se baja con la barra.
"""

import tkinter as tk
from tkinter import ttk

NEUTRO = "#eeeeee"


class FranjaAviso(ttk.Frame):

    def __init__(self, padre, altura=5):
        super().__init__(padre)
        self.texto = tk.Text(self, height=altura, width=20, wrap="word", relief="flat", padx=10, pady=6,
                             font="TkDefaultFont", state="disabled", cursor="arrow", takefocus=False)
        barra = ttk.Scrollbar(self, orient="vertical", command=self.texto.yview)
        self.texto.configure(yscrollcommand=barra.set)
        barra.pack(side="right", fill="y")
        self.texto.pack(side="left", fill="both", expand=True)

    def poner(self, lineas, color=NEUTRO):
        """lineas: lista de textos, uno por línea."""
        self.texto.config(state="normal", bg=color)   # solo se deja escribir un momento
        self.texto.delete("1.0", "end")
        self.texto.insert("1.0", "\n".join(lineas))
        self.texto.config(state="disabled")
