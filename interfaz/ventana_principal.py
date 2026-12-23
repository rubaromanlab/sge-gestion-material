"""
ventana_principal.py
--------------------
VentanaPrincipal hereda de tk.Tk: ES la ventana del programa.

Tiene un menú, un ttk.Notebook con cuatro pestañas (Mes, Semana, Plantillas y Material)
y las flechas de deshacer y rehacer.
Lo que se usa menos se abre desde el menú en una ventana aparte.
"""

from datetime import timedelta
import tkinter as tk
from tkinter import messagebox, ttk

from interfaz import informes
from interfaz.calendario import VistaMes
from interfaz.catalogo import CATALOGOS, VentanaCatalogo
from interfaz.conflictos import VentanaConflictos
from interfaz.datos import Datos
from interfaz.flechas import Flechas
from interfaz.historial import Historial
from interfaz.material import VistaMaterial
from interfaz.plantillas import VistaPlantillas
from interfaz.vista_semanal import VistaSemanal


class VentanaPrincipal(tk.Tk):

    def __init__(self, conexion):
        super().__init__()
        self.datos = Datos(conexion)
        self.historial = Historial(conexion)
        self.todas_las_flechas = []
        self.title("CES · Control de material de prácticas")
        self.geometry("1180x700")
        self.minsize(1000, 560)
        self._crear_estilos()

        self.pestanas = ttk.Notebook(self)
        self.pestanas.pack(fill="both", expand=True, padx=8, pady=8)
        self.semana = VistaSemanal(self.pestanas, self.datos, self.cambio)
        self.mes = VistaMes(self.pestanas, self.datos, self._ver_semana,
                            self.semana.lunes + timedelta(days=3))   # el jueves decide el mes
        self.plantillas = VistaPlantillas(self.pestanas, self.datos, self.cambio)
        self.material = VistaMaterial(self.pestanas, self.datos, self.cambio)
        # Al abrir se ve la primera, el mes
        self.pestanas.add(self.mes, text="MES")
        self.pestanas.add(self.semana, text="SEMANA")
        self.pestanas.add(self.plantillas, text="PLANTILLAS")
        self.pestanas.add(self.material, text="MATERIAL")
        self._crear_menu()
        self._crear_flechas()

    def _crear_estilos(self):
        estilo = ttk.Style(self)
        estilo.theme_use("clam")    # se ve igual en Windows, Mac y Linux
        self.configure(background=estilo.lookup("TFrame", "background"))
        estilo.configure("Treeview", rowheight=26)
        estilo.configure("Treeview.Heading", font=("TkDefaultFont", 10, "bold"))
        estilo.configure("Titulo.TLabel", font=("TkDefaultFont", 13, "bold"))
        estilo.configure("Subtitulo.TLabel", font=("TkDefaultFont", 10, "bold"))
        estilo.configure("TLabelframe.Label", font=("TkDefaultFont", 11, "bold"), foreground="#1d3d8f")
        estilo.configure("Suave.TLabel", foreground="#666666")
        estilo.configure("Principal.TButton", font=("TkDefaultFont", 10, "bold"))
        estilo.configure("Flecha.TButton", padding=(8, 3))
        # Los desplegables, en blanco: en gris parece que no se pueden tocar
        estilo.map("TCombobox", fieldbackground=[("disabled", "#dcdad5"), ("readonly", "white")])
        estilo.configure("TNotebook.Tab", padding=(14, 5))

    def _crear_menu(self):
        barra = tk.Menu(self)

        archivo = tk.Menu(barra, tearoff=False)   # tearoff=False quita una línea de puntos
        archivo.add_command(label="Exportar semana a Excel…",
                            command=lambda: informes.exportar_semana(self, self.datos, self.semana.lunes))
        archivo.add_command(label="Exportar la tabla que se ve a Excel…", command=self._exportar_tabla)
        archivo.add_command(label="Importar inventario desde Excel…", command=self._importar)
        archivo.add_separator()
        archivo.add_command(label="Cierre de curso…", command=self._abrir_cierre)
        archivo.add_command(label="Restaurar los datos de ejemplo…", command=self._restaurar)
        archivo.add_separator()
        archivo.add_command(label="Salir", command=self.destroy)
        barra.add_cascade(label="Archivo", menu=archivo)

        menu_datos = tk.Menu(barra, tearoff=False)
        for nombre, config_tabla in CATALOGOS.items():
            # "n=nombre" guarda el valor de esta vuelta del bucle (ver tabla_filtrable.py)
            menu_datos.add_command(
                label=config_tabla["titulo"] + "…",
                command=lambda n=nombre: VentanaCatalogo(self, self.datos, n, self.cambio))
        barra.add_cascade(label="Datos", menu=menu_datos)

        menu_informes = tk.Menu(barra, tearoff=False)
        menu_informes.add_command(label="Gráficos…", command=self._abrir_graficos)
        menu_informes.add_command(label="Conflictos…", command=self._abrir_conflictos)
        menu_informes.add_command(label="Ficha PDF de la sesión seleccionada…", command=self._ficha)
        barra.add_cascade(label="Informes", menu=menu_informes)

        ayuda = tk.Menu(barra, tearoff=False)
        ayuda.add_command(label="Acerca de", command=self._acerca_de)
        barra.add_cascade(label="Ayuda", menu=ayuda)
        self.config(menu=barra)

    # ---------------- Deshacer y rehacer ----------------
    def _crear_flechas(self):
        """A la derecha de las pestañas: se ven desde todas."""
        flechas = Flechas(self, self.deshacer, self.rehacer)
        # place y no pack: así va en la misma línea que las pestañas, sin ocupar otra
        flechas.place(relx=1.0, x=-10, y=4, anchor="ne")
        self.anadir_flechas(flechas)

    def anadir_flechas(self, flechas):
        """Las ventanas de consulta tienen sus propias flechas, que hacen lo mismo que estas."""
        self.todas_las_flechas.append(flechas)
        self._activar_flechas()

    def _activar_flechas(self, texto=""):
        # Las de las ventanas que ya se han cerrado se quitan de la lista
        self.todas_las_flechas = [f for f in self.todas_las_flechas if f.winfo_exists()]
        for flechas in self.todas_las_flechas:
            flechas.activar(bool(self.historial.atras), bool(self.historial.adelante))
            flechas.poner_texto(texto)

    def deshacer(self):
        self._mover_historial("Deshecho", self.historial.deshacer())

    def rehacer(self):
        self._mover_historial("Rehecho", self.historial.rehacer())

    def _mover_historial(self, verbo, hecho):
        """hecho: (descripción, fecha), o None si no había nada."""
        if hecho is None:
            return
        descripcion, fecha = hecho
        self._actualizar(fecha)
        # Una descripción muy larga taparía las pestañas
        self._activar_flechas(f"{verbo}: {descripcion}"[:70])

    def cambio(self, descripcion, fecha=None):
        """
        La llaman las pantallas DESPUÉS de guardar o borrar algo.
        descripcion: qué se ha hecho. fecha: día de la sesión, para enseñar su semana.
        """
        self.historial.registrar(descripcion, fecha)
        self._actualizar(fecha)

    def _actualizar(self, fecha):
        if fecha:
            self.semana.ir_a(fecha)
        self.recargar_todo()
        self._activar_flechas()

    def _ver_semana(self, fecha):
        """Se ha pulsado un día del calendario."""
        self.semana.ir_a(fecha)
        self.pestanas.select(self.semana)

    def recargar_todo(self):
        """Las cuatro pestañas vuelven a leer los datos."""
        self.semana.recargar()
        self.mes.recargar()
        self.plantillas.recargar()
        self.material.recargar()

    # ---------------- Opciones del menú ----------------
    def _exportar_tabla(self):
        vista = self.nametowidget(self.pestanas.select())     # la pestaña que se ve
        if vista is self.mes:
            messagebox.showinfo("Exportar", "El calendario no es una tabla. Ve antes a otra pestaña.", parent=self)
            return
        informes.exportar_tabla(self, vista.tabla, self.pestanas.tab(vista, "text").capitalize())

    def _importar(self):
        if informes.importar_inventario(self, self.datos):
            self.cambio("importar el inventario")

    def _abrir_cierre(self):
        from interfaz.cierre import VentanaCierre
        VentanaCierre(self, self.datos, self.cambio)

    def _abrir_graficos(self):
        try:
            from interfaz.graficos import VentanaGraficos   # carga seaborn: tarda un poco
        except ImportError as error:
            informes.avisar_librerias(self, error)
            return
        VentanaGraficos(self, self.datos)

    def _abrir_conflictos(self):
        VentanaConflictos(self, self.datos, self.semana.lunes, self.semana.editar_sesion)

    def _ficha(self):
        self.pestanas.select(self.semana)
        self.semana.ficha_pdf()

    def _restaurar(self):
        if messagebox.askyesno(
                "Restaurar datos de ejemplo",
                "Se borra TODO lo que hay guardado, también los históricos, y se vuelve a los "
                "datos de ejemplo.\n\nCuando cierres el programa ya no se podrá deshacer. ¿Seguir?", icon="warning", default="no", parent=self):
            self.datos.conexion.regenerar()
            self.cambio("restaurar los datos de ejemplo")

    def _acerca_de(self):
        messagebox.showinfo("Acerca de", "Control de material de prácticas del CES\n"
                                         "Proyecto SGE · Python, Tkinter y SQLite", parent=self)
