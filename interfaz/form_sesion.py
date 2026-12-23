"""
form_sesion.py
--------------
Ventana para crear o editar una sesión (una práctica con fecha).

  1. La práctica se puede elegir (el material se rellena solo), escribir con un nombre
     nuevo o dejar vacía (se llamará Profesor-Espacio-Fecha). Ver practicas.py.
  2. Al cambiar fecha, hora, espacio o material se recalcula lo que queda libre y se
     actualizan los avisos. Si aún no hay fecha y hora, se compara con el total del CES.
  3. Si falta algo AVISA pero no bloquea: se guarda como "pendiente" para
     decidirlo en la reunión.
"""

import sqlite3
import tkinter as tk
from tkinter import messagebox, ttk

from bd.conexion import normalizar
from bd.repositorios import ESTADOS_SESION
from interfaz.datos import sincronizar_material
from interfaz.dialogo import Formulario
from interfaz.editor_material import EditorMaterial
from interfaz.franja import NEUTRO, FranjaAviso
from interfaz.practicas import (LARGO_NOMBRE, crear_practica, es_automatica, limpiar_automaticas,
                                nombre_automatico, nombre_plantilla)
from interfaz.utilidades import (COLORES, comprobar_texto, explicar_disponibilidad,
                                 explicar_error_bd, hora_valida, iso_a_texto,
                                 texto_a_iso)


