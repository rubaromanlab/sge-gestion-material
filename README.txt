Control de material de prácticas del CES

Programa para organizar las sesiones de prácticas y saber si hay material y espacio libre para cada una. Funciona en tu ordenador, sin internet.

Para la instalación, solo debes de elegir tu opción y seguir los pasos en orden:

- Opción A: ya tienes Python instalado.
- Opción B: no tienes Python, o no sabes qué es.

¿No sabes si lo tienes? Sigue la opción B: si ya lo tenías, no pasa nada.

Estos pasos son para Windows. Si tienes un Mac, ve al apartado «En Mac».



Opción A. Ya tengo Python

Necesitas la versión 3.11 o una posterior.


Paso 1. Descomprimir el programa

1. Haz clic derecho en el ZIP y elige Extraer todo. Después pulsa Extraer.
2. Entra en la carpeta que se ha creado, hasta que veas juntos los archivos main.py, requirements.txt y LEEME.md. Windows puede enseñarlos sin el final: main, requirements y LEEME.

Esa es la carpeta del programa. No saques nada de ella.


Paso 2. Instalar las librerías

Las librerías son piezas que usa el programa para hacer los gráficos, el Excel y el PDF.

1. Dentro de la carpeta del programa, haz clic arriba, en la barra donde sale la ruta de la carpeta.
2. Borra lo que pone, escribe cmd y pulsa Intro. Se abre una ventana negra: es la terminal.
3. Copia esta línea, pégala en la ventana negra y pulsa Intro: python -m pip install -r requirements.txt
4. Espera a que termine. Puede tardar unos minutos. Ha ido bien si entre las últimas líneas sale Successfully installed o Requirement already satisfied.
5. Cierra la ventana negra.


Paso 3. Abrir el programa

Haz doble clic en main.py, el que está al lado de este LEEME.

Se abre también una ventana negra. No la cierres: si la cierras, se cierra el programa.

Los demás días solo tienes que hacer este paso.





Opción B. No tengo Python: empiezo desde cero


Paso 1. Instalar Python

Python es el programa que hace funcionar a este. Es gratis.

1. Entra en https://www.python.org/downloads/ y pulsa el botón de descarga.
2. Abre el archivo que se ha descargado.
3. Si ves una casilla que dice Add python.exe to PATH, márcala.
4. Pulsa Install (o Instalar) y espera a que termine. Si te hace alguna pregunta, acepta lo que propone.


Paso 2. Descomprimir el programa

1. Haz clic derecho en el ZIP y elige Extraer todo. Después pulsa Extraer.
2. Entra en la carpeta que se ha creado, hasta que veas juntos los archivos main.py, requirements.txt y LEEME.md. Windows puede enseñarlos sin el final: main, requirements y LEEME.

Esa es la carpeta del programa. No saques nada de ella.


Paso 3. Instalar las librerías

Las librerías son piezas que usa el programa para hacer los gráficos, el Excel y el PDF.

1. Dentro de la carpeta del programa, haz clic arriba, en la barra donde sale la ruta de la carpeta.
2. Borra lo que pone, escribe cmd y pulsa Intro. Se abre una ventana negra: es la terminal.
3. Copia esta línea, pégala en la ventana negra y pulsa Intro: python -m pip install -r requirements.txt
4. Espera a que termine. Puede tardar unos minutos. Ha ido bien si entre las últimas líneas sale Successfully installed o Requirement already satisfied.
5. Cierra la ventana negra.



Paso 4. Abrir el programa

Haz doble clic en main.py, el que está al lado de este LEEME.

Se abre también una ventana negra. No la cierres: si la cierras, se cierra el programa.

Los demás días solo tienes que hacer este paso.




En Mac

1. Instala Python desde https://www.python.org/downloads/ y descomprime el ZIP.
2. Abre la aplicación Terminal, escribe cd y un espacio, arrastra dentro la carpeta del programa y pulsa Intro.
3. Solo la primera vez: python3 -m pip install -r requirements.txt
4. Para abrirlo: python3 main.py




Si algo no funciona

- «No such file or directory: requirements.txt» o «can’t open file main.py». La ventana negra está abierta en otra carpeta. Ciérrala, entra en la carpeta donde se ven main.py y requirements.txt, y repite desde ahí el paso «Instalar las librerías».
- «python no se reconoce como un comando», o se abre la tienda de Microsoft. Python no está instalado o Windows no lo encuentra. Haz el paso 1 de la opción B, cierra la ventana negra y abre otra. Si sigue igual, escribe py en lugar de python.
- El doble clic no abre el programa, se abre otro distinto o la ventana negra desaparece. En la carpeta del programa, haz clic en la barra de arriba, escribe cmd y pulsa Intro. En la ventana negra escribe python main.py y pulsa Intro. Si no se abre, ahí verás el error.
- «No module named ...». Faltan las librerías: repite el paso «Instalar las librerías».


Tus datos

- La primera vez salen sesiones de ejemplo, del 1 al 11 de diciembre de 2026.
- Tus cambios se guardan solos en base de datos/datos/stock.db, dentro de la carpeta del programa.
- Copia de seguridad: con el programa cerrado, copia la carpeta datos a otro sitio.
- Pasar a una versión nueva: antes de abrir la nueva, copia la carpeta datos de la antigua dentro de base de datos en la nueva.
- Volver a los datos de ejemplo: menú Archivo → Restaurar los datos de ejemplo. Se borra lo que hayas metido tú.
- Desinstalar: borra la carpeta del programa. Con ella se borran también tus datos.
