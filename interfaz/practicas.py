"""
practicas.py
------------
En la base de datos toda sesión necesita una práctica (una fila de plantilla_practica).
Para poder reservar sin elegir ninguna, el programa la crea al guardar la sesión:

  - Con nombre escrito a mano -> código "PR-1", "PR-2"... Se queda en la pestaña
    Plantillas y en el desplegable, para usarla otra vez.
  - Sin nombre -> código "AUTO-1", "AUTO-2"... y nombre Profesor-Espacio-Fecha. Es de
    una sola sesión, así que no sale en las listas y se borra cuando se borra la sesión.
"""

import re
import sqlite3

from bd.conexion import normalizar
from interfaz.datos import sincronizar_material

MANUAL = "PR-"
AUTOMATICA = "AUTO-"
LARGO_NOMBRE = 45      # VARCHAR(45) en plantilla_practica


def es_automatica(plantilla):
    return re.fullmatch(AUTOMATICA + r"\d+", plantilla["codigo_plantilla_P"]) is not None


def nombre_plantilla(fila):
    """
    'IS 01 · Montaje mesas analógicas', o solo el código si no tiene nombre.
    Si el código lo ha puesto el programa (PR-1, AUTO-1), se ve solo el nombre.
    """
    codigo, nombre = fila["codigo_plantilla_P"], fila["nombre_plantilla_P"]
    if not nombre:
        return codigo
    if re.fullmatch(f"({MANUAL}|{AUTOMATICA})" + r"\d+", codigo):
        return nombre
    return f"{codigo} · {nombre}"


def nombre_automatico(datos, profesor, espacio, fecha_texto, id_propia=None):
    """
    'Ana Ruiz-Plató 1-07/12/2026'. Si no cabe en 45 caracteres, se recortan el espacio
    y el profesor, nunca la fecha. Si ya existe, se añade (2), (3)...
    id_propia: la práctica que se está renombrando, para que no choque consigo misma.
    """
    usados = {normalizar(nombre_plantilla(p)) for p in datos.plantillas.listar()
              if p["id_plantilla_P"] != id_propia}
    numero = 1
    while True:
        repetido = f" ({numero})" if numero > 1 else ""
        final = f"-{espacio[:18].strip()}-{fecha_texto}{repetido}"
        nombre = profesor[:LARGO_NOMBRE - len(final)].strip() + final
        if normalizar(nombre) not in usados:
            return nombre
        numero += 1


def crear_practica(datos, nombre, material, automatica):
    """Crea la práctica con ese material y devuelve su id."""
    prefijo = AUTOMATICA if automatica else MANUAL
    usados = {p["codigo_plantilla_P"] for p in datos.plantillas.listar()}
    numero = 1
    while f"{prefijo}{numero}" in usados:
        numero += 1
    id_plantilla = datos.plantillas.crear({"codigo_plantilla_P": f"{prefijo}{numero}",
                                           "nombre_plantilla_P": nombre, "tipo": "clase"})
    sincronizar_material(datos.plantillas, id_plantilla, material, con_nota=True)
    return id_plantilla


def limpiar_automaticas(datos):
    """Borra las prácticas automáticas que ya no usa ninguna sesión."""
    for p in datos.plantillas.listar():
        if es_automatica(p):
            try:
                datos.plantillas.borrar(p["id_plantilla_P"])
            except sqlite3.IntegrityError:
                pass   # su sesión todavía existe: la base de datos no deja borrarla
