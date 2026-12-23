"""
informes.py
-----------
Une la interfaz con las salidas de Johan: pregunta dónde guardar, llama a sus clases
y avisa del resultado. El Excel y el PDF los hace el código de la carpeta salidas/.

Los import de salidas van DENTRO de cada función a propósito: pandas y seaborn tardan
en cargar, y así el programa se abre rápido y funciona (sin informes) aunque no estén
instalados.
"""

import os
import subprocess
import sys
from datetime import timedelta
from tkinter import filedialog, messagebox


def avisar_librerias(ventana, error):
    messagebox.showerror(
        "Faltan librerías",
        "Para los informes y los gráficos hay que instalar unas librerías. En la terminal, "
        f"dentro de la carpeta del proyecto:\n\npython -m pip install -r requirements.txt\n\n({error})",
        parent=ventana)


def _pedir_ruta(ventana, titulo, nombre, extension, tipo):
    """Abre la ventana de «Guardar como». Devuelve '' si se cancela."""
    return filedialog.asksaveasfilename(parent=ventana, title=titulo, initialfile=nombre,
                                        defaultextension=extension, filetypes=[(tipo, "*" + extension)])


def _avisar_guardado(ventana, ruta):
    if messagebox.askyesno("Guardado", f"Guardado en:\n{ruta}\n\n¿Quieres abrirlo?", parent=ventana):
        if sys.platform == "win32":
            os.startfile(ruta)
        else:
            subprocess.Popen(["open" if sys.platform == "darwin" else "xdg-open", str(ruta)])


def _avisar_error(ventana, error):
    messagebox.showerror("No se ha podido guardar",
                         f"Si el archivo está abierto, ciérralo y prueba otra vez.\n\n{error}", parent=ventana)


def exportar_semana(ventana, datos, lunes):
    """Informe de la semana para la reunión: hoja de sesiones y hoja de conflictos."""
    try:
        from salidas import consultas
        from salidas.excel import ExportadorExcel
    except ImportError as error:
        avisar_librerias(ventana, error)
        return
    ruta = _pedir_ruta(ventana, "Exportar semana", f"semana_{lunes}.xlsx", ".xlsx", "Excel")
    if not ruta:
        return
    con = datos.conexion.con
    sesiones = consultas.sesiones_semana(con, lunes)
    conflictos = consultas.conflictos(con, lunes, lunes + timedelta(days=6))
    # La consulta de Johan también mira los consumibles. Se quitan para que el Excel
    # diga lo mismo que el semáforo, que no los controla (la cinta tiene stock 0).
    consumibles = [m["nombre_material"] for m in datos.materiales.listar(filtro={"es_consumible": 1})]
    conflictos = conflictos[~((conflictos["tipo"] == "material") & conflictos["recurso"].isin(consumibles))]
    try:
        ruta = ExportadorExcel().informe_semanal(sesiones, conflictos, ruta)
    except OSError as error:
        _avisar_error(ventana, error)
    else:
        _avisar_guardado(ventana, ruta)


def exportar_tabla(ventana, tabla, nombre):
    """Exporta una TablaFiltrable tal y como se ve: con sus filtros y su orden."""
    try:
        import pandas as pd
        from salidas.excel import ExportadorExcel
    except ImportError as error:
        avisar_librerias(ventana, error)
        return
    filas = tabla.filas_visibles()
    if not filas:
        messagebox.showinfo("Exportar", "La tabla está vacía: no hay nada que exportar.", parent=ventana)
        return
    ruta = _pedir_ruta(ventana, "Exportar tabla", f"{nombre.lower()}.xlsx", ".xlsx", "Excel")
    if not ruta:
        return
    try:
        ruta = ExportadorExcel().exportar_consulta(pd.DataFrame(filas), ruta, hoja=nombre)
    except OSError as error:
        _avisar_error(ventana, error)
    else:
        _avisar_guardado(ventana, ruta)


def guardar_ficha(ventana, datos, sesion):
    """Ficha PDF de una sesión."""
    try:
        from salidas.ficha import GeneradorFicha
    except ImportError as error:
        avisar_librerias(ventana, error)
        return
    codigo = sesion["codigo_plantilla_P"].replace(" ", "_").replace("/", "-")
    ruta = _pedir_ruta(ventana, "Guardar ficha", f"ficha_{codigo}_{sesion['fecha_sesion']}.pdf", ".pdf", "PDF")
    if not ruta:
        return
    try:
        ruta = GeneradorFicha().generar(datos.conexion.con, sesion["id_sesion"], ruta)
    except OSError as error:
        _avisar_error(ventana, error)
    else:
        _avisar_guardado(ventana, ruta)


def importar_inventario(ventana, datos):
    """Lee un Excel de inventario. Devuelve True si se ha guardado algo."""
    try:
        from salidas import consultas
        from salidas.excel import ImportadorExcel
    except ImportError as error:
        avisar_librerias(ventana, error)
        return False
    ruta = filedialog.askopenfilename(parent=ventana, title="Importar inventario", filetypes=[("Excel", "*.xlsx")])
    if not ruta:
        return False
    con = datos.conexion.con
    try:
        validas, errores = ImportadorExcel().leer_inventario(ruta, consultas.nombres_categorias(con))
    except Exception as error:   # columnas que faltan, archivo dañado, abierto en Excel...
        messagebox.showerror("No se puede leer el Excel", str(error), parent=ventana)
        return False

    texto = f"Filas correctas: {len(validas)}"
    if errores:
        texto += f"\nFilas con errores, que no se guardarán: {len(errores)}\n\n" + "\n".join(errores[:10])
        if len(errores) > 10:
            texto += f"\n… y {len(errores) - 10} más"
    if validas.empty:
        messagebox.showwarning("Importar inventario", texto, parent=ventana)
        return False
    texto += "\n\nEl material que ya existe se actualiza y el nuevo se añade. ¿Guardar?"
    if not messagebox.askyesno("Importar inventario", texto, parent=ventana):
        return False
    hecho = consultas.guardar_inventario(con, validas)
    messagebox.showinfo("Importar inventario",
                        f"Nuevos: {hecho['creados']}\nActualizados: {hecho['actualizados']}", parent=ventana)
    return True
