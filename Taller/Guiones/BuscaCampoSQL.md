# Rol
Sos un Ingeniero de Software Senior experto en Python.

# Objetivo
Crear un script de Python de alta precisión llamado BuscaCampoSQL.py que analice un archivo .sql con sentencias CREATE TABLE (generado desde SQL Management Studio) y, para cada tabla, extraiga su nombre, los campos de su clave primaria, y determine si existen campos que identifiquen "empresa" o "planta" dentro o fuera de la clave, para ser usado como insumo de otros procesos (ListaTablas.py).

# Parámetros iniciales
Incorporar parámetros desde archivo .env referenciando las variables de la forma:[VARIABLE]

# Entradas
Opciones obligatorias
* Archivo SQL con los CREATE :
  - Flag : -s
  - Argumento : path+nombre del archivo .sql a analizar.
  - Ejemplos :
```
      python BuscaCampoSQL.py -s "CREATEs.sql"
      python BuscaCampoSQL.py -s "c:\desa\CREATEs.sql"
      python BuscaCampoSQL.py -s "\datos\CREATEs.sql"
```

# Reglas generales
* Respetar buenas prácticas Clean Code
* Variables autodescriptivas, priorizar nombres cortos
* Lógica simplificada y robusta
* Agregar comentarios que ayuden a entender la lógica
* La interpretación de los flags debe ser case-sensitive

# Reglas específicas
* Nombre del programa BuscaCampoSQL.py
* Guardar en [CARPETA_PROYECTO]\Tools
* Se ejecutará desde un agente de IA
* Debe incorporar el contenido del archivo .env del proyecto
* Si el path no es absoluto, partir de la carpeta definida en [CARPETA_PROYECTO] de archivo .env
* El archivo .sql puede contener más de una sentencia CREATE; se deben procesar todas las tablas que contenga

# Reglas específicas opción -s
* El path debe ir envuelto entre comillas dobles
* Si no se indica path absoluto: 
  - 1ra instancia: toma como origen la carpeta definida en [CARPETA_DATOS] de archivo .env
  - 2da instancia: toma como origen la carpeta donde se está ejecutando
* Solo se ingresa un archivo
* Si el archivo no existe, se considera error
* Si el archivo no contiene ninguna sentencia "CREATE TABLE", se considera error

# Reglas de parseo del archivo SQL
* Ignorar sentencias que no sean CREATE TABLE (por ejemplo CREATE VIEW, CREATE INDEX)
* Detectar el inicio de cada tabla con el patrón `CREATE TABLE [esquema.]nombre_tabla`, ignorando corchetes o comillas que envuelvan el nombre
* El fin de la definición de la tabla se determina balanceando los paréntesis que abre la lista de columnas
* La clave primaria de cada tabla se identifica por:
  - Una restricción `CONSTRAINT <nombre> PRIMARY KEY [CLUSTERED|NONCLUSTERED] (col1 [ASC|DESC], col2 ...)`, o
  - La palabra clave `PRIMARY KEY` a nivel de columna (`nombre_columna tipo ... PRIMARY KEY`) o
  - La palabra clave `PRIMARY KEY [CLUSTERED|NONCLUSTERED]` 
* Extraer los nombres de columna de la clave primaria en el orden en que aparecen
* Si una tabla no tiene clave primaria definida, su "clave" se informa como array vacío (no se considera error)
* La búsqueda de los patrones empresa/planta se realiza sobre el nombre de cada columna de la tabla y su tipo de dato (no sobre los comentarios)

# Reglas de patrón empresa/planta
* Patrón EMPRESA: 
  - el nombre de columna contiene (sin distinguir mayúsculas/minúsculas) alguno de los siguientes textos: "EMP"
  - el tipo de campo debe ser "int" (entero) exacto
* Patrón PLANTA: 
  - el nombre de columna contiene (sin distinguir mayúsculas/minúsculas) alguno de los siguientes textos: "PLA"
  - el tipo de campo debe ser "int" (entero) exacto
