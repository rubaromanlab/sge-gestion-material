"""
historial.py
------------
Deshacer y rehacer.

Después de cada cambio se guarda una copia entera de la base de datos en la memoria.
Deshacer es volver a poner la copia anterior. Así sirve para cualquier acción (sesiones,
material, plantillas...) sin tener que programar cómo se deshace cada una. La base ocupa
muy poco, así que cada copia es inmediata.

Funciona con dos pilas de pasos: "atras" (lo que se puede deshacer) y "adelante" (lo
que se puede rehacer). Se pierden al cerrar el programa.
"""

import sqlite3


class Historial:

    MAXIMO = 30    # pasos que se recuerdan

    def __init__(self, conexion):
        self.conexion = conexion
        self.actual = self._copiar()
        self.atras = []       # tuplas (copia de ANTES del cambio, descripción, fecha)
        self.adelante = []    # tuplas (copia de DESPUÉS del cambio, descripción, fecha)

    def _copiar(self):
        """Copia la base entera a otra que solo existe en la memoria."""
        copia = sqlite3.connect(":memory:")
        self.conexion.con.backup(copia)
        return copia

    def registrar(self, descripcion, fecha=None):
        """
        Se llama DESPUÉS de cada cambio.
        fecha: día de la sesión que ha cambiado, para poder enseñar su semana.
        """
        self.atras.append((self.actual, descripcion, fecha))
        self.atras = self.atras[-self.MAXIMO:]
        self.adelante = []     # tras un cambio nuevo ya no hay nada que rehacer
        self.actual = self._copiar()

    def deshacer(self):
        """Devuelve (descripción, fecha) de lo deshecho, o None si no hay nada."""
        return self._mover(self.atras, self.adelante)

    def rehacer(self):
        return self._mover(self.adelante, self.atras)

    def _mover(self, origen, destino):
        if not origen:
            return None
        copia, descripcion, fecha = origen.pop()
        destino.append((self.actual, descripcion, fecha))
        copia.backup(self.conexion.con)    # sustituye todo el contenido de stock.db
        self.actual = copia
        return descripcion, fecha
