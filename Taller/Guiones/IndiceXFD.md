# Rol
Sos un Ingeniero de Software Senior experto en Python.

# Objetivo
Crear un script de Python de alta precisión llamado IndiceXFD.py que recorra una carpeta contenedora de archivos .XFD (formato ACUCOBOL-GT), parsee cada uno y genere un índice con la información de registro, clave primaria y campos de cada archivo, para ser usado como insumo de otros procesos (ListaTablas.py).

# Parámetros iniciales
Incorporar parámetros desde archivo .env referenciando las variables de la forma:[VARIABLE]

# Entradas
Opciones obligatorias
* Carpeta contenedora de archivos XFD :
  - Flag : -d
  - Argumento : path de la carpeta a recorrer.
  - Ejemplos :
```
      python IndiceXFD.py -d "c:\desa\xfd"
      python IndiceXFD.py -d "\datos\xfd"
```

# Reglas generales
* Respetar buenas prácticas Clean Code
* Variables autodescriptivas, priorizar nombres cortos
* Lógica simplificada y robusta
* Agregar comentarios que ayuden a entender la lógica
* La interpretación de los flags debe ser case-sensitive

# Reglas específicas
* Nombre del programa IndiceXFD.py
* Guardar en [CARPETA_PROYECTO]\Tools
* Se ejecutará desde un agente de IA
* Debe incorporar el contenido del archivo .env del proyecto
* Si el path no es absoluto, partir de la carpeta definida en [CARPETA_PROYECTO] de archivo .env
* Procesar únicamente archivos con extensión .xfd dentro de la carpeta indicada (no recursivo en subcarpetas)

# Reglas específicas opción -d
* El path debe ir envuelto entre comillas dobles
* Si no se indica path absoluto: 
  - 1ra instancia: toma como origen la carpeta definida en [CARPETA_DATOS] de archivo .env
  - 2da instancia: toma como origen la carpeta donde se está ejecutando
* Si la carpeta no existe, o no contiene archivos .xfd, se considera error

# Reglas de parseo archivo XFD
* Formato ACUCOBOL-GT, dividido en secciones identificadas por líneas que comienzan con "# [" (Identification Section, Key Section, Condition Section, Field Section)
* Ignorar las líneas comentadas (las que comienzan con "#" en columna 1)
* **Identification Section**: primera línea de datos con formato `XFD,<n>,<archivo>,<tablaSQL>,<n>`. Extraer el 3er campo como nombre de archivo nativo (ej. "AR-AUDITOR")
* **Identification Section**: primera línea de datos con formato `XFD,<n>,<archivo>,<tablaSQL>,<n>`. Extraer el 4to campo como nombre de tabla SQL (ej. "AUDITOR")
* **Key Section**: tomar únicamente el primer bloque de índice (índice 1, primario). Dicho bloque consta de:
  - Una línea de cabecera del índice (ej. `01,0,032,0000000000`)
  - Una línea con la cantidad de campos que componen la clave
  - Tantas líneas como esa cantidad, cada una con el nombre de un campo clave, en el orden en que aparecen
* **Key Section vacía**: si la sección no contiene ninguna línea de datos (el archivo no define índice primario), el archivo no se considera inválido por este motivo. En ese caso `"clave"` y `"camposClave"` se generan como arrays vacíos `[]`

* **Field Section**: a partir de la línea de cabecera de conteo, cada línea de datos tiene el formato `offset,longitud,tipo,longitud2,signo,dec,redef,nivel,nombre_campo`. Para la primer aparición de `<nivel> = 01`, extraer `<nombre_campo>` como nombre de `<registro>` (ej. "AR-AUDITOR-REC"). Extraer de cada línea: nombre de campo, offset y longitud
* Si el archivo no respeta esta estructura mínima (falta alguna sección), se considera inválido y se reporta como error para ese archivo, sin interrumpir el procesamiento del resto de la carpeta

# Salidas

* Mostrar mensaje de error :
  - Si se repite alguna opción
  - Si falta la opción -d
  - Si la carpeta indicada no existe
  - Si se ingresó un flag no válido
  - Si la carpeta no contiene archivos .xfd
  Generar salida json por consola con los siguientes Requisitos estrictos:
  * **Formato visual:** El JSON debe estar formateado (pretty-printed) utilizando estrictamente 2 espacios de indentación por nivel. No uses tabulaciones ni 4 espacios.
  * Se crea un solo objeto raíz con dos propiedades, en este orden: "configuracion" y "archivosXFD"
  * "configuracion" : objeto que informa cómo se hizo la solicitud, con las propiedades :
    * "carpetaXFD" : el path absoluto resuelto de la carpeta indicada en -d
    * "FechaGeneracion" : Fecha y hora del dia en que fue generado el json. Formato ISO 8601 (AAAA-MM-DDTHH:MM:SS).
  * "archivosXFD" : array con un objeto por cada archivo .xfd procesado correctamente.
  * Las propiedades no solicitadas no deben incluirse.
  * Las propiedades de cada objeto son las siguientes :
    * "archivoXFD" : nombre del archivo .xfd procesado
    * "fechaArchivo" : Fecha y hora de última modificación del archivo .XFD en disco (mtime), hora local del equipo. Formato ISO 8601 (AAAA-MM-DDTHH:MM:SS).
    * "archivo" : nombre de archivo nativo extraído de la Identification Section
    * "tablaSQL" : nombre de la tabla SQL extraído de la Identification Section
    * "registro" : nombre del registro extraido de la Field Section
    * "clave" : array con los nombres de campo que componen el índice primario, en orden
    * "camposClave" : array con la lista de campos que conforman la clave, cada uno con las propiedades :
      * "nombre" : nombre del campo (respetar mayúsculas/minúsculas segun esta en el archivo XFD)
      * "offset" : offset del campo (expresado en dato numérico)
      * "longitud" : longitud del campo (expresado en dato numérico)
  * Los archivos .xfd inválidos no se incluyen en el array de salida; se informan aparte como mensaje de error (ver arriba), sin detener el procesamiento de los demás

    Ejemplo del formato esperado (observa los 2 espacios)
      ``` json
       python IndiceXFD.py -d "c:\datos\xfd"
      [
        {
          "archivoXFD": "auditor.xfd",
          "archivo": "AR-AUDITOR",
          "tablaSQL": "AUDITOR",
          "registro": "AR-AUDITOR-REC",
          "clave": [
            "EMPRESA-AUDIT",
            "PLANTA-AUDIT",
            "FECHA-AUDIT",
            "HORA-AUDIT"
          ],
          "camposClave": [
            {
              "nombre": "EMPRESA-AUDIT",
              "offset": 0,
              "longitud": 8
            },
            {
              "nombre": "PLANTA-AUDIT",
              "offset": 8,
              "longitud": 8
            }
          ]
        }
      ]
      ```
