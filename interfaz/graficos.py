"""
graficos.py
-----------
Ventana "Gráficos": mete los gráficos de Johan (salidas/graficos.py) en la interfaz.

FigureCanvasTkAgg convierte una figura de matplotlib en un widget de Tkinter, así que
se coloca con pack() como cualquier otro.
"""

from datetime import date
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from matplotlib.figure import Figure

from interfaz.dialogo import Dialogo
from interfaz.utilidades import iso_a_texto, texto_a_iso
from salidas import consultas
from salidas.graficos import GeneradorGraficos
from salidas.preferencias import Preferencias

DEMANDA = "Demanda y material disponible"
POR_DIA = "Sesiones por día"
MAS_USADO = "Material más usado"
POR_SESION = "Unidades por sesión"


class VentanaGraficos(Dialogo):

    def __init__(self, padre, datos):
        super().__init__(padre, "Gráficos", redimensionable=True)
        self.con = datos.conexion.con
        self.generador = GeneradorGraficos()
        self.preferencias = Preferencias()   # recuerda el último tipo y los últimos colores

        # Al abrir se ven todas las sesiones que hay guardadas
        fechas = [s["fecha_sesion"] for s in datos.sesiones.listar(orden="fecha_sesion")]
        fechas = fechas or [date.today().isoformat()]
        self.var_desde = tk.StringVar(value=iso_a_texto(fechas[0]))
        self.var_hasta = tk.StringVar(value=iso_a_texto(fechas[-1]))
        self.var_grafico = tk.StringVar(value=DEMANDA)
        self.var_tipo = tk.StringVar(value=self.preferencias.obtener("tipo_grafico"))
        self.var_paleta = tk.StringVar(value=self.preferencias.obtener("paleta"))
        self._crear_barra()

        self.figura = Figure(figsize=(9, 4.8), dpi=100)
        self.lienzo = FigureCanvasTkAgg(self.figura, master=self.cuerpo)
        self.lienzo.get_tk_widget().pack(fill="both", expand=True, pady=(10, 0))
        self.dibujar()
        self.mostrar()

    def _crear_barra(self):
        barra = ttk.Frame(self.cuerpo)
        barra.pack(fill="x")

        def desplegable(texto, variable, valores, ancho):
            ttk.Label(barra, text=texto).pack(side="left")
            combo = ttk.Combobox(barra, textvariable=variable, values=list(valores),
                                 state="readonly", width=ancho)
            combo.pack(side="left", padx=(4, 10))
            combo.bind("<<ComboboxSelected>>", self.dibujar)
            return combo

        desplegable("Gráfico", self.var_grafico, (DEMANDA, POR_DIA, MAS_USADO, POR_SESION), 28)
        self.combo_tipo = desplegable("Tipo", self.var_tipo, GeneradorGraficos.TIPOS_DISTRIBUCION, 10)
        self.combo_paleta = desplegable("Colores", self.var_paleta, Preferencias.VALIDOS["paleta"], 10)
        barra = ttk.Frame(self.cuerpo)      # segunda línea: fechas y guardar
        barra.pack(fill="x", pady=(8, 0))
        for texto, variable in (("Desde", self.var_desde), ("hasta", self.var_hasta)):
            ttk.Label(barra, text=texto).pack(side="left")
            campo = ttk.Entry(barra, textvariable=variable, width=11)
            campo.pack(side="left", padx=(4, 8))
            campo.bind("<Return>", self.dibujar)
        ttk.Button(barra, text="Ver", width=5, command=self.dibujar).pack(side="left")
        ttk.Button(barra, text="Guardar imagen", command=self.guardar_png).pack(side="right", padx=(10, 0))

    def dibujar(self, evento=None):
        try:
            desde, hasta = texto_a_iso(self.var_desde.get()), texto_a_iso(self.var_hasta.get())
        except ValueError:
            messagebox.showwarning("Fechas", "Escribe las fechas así: 07/12/2026", parent=self)
            return
        grafico, paleta = self.var_grafico.get(), self.var_paleta.get()
        # Solo se pueden tocar las opciones que ese gráfico usa
        self.combo_tipo.config(state="readonly" if grafico == POR_SESION else "disabled")
        self.combo_paleta.config(state="readonly" if grafico in (POR_SESION, MAS_USADO) else "disabled")

        self.figura.clear()
        ax = self.figura.add_subplot()
        if grafico == DEMANDA:
            self.generador.demanda_frente_stock(ax, consultas.demanda_por_categoria(self.con, desde, hasta))
        elif grafico == POR_DIA:
            self.generador.sesiones_por_dia(ax, consultas.sesiones_por_dia(self.con, desde, hasta))
        elif grafico == MAS_USADO:
            self.generador.material_mas_usado(
                ax, consultas.material_mas_usado(self.con, desde, hasta), paleta=paleta)
        else:
            self.generador.unidades_por_sesion(
                ax, consultas.unidades_por_sesion(self.con, desde, hasta),
                tipo=self.var_tipo.get(), paleta=paleta)
        self.figura.tight_layout()
        self.lienzo.draw()
        self._guardar_preferencias()

    def al_deshacer(self):
        self.dibujar()

    def _guardar_preferencias(self):
        self.preferencias.cambiar("tipo_grafico", self.var_tipo.get())
        self.preferencias.cambiar("paleta", self.var_paleta.get())
        try:
            self.preferencias.guardar()
        except OSError:
            pass   # si no se pueden guardar, el gráfico funciona igual

    def guardar_png(self):
        ruta = filedialog.asksaveasfilename(parent=self, title="Guardar gráfico", defaultextension=".png",
                                            initialfile="grafico.png", filetypes=[("Imagen PNG", "*.png")])
        if not ruta:
            return
        try:
            ruta = self.generador.guardar_png(self.figura, ruta)
        except OSError as error:
            messagebox.showerror("No se ha podido guardar", str(error), parent=self)
        else:
            messagebox.showinfo("Gráfico guardado", f"Guardado en:\n{ruta}", parent=self)
