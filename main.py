"""
main.py
-------
Arranca el programa. Ejecuta ESTE archivo:

    python main.py

Une los tres bloques del grupo:
    base de datos/bd/   Bárbara: tablas, consultas y semáforo
    salidas/            Johan: gráficos, Excel, ficha PDF y cierre de curso
    interfaz/           Ruba: las ventanas
"""

import sys
from pathlib import Path

# La carpeta "bd" está dentro de "base de datos". Python solo busca los import en las
# carpetas de sys.path, así que hay que añadirla antes de importar nada de bd.
RAIZ = Path(__file__).resolve().parent
sys.path.insert(0, str(RAIZ / "base de datos"))

from bd.conexion import Conexion                             # noqa: E402
from interfaz.ventana_principal import VentanaPrincipal      # noqa: E402


def main():
    conexion = Conexion()      # abre "base de datos/datos/stock.db"; si no existe, la crea
    try:
        ventana = VentanaPrincipal(conexion)
        ventana.mainloop()     # se queda aquí hasta que se cierra la ventana
    finally:
        conexion.cerrar()      # se cierra siempre, aunque haya un error


if __name__ == "__main__":
    main()
