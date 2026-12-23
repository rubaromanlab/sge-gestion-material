"""
datos.py
--------
Junta en un solo objeto todo lo que la interfaz usa de la base de datos de Bárbara.

Así cada pantalla recibe UN parámetro ("datos") en vez de diez, y todas comparten
la misma conexión. Aquí no hay SQL: solo se crean los objetos del bloque A.

    datos.sesiones.semana("2026-12-07")
    datos.disponibilidad.comprobar_sesion(8)
"""

from bd.disponibilidad import Disponibilidad
from bd.repositorios import (CategoriaRepo, EspacioRepo, GrupoRepo, MaterialRepo,
                             ModuloRepo, PlantillaRepo, SesionRepo, TitulacionRepo)


class Datos:

    def __init__(self, conexion):
        self.conexion = conexion
        self.titulaciones = TitulacionRepo(conexion)
        self.modulos = ModuloRepo(conexion)
        self.grupos = GrupoRepo(conexion)
        self.espacios = EspacioRepo(conexion)
        self.categorias = CategoriaRepo(conexion)
        self.materiales = MaterialRepo(conexion)
        self.plantillas = PlantillaRepo(conexion)
        self.sesiones = SesionRepo(conexion)
        self.disponibilidad = Disponibilidad(conexion)


def sincronizar_material(repo, id_, lista, con_nota=False):
    """
    Deja el material guardado igual que la lista del formulario.

    repo:     datos.sesiones o datos.plantillas (los dos tienen material(),
              poner_material() y quitar_material())
    lista:    diccionarios con id_material, cantidad y, en las plantillas, nota
    """
    ids_nuevos = {m["id_material"] for m in lista}
    for guardado in repo.material(id_):
        if guardado["id_material"] not in ids_nuevos:
            repo.quitar_material(id_, guardado["id_material"])
    for m in lista:
        if con_nota:
            repo.poner_material(id_, m["id_material"], m["cantidad"], m.get("nota"))
        else:
            repo.poner_material(id_, m["id_material"], m["cantidad"])
