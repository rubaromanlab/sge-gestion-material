"""
dialogo.py
----------
Clases base de las ventanas secundarias (tk.Toplevel).

  Dialogo      ventana de consulta (gráficos, conflictos, catálogos, cierre). Sus flechas
               deshacen lo último que se ha guardado en el programa.
  Formulario   ventana para rellenar datos. Sus flechas deshacen lo que se ha ido
               cambiando en ella, sin tocar la base de datos.
"""

import time
import tkinter as tk
from tkinter import ttk

from interfaz.flechas import Flechas

FONDO = "#dcdad5"   # el gris del tema "clam", para que no se vea el blanco del Toplevel


class Dialogo(tk.Toplevel):

    def __init__(self, padre, titulo, redimensionable=False):
        super().__init__(padre, background=FONDO)
        self.withdraw()                # oculta hasta que esté colocada: así no "salta"
        self.title(titulo)
        self.resizable(redimensionable, redimensionable)
        self.cuerpo = ttk.Frame(self, padding=15)
        self.cuerpo.pack(fill="both", expand=True)
        cabecera = ttk.Frame(self.cuerpo)
        cabecera.pack(fill="x", pady=(0, 10))
        ttk.Label(cabecera, text=titulo, style="Titulo.TLabel").pack(side="left")
        self.flechas = self._crear_flechas(cabecera)
        self.flechas.pack(side="right")
        self.bind("<Escape>", lambda evento: self.destroy())

    def _crear_flechas(self, padre):
        principal = self._root()       # la VentanaPrincipal
        flechas = Flechas(padre, lambda: self._mover(principal.deshacer),
                          lambda: self._mover(principal.rehacer))
        principal.anadir_flechas(flechas)
        return flechas

    def _mover(self, accion):
        accion()
        self.al_deshacer()

    def al_deshacer(self):
        """Las hijas lo cambian para volver a leer sus datos después de deshacer."""

    def mostrar(self):
        """Centra la ventana sobre la principal y la enseña. Se llama al final del __init__."""
        principal = self.master.winfo_toplevel()
        self.update_idletasks()        # calcula el tamaño real antes de centrar
        ancho, alto = self.winfo_reqwidth(), self.winfo_reqheight()
        x = principal.winfo_rootx() + (principal.winfo_width() - ancho) // 2
        y = principal.winfo_rooty() + (principal.winfo_height() - alto) // 2
        # En una pantalla pequeña se recorta la altura (encoge la tabla) para que los botones
        # de abajo se vean siempre. 80 píxeles: el título y la barra de tareas de Windows.
        disponible = self.winfo_screenheight() - 80
        if alto > disponible:
            alto = disponible
            self.geometry(f"{ancho}x{alto}")
        y = min(y, disponible - alto)
        self.geometry(f"+{max(x, 0)}+{max(y, 0)}")
        self.transient(principal)      # siempre por encima de la principal
        self.deiconify()
        self.wait_visibility()
        self.grab_set()                # no se puede tocar la principal hasta cerrar esta
        self.focus_set()


class Formulario(Dialogo):
    """
    La hija crea sus campos, los rellena y llama a seguir_cambios(). Desde ahí, cada
    cambio se apunta como una "foto" del formulario: un diccionario {campo: valor}.
    """

    UNIR = 1.0     # segundos: lo que se escribe seguido en un campo es un solo paso

    def __init__(self, padre, titulo, redimensionable=False):
        self.variables = {}      # {nombre del campo: variable de Tkinter}
        self.editor = None       # EditorMaterial, si el formulario tiene
        self.atras, self.adelante = [], []
        self.foto = None
        self.pendiente = None    # aviso de after_idle que todavía no se ha ejecutado
        self.ultimo_cambio = (None, 0.0)
        super().__init__(padre, titulo, redimensionable)

    def _crear_flechas(self, padre):
        return Flechas(padre, self.deshacer, self.rehacer)

    def botones_guardar(self, texto="Guardar"):
        """Pone Cancelar y Guardar abajo a la derecha. La hija define guardar()."""
        barra = ttk.Frame(self.cuerpo)
        barra.pack(side="bottom", fill="x", pady=(12, 0))
        ttk.Button(barra, text=texto, style="Principal.TButton", command=self.guardar).pack(side="right")
        ttk.Button(barra, text="Cancelar", command=self.destroy).pack(side="right", padx=8)

    def guardar(self):
        raise NotImplementedError("Cada formulario tiene su propio guardar()")

    # ---------------- Deshacer y rehacer ----------------
    def hacer_foto(self):
        foto = {nombre: variable.get() for nombre, variable in self.variables.items()}
        if self.editor:
            foto["material"] = [dict(m) for m in self.editor.lista]
        return foto

    def poner_foto(self, foto):
        for nombre, variable in self.variables.items():
            if variable.get() != foto[nombre]:
                variable.set(foto[nombre])
        if self.editor:
            self.editor.cargar(foto["material"])

    def seguir_cambios(self, variables, editor=None):
        self.variables, self.editor = variables, editor
        self.foto = self.hacer_foto()
        for variable in variables.values():
            variable.trace_add("write", self.anotar)

    def anotar(self, *args):
        """
        Ha cambiado algo. No se apunta en el momento, sino cuando Tkinter termina lo que
        está haciendo (after_idle): elegir una práctica cambia el nombre Y el material, y
        tiene que contar como un solo paso.
        """
        if self.pendiente is None and self.foto is not None:
            self.pendiente = self.after_idle(self._apuntar)

    def _apuntar(self):
        self.pendiente = None
        nueva = self.hacer_foto()
        campos = [c for c in nueva if nueva[c] != self.foto[c]]
        if not campos:
            return
        ahora = time.monotonic()
        seguido = (campos == self.ultimo_cambio[0] and ahora - self.ultimo_cambio[1] < self.UNIR
                   and campos != ["material"])
        if not (seguido and self.atras):
            self.atras.append(self.foto)
        self.adelante.clear()      # la misma lista, no una nueva: _cambiar_foto la está usando
        self.foto = nueva
        self.ultimo_cambio = (campos, ahora)
        self.flechas.activar(True, False)

    def deshacer(self):
        self._cambiar_foto(self.atras, self.adelante)

    def rehacer(self):
        self._cambiar_foto(self.adelante, self.atras)

    def _cambiar_foto(self, origen, destino):
        if self.editor:
            self.editor.terminar()
        if self.pendiente:               # lo último escrito aún no se había apuntado
            self.after_cancel(self.pendiente)
            self._apuntar()
        if not origen:
            return
        destino.append(self.foto)
        self.foto = origen.pop()
        self.poner_foto(self.foto)       # esto llama a anotar(), pero no hay diferencias
        self.ultimo_cambio = (None, 0.0)
        self.flechas.activar(bool(self.atras), bool(self.adelante))

    def destroy(self):
        if self.pendiente:
            self.after_cancel(self.pendiente)
            self.pendiente = None
        super().destroy()
