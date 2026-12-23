"""
utilidades.py
-------------
Funciones pequeñas que usan varias pantallas: fechas, textos y mensajes de error.

En la base de datos las fechas van como "AAAA-MM-DD" y las horas como "HH:MM", para
que se ordenen bien como texto. En la pantalla las fechas se ven como "DD/MM/AAAA".
"""

from datetime import date, datetime, timedelta

from interfaz.practicas import nombre_plantilla

DIAS_SEMANA = ["Lunes", "Martes", "Miércoles", "Jueves", "Viernes", "Sábado", "Domingo"]

# Colores de fondo del semáforo. Las claves son las que devuelve Disponibilidad.
COLORES = {
    "verde": "#d4f5d0",
    "ambar": "#ffe9ae",
    "rojo": "#f9c4c4",
    "cancelada": "#e4e4e4",
}


# ---------------- Fechas y horas ----------------
def lunes_de(un_dia):
    """Devuelve el lunes de la semana en la que cae 'un_dia' (un objeto date)."""
    return un_dia - timedelta(days=un_dia.weekday())


def iso_a_texto(fecha_iso):
    """'2026-12-04' -> '04/12/2026' (para enseñarla en pantalla)."""
    return date.fromisoformat(fecha_iso).strftime("%d/%m/%Y")


def texto_a_iso(texto):
    """'04/12/2026' -> '2026-12-04'. Lanza ValueError si no es una fecha válida."""
    return datetime.strptime(texto.strip(), "%d/%m/%Y").strftime("%Y-%m-%d")


def nombre_dia(fecha_iso):
    """'2026-12-04' -> 'Viernes'."""
    return DIAS_SEMANA[date.fromisoformat(fecha_iso).weekday()]


def hora_valida(texto):
    """True si es una hora HH:MM con dos cifras ('09:30'). '9:30' no vale."""
    try:
        datetime.strptime(texto, "%H:%M")
    except ValueError:
        return False
    return len(texto) == 5


# ---------------- Textos ----------------
def describir_sesiones(datos, ids):
    """[8, 9] -> '04 DSLR · Operativa DSLR de César Cameno (08:30–14:15) y PDH 10 de ...'."""
    textos = []
    for id_sesion in ids:
        s = datos.sesiones.obtener(id_sesion)
        textos.append(f"{nombre_plantilla(s)} de {s['profesor']} "
                      f"({s['hora_inicio_sesion']}–{s['hora_fin_sesion']})")
    return " y ".join(textos)


def explicar_disponibilidad(datos, resultado):
    """
    Convierte lo que devuelve Disponibilidad.comprobar() en una lista de líneas:

        Falta:
          • Trípode de vídeo: pide 2 y hay 1
        Va justo:
          • Antorcha LED: pide 2 y hay 2
    """
    if resultado["semaforo"] == "cancelada":
        return ["Cancelada: no ocupa espacio ni material."]
    lineas = []
    if resultado["espacio"]:
        lineas.append("Espacio ocupado por:")
        lineas += [f"  • {describir_sesiones(datos, [id_])}" for id_ in resultado["espacio"]]
    for titulo, materiales in (("Falta:", resultado["faltas"]), ("Va justo:", resultado["al_limite"])):
        if materiales:
            lineas.append(titulo)
            lineas += [f"  • {m['nombre_material']}: pide {m['pide']} y hay {max(m['libres'], 0)}"
                       for m in materiales]
    return lineas or ["Todo cabe: hay material y el espacio está libre."]


# ---------------- Validación y errores ----------------
def comprobar_texto(valor, nombre, largo, errores, obligatorio=True):
    """Añade a la lista 'errores' un aviso si el texto está vacío o es muy largo."""
    if obligatorio and not valor:
        errores.append(f"Falta rellenar: {nombre}.")
    elif len(valor) > largo:
        errores.append(f"{nombre}: como máximo {largo} caracteres (hay {len(valor)}).")


def explicar_error_bd(error):
    """Traduce un sqlite3.IntegrityError a una frase que se entienda."""
    texto = str(error)
    if "UNIQUE" in texto:
        return "Ya existe otro con ese mismo nombre o código."
    if "FOREIGN KEY" in texto:
        return "No se puede borrar porque se está usando en otra parte del programa."
    return f"La base de datos no acepta estos datos:\n{texto}"