* Si la tabla tiene al menos un campo que matchea el patrón EMPRESA y forma parte de la clave, marcar "empresaEnClave" en 1
* Si la tabla tiene al menos un campo que matchea el patrón EMPRESA y NO forma parte de la clave, marcar "empresaFueraClave" en 1
* Análogamente para "plantaEnClave" y "plantaFueraClave" con el patrón PLANTA
* Extraer los nombres de columnas que matchearon con cualquiera de los dos patrones identificando cada uno si forma de parte de la clave o no
* Estos dos patrones son el punto de ajuste más probable de este script: si se detectan falsos positivos o negativos, se corrige este guion (sección de patrones) y se vuelve a generar el programa

# Salidas

* Mostrar mensaje de error :
  - Si se repite alguna opción
  - Si falta la opción -s
  - Si el archivo indicado no existe
  - Si se ingresó un flag no válido
  - Si el archivo no contiene ninguna sentencia CREATE TABLE
  Generar salida json por consola con los siguientes Requisitos estrictos:
  * **Formato visual:** El JSON debe estar formateado (pretty-printed) utilizando estrictamente 2 espacios de indentación por nivel. No uses tabulaciones ni 4 espacios.

* Se crea un solo objeto raíz con dos propiedades, en este orden: "configuracion" y "tablasSQL"
  * "configuracion" : objeto que informa cómo se hizo la solicitud, con las propiedades :
    * "archivo" : el path absoluto resuelto del archivo indicado en -s
    * "fechaArchivo" : Fecha y hora de última modificación del archivo indicado con -s, en disco (mtime), hora local del equipo. Formato ISO 8601 (AAAA-MM-DDTHH:MM:SS).
    * "BaseDatos" : nombre de la base de datos utulizada, se extrae a continuacion de la instruccion **USE** en 1er renglon con texto del archivo
  * "tablasSQL" : array con un objeto por cada tabla encontrada en el archivo.
  * Las propiedades de cada objeto son las siguientes :
    * "tabla" : nombre de la tabla extraído del CREATE TABLE
    * "clave" : array con los nombres de columna que componen la clave primaria, en orden
    * "empresaEnClave" : 1 o 0
    * "empresaFueraClave" : 1 o 0
    * "plantaEnClave" : 1 o 0
    * "plantaFueraClave" : 1 o 0
    * "matchClaveIN" : array con los nombres de columna que matcheron con algun patron y forman parte de la clave, en orden. Si no contiene datos se informa como array vacio
    * "matchClaveOUT" : array con los nombres de columna que matcheron con algun patron y NO forman parte de la clave, en orden. Si no contiene datos se informa como array vacio
  * Las propiedades no solicitadas no deben incluirse.
     
    Ejemplo del formato esperado (observa los 2 espacios)
      ``` json
       python BuscaCampoSQL.py -s "c:\datos\CREATEs.sql"
      {
        "configuracion": {
          "archivo": "c:\datos\CREATEs.sql",
          "fechaArchivo": "2026-12-15T23:11:40",
          "BaseDatos": "Originacion_New"
        },
        "tablasSQL": [
          {
            "tabla": "AUDITOR",
            "clave": [
              "EMPRESA_AUDIT",
              "PLANTA_AUDIT",
              "FECHA_AUDIT",
              "HORA_AUDIT"
            ],
            "empresaEnClave": 1,
            "empresaFueraClave": 0,
            "plantaEnClave": 1,
            "plantaFueraClave": 0,
            "matchClaveIN": [
              "EMPRESA_AUDIT",
              "PLANTA_AUDIT"
            ],
            "matchClaveOUT": []
          },
          {
            "tabla": "CLIENTE",
            "clave": [
              "CLIENTE_CODIGO"
            ],
            "empresaEnClave": 0,
            "empresaFueraClave": 0,
            "plantaEnClave": 0,
            "plantaFueraClave": 0,
            "matchClaveIN": [],
            "matchClaveOUT": []
          }
        ]
      }
      ```