class FormSesion(Formulario):

    def __init__(self, padre, datos, al_guardar, id_sesion=None, fecha=None):
        """
        al_guardar: función que se llama al guardar, con un texto y la fecha de la sesión
        id_sesion:  None = sesión nueva; un número = editar esa sesión
        fecha:      fecha que se propone en una sesión nueva ('AAAA-MM-DD')
        """
        super().__init__(padre, "Nueva sesión" if id_sesion is None else f"Editar sesión nº {id_sesion}",
                         redimensionable=True)
        self.datos = datos
        self.al_guardar = al_guardar
        self.id_sesion = id_sesion

        # Los desplegables enseñan un texto, pero la base de datos quiere el id
        self.plantillas = {nombre_plantilla(p): p["id_plantilla_P"]
                           for p in datos.plantillas.listar(orden="codigo_plantilla_P")
                           if not es_automatica(p)}
        self.espacios = {e["nombre_espacio"]: e["id_espacio"]
                         for e in datos.espacios.listar(orden="nombre_espacio")}
        self.grupos = {f"{g['codigo_grupo']} ({g['turno']})": g["id_grupo"]
                       for g in datos.grupos.listar(orden="codigo_grupo")}

        self.plantilla_copiada = None    # id de la última plantilla copiada en la lista
        self.material_copiado = {}       # lo que se copió, para saber si se ha tocado a mano
        self.preguntando = False         # True mientras está abierta la pregunta de cambiar material
        self.automatica = None           # si la sesión que se edita no tenía práctica: su nombre e id

        self._crear_campos()
        self.botones_guardar("Guardar sesión")
        self._crear_material()
        if id_sesion is None:
            self.var_fecha.set(iso_a_texto(fecha) if fecha else "")
        else:
            self._cargar(datos.sesiones.obtener(id_sesion))
        self._activar_avisos()
        self.comprobar()
        self.seguir_cambios({"practica": self.var_plantilla, "fecha": self.var_fecha, "inicio": self.var_inicio,
                             "fin": self.var_fin, "espacio": self.var_espacio, "grupo": self.var_grupo,
                             "profesor": self.var_profesor, "estado": self.var_estado}, self.editor)
        self.mostrar()

    # ---------------- Widgets ----------------
    def _apartado(self, titulo, **colocar):
        """Un recuadro con título. La ventana tiene tres, en el orden en que se rellena."""
        marco = ttk.LabelFrame(self.cuerpo, text=titulo, padding=(12, 4, 12, 6))
        marco.pack(fill="both", pady=(0, 8), **colocar)
        return marco

    def _crear_campos(self):
        self.var_plantilla = tk.StringVar()
        self.var_fecha = tk.StringVar()
        self.var_inicio = tk.StringVar()
        self.var_fin = tk.StringVar()
        self.var_espacio = tk.StringVar()
        self.var_grupo = tk.StringVar()
        self.var_profesor = tk.StringVar()
        self.var_estado = tk.StringVar(value="borrador")
        marco = self._apartado("1. Datos de la sesión")

        def linea():
            fila = ttk.Frame(marco)
            fila.pack(fill="x", pady=(0, 4))
            return fila

        def campo(fila, texto, clase, variable, ancho, **opciones):
            """Un campo con su nombre encima."""
            hueco = ttk.Frame(fila)
            hueco.pack(side="left", padx=(0, 18))
            ttk.Label(hueco, text=texto).pack(anchor="w")
            widget = clase(hueco, textvariable=variable, width=ancho, **opciones)
            widget.pack(anchor="w")
            return widget

        # La práctica lleva el nombre al lado, y no encima, para dejar sitio a la ayuda
        primera = linea()
        ttk.Label(primera, text="Práctica").pack(side="left", padx=(0, 10))
        practica = ttk.Combobox(primera, textvariable=self.var_plantilla, values=list(self.plantillas))
        practica.pack(side="left", fill="x", expand=True)
        practica.bind("<<ComboboxSelected>>", self._rellenar_material)
        practica.bind("<FocusOut>", self._rellenar_material)   # por si se escribe el nombre de una que existe
        ttk.Label(linea(), style="Suave.TLabel",
                  text="Escribe una práctica o elige una de la lista. En caso de no hacerlo, "
                       "el sistema generará un nombre predeterminado.").pack(anchor="w")

        segunda = linea()
        campo(segunda, "Fecha (dd/mm/aaaa)", ttk.Entry, self.var_fecha, 14)
        campo(segunda, "Desde (HH:MM)", ttk.Entry, self.var_inicio, 10)
        campo(segunda, "Hasta (HH:MM)", ttk.Entry, self.var_fin, 10)
        campo(segunda, "Espacio", ttk.Combobox, self.var_espacio, 22, values=list(self.espacios), state="readonly")

        tercera = linea()
        campo(tercera, "Profesor", ttk.Entry, self.var_profesor, 40)
        campo(tercera, "Grupo", ttk.Combobox, self.var_grupo, 22, values=list(self.grupos), state="readonly")
        campo(tercera, "Estado", ttk.Combobox, self.var_estado, 13, values=ESTADOS_SESION, state="readonly")

    def _crear_material(self):
        # Los avisos se colocan antes, abajo del todo: si la ventana es pequeña, encoge la
        # tabla de material y no desaparecen.
        self.franja = FranjaAviso(self._apartado("3. Avisos", side="bottom"), altura=4)
        self.franja.pack(fill="x")
        self.editor = EditorMaterial(self._apartado("2. Material que necesita", expand=True),
                                     self.datos, al_cambiar=self._material_cambiado)
        self.editor.pack(fill="both", expand=True)

    def _material_cambiado(self):
        self.comprobar()
        if not self.editor.campo:     # mientras se escribe una cantidad aún no es un paso
            self.anotar()

    # ---------------- Deshacer: además de los campos, de dónde salió el material ----------------
    def hacer_foto(self):
        return {**super().hacer_foto(), "copiado": (self.plantilla_copiada, self.material_copiado)}

    def poner_foto(self, foto):
        self.plantilla_copiada, self.material_copiado = foto["copiado"]
        super().poner_foto(foto)
        self.comprobar()

    def _apuntar(self):
        if self.preguntando:       # aún no se sabe si se cambia el material
            self.pendiente = None
            return
        super()._apuntar()

    def _activar_avisos(self):
        """Cada vez que cambia uno de estos campos, se vuelve a comprobar."""
        for variable in (self.var_fecha, self.var_inicio, self.var_fin, self.var_espacio, self.var_estado):
            variable.trace_add("write", self.comprobar)

    @staticmethod
    def _texto_de(diccionario, id_buscado):
        """Lo contrario de diccionario[texto]: el texto que corresponde a un id."""
        for texto, id_ in diccionario.items():
            if id_ == id_buscado:
                return texto
        return ""

    def _cargar(self, sesion):
        self.var_plantilla.set(nombre_plantilla(sesion))
        if es_automatica(sesion):
            self.automatica = {"nombre": nombre_plantilla(sesion), "id": sesion["id_plantilla_P"]}
        self.var_fecha.set(iso_a_texto(sesion["fecha_sesion"]))
        self.var_inicio.set(sesion["hora_inicio_sesion"])
        self.var_fin.set(sesion["hora_fin_sesion"])
        self.var_espacio.set(self._texto_de(self.espacios, sesion["id_espacio"]))
        self.var_grupo.set(self._texto_de(self.grupos, sesion["id_grupo"]))
        self.var_profesor.set(sesion["profesor"])
        self.var_estado.set(sesion["estado"])
        self.editor.cargar(self.datos.sesiones.material(self.id_sesion))
        # Se compara con la plantilla para avisar si esta sesión tenía cambios a mano.
        # num_equipos ya no se usa, pero puede haber sesiones antiguas con más de uno.
        self.plantilla_copiada = sesion["id_plantilla_P"]
        self.material_copiado = {
            m["id_material"]: m["cantidad"] * sesion["num_equipos"]
            for m in self.datos.plantillas.material(self.plantilla_copiada)}

    # ---------------- Práctica ----------------
    def _id_practica(self):
        """Id de la práctica escrita si ya existe (sin mirar tildes ni mayúsculas), o None."""
        escrito = normalizar(self.var_plantilla.get().strip())
        for texto, id_plantilla in self.plantillas.items():
            # También vale escribir solo el código: "IS 01"
            if escrito in (normalizar(texto), normalizar(texto.split(" · ")[0])):
                return id_plantilla
        return None

    def _sin_practica(self):
        """True si se ha dejado vacía, o si sigue con el nombre automático que ya tenía."""
        escrito = self.var_plantilla.get().strip()
        return not escrito or (self.automatica is not None and escrito == self.automatica["nombre"])

    @staticmethod
    def _cantidades(lista):
        return {m["id_material"]: m["cantidad"] for m in lista}

    def _rellenar_material(self, evento=None):
        """Si la práctica elegida existe y es otra, se copia su material."""
        id_plantilla = self._id_practica()
        if self.preguntando or id_plantilla is None or id_plantilla == self.plantilla_copiada:
            return
        # ¿Se ha tocado la lista a mano? Entonces se pregunta antes de perder los cambios
        if self._cantidades(self.editor.lista) != self.material_copiado:
            # Al abrirse la pregunta, el campo pierde el foco y se vuelve a llamar a este
            # método: con "preguntando" no se pregunta dos veces.
            self.preguntando = True
            cambiar = messagebox.askyesno(
                "Material de la práctica",
                "Ya tienes material elegido. ¿Quieres cambiarlo por el de esta práctica?\n\n"
                "Si dices que no, se queda el que has puesto tú.", parent=self)
            self.preguntando = False
            self.anotar()
            if not cambiar:
                self.plantilla_copiada = id_plantilla    # para no volver a preguntar
                self.material_copiado = {}
                return
        self.plantilla_copiada = id_plantilla
        self.editor.cargar(self.datos.plantillas.material(id_plantilla))
        self.material_copiado = self._cantidades(self.editor.lista)
        self._material_cambiado()

    # ---------------- Comprobar y guardar ----------------
    def _franja_horaria(self):
        """(fecha ISO, inicio, fin) si los tres campos están bien, o None."""
        # zfill pone el cero que falta: vale escribir 9:30 en vez de 09:30
        inicio, fin = self.var_inicio.get().strip().zfill(5), self.var_fin.get().strip().zfill(5)
        try:
            fecha = texto_a_iso(self.var_fecha.get())
        except ValueError:
            return None
        if not (hora_valida(inicio) and hora_valida(fin) and inicio < fin):
            return None
        return fecha, inicio, fin

    def comprobar(self, *args):
        """Recalcula las unidades libres y el semáforo. Devuelve (color, líneas) o None."""
        horario = self._franja_horaria()
        if horario is None:
            self._comprobar_sin_horario()
            return None

        disp = self.datos.disponibilidad
        libres = {f["id_material"]: f["libres"] for f in disp.libres(*horario, self.id_sesion)}

        if self.var_estado.get() == "cancelada":
            resultado = {"semaforo": "cancelada"}
            colores = {}
        else:
            resultado = disp.comprobar(*horario, self.espacios.get(self.var_espacio.get()),
                                       self._cantidades(self.editor.lista), self.id_sesion)
            colores = {f["id_material"]: "rojo" for f in resultado["faltas"]}
            colores.update({f["id_material"]: "ambar" for f in resultado["al_limite"]})
        self.editor.poner_libres(libres, colores)
        lineas = explicar_disponibilidad(self.datos, resultado)
        color = COLORES[resultado["semaforo"]]
        if resultado["semaforo"] == "verde" and not self.var_espacio.get():
            lineas = ["Hay material para todo. Falta elegir el espacio para ver si está libre."]
        if resultado["semaforo"] != "cancelada":
            self.franja.poner(self._aviso_del_ultimo(libres, "a esa hora") + lineas, color)
        else:
            self.franja.poner(lineas, color)
        return resultado["semaforo"], lineas

    def _comprobar_sin_horario(self):
        """Sin fecha y hora no se sabe qué está libre, pero sí si se pide más de lo que hay."""
        totales = {m["id_material"]: m["stock_total"] - m["en_reparacion"]
                   for m in self.editor.catalogo if not m["es_consumible"]}
        faltas = [m for m in self.editor.lista
                  if m["cantidad"] > totales.get(m["id_material"], m["cantidad"])]
        self.editor.poner_libres(totales, {m["id_material"]: "rojo" for m in faltas}, con_horario=False)
        lineas = self._aviso_del_ultimo(totales, "en total")
        if faltas:
            lineas.append("Falta:")
            lineas += [f"  • {m['nombre_material']}: pide {m['cantidad']} y hay {totales[m['id_material']]}"
                       for m in faltas]
        lineas.append("Pon bien la fecha y las horas (por ejemplo, 09:30) para ver si está libre ese día.")
        self.franja.poner(lineas, COLORES["rojo"] if faltas else NEUTRO)

    def _aviso_del_ultimo(self, unidades, palabra):
        """La primera línea de los avisos: si está disponible el último material tocado."""
        m = self.editor.ultimo
        if m is None:
            return []
        nombre, hay = m["nombre_material"], unidades.get(m["id_material"])
        if m not in self.editor.lista:
            return [f"{nombre}: quitado de la lista."]
        if hay is None:
            return [f"{nombre}: es un consumible, no se controla cuánto queda."]
        disponible = "DISPONIBLE" if m["cantidad"] <= hay else "NO DISPONIBLE"
        return [f"{nombre}: {disponible}. Pides {m['cantidad']} y hay {max(hay, 0)} {palabra}."]

    def _errores(self):
        errores = []
        if self._id_practica() is None and not self._sin_practica():
            comprobar_texto(self.var_plantilla.get().strip(), "Práctica", LARGO_NOMBRE, errores)
        if self._franja_horaria() is None:
            errores.append("Revisa la fecha (04/12/2026) y las horas (09:30). "
                           "El fin tiene que ser después del inicio.")
        if not self.var_espacio.get():
            errores.append("Elige un espacio.")
        if not self.var_grupo.get():
            errores.append("Elige un grupo.")
        comprobar_texto(self.var_profesor.get().strip(), "Profesor", 150, errores)
        return errores

    def guardar(self):
        self.editor.terminar()
        self._rellenar_material()   # por si se ha escrito la práctica y no se ha salido del campo
        errores = self._errores()
        if errores:
            messagebox.showwarning("Revisa los datos", "\n".join(errores), parent=self)
            return
        color, lineas = self.comprobar()
        if color == "rojo":
            if not messagebox.askokcancel(
                    "Hay conflictos",
                    "\n".join(lineas) + "\n\nSe guardará como «pendiente» para decidirlo en la reunión.",
                    parent=self):
                return
            self.var_estado.set("pendiente")

        fecha, inicio, fin = self._franja_horaria()
        sesion = {
            "fecha_sesion": fecha, "hora_inicio_sesion": inicio, "hora_fin_sesion": fin,
            "profesor": self.var_profesor.get().strip(), "estado": self.var_estado.get(),
            "id_espacio": self.espacios[self.var_espacio.get()],
            "id_grupo": self.grupos[self.var_grupo.get()],
        }
        practica_creada = None
        try:
            id_practica = self._id_practica()
            if id_practica is None:
                id_practica, practica_creada = self._preparar_practica(sesion["profesor"])
            if self.id_sesion is None:
                self.id_sesion = self.datos.sesiones.crear({**sesion, "id_plantilla_P": id_practica})
            else:
                # Solo si cambia la práctica: las sesiones antiguas conservan sus equipos
                if id_practica != self.datos.sesiones.obtener(self.id_sesion)["id_plantilla_P"]:
                    sesion.update({"id_plantilla_P": id_practica, "num_equipos": 1})
                self.datos.sesiones.actualizar(self.id_sesion, sesion)
            # crear() y actualizar() copian la plantilla; después se guarda la lista tal
            # y como se ve en la ventana, con los cambios hechos a mano
            sincronizar_material(self.datos.sesiones, self.id_sesion, self.editor.lista)
        except sqlite3.IntegrityError as error:
            if practica_creada:
                self.datos.plantillas.borrar(practica_creada)    # que no quede suelta
            messagebox.showerror("No se ha guardado", explicar_error_bd(error), parent=self)
            return
        limpiar_automaticas(self.datos)
        nombre = nombre_plantilla(self.datos.sesiones.obtener(self.id_sesion))
        self.destroy()
        self.al_guardar("guardar la sesión " + nombre, fecha)

    def _preparar_practica(self, profesor):
        """
        La práctica escrita no existe: hay que crearla.
        Devuelve (id, id si se acaba de crear o None).
        """
        if not self._sin_practica():
            nombre = self.var_plantilla.get().strip()
            nueva = crear_practica(self.datos, nombre, self.editor.lista, automatica=False)
            return nueva, nueva

        fecha_texto = iso_a_texto(self._franja_horaria()[0])
        id_propia = self.automatica["id"] if self.automatica else None
        nombre = nombre_automatico(self.datos, profesor, self.var_espacio.get(), fecha_texto, id_propia)
        if id_propia:     # ya tenía una automática: se actualiza por si ha cambiado la fecha...
            self.datos.plantillas.actualizar(id_propia, {"nombre_plantilla_P": nombre})
            sincronizar_material(self.datos.plantillas, id_propia, self.editor.lista, con_nota=True)
            return id_propia, None
        nueva = crear_practica(self.datos, nombre, self.editor.lista, automatica=True)
        return nueva, nueva
