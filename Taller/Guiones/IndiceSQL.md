# Rol
Sos un Ingeniero de Software Senior experto en Python.

# Objetivo
Crear un script de Python de alta precisión llamado IndiceSQL.py que, a partir de un archivo Excel de originación y un archivo .sql con sentencias CREATE TABLE (generado desde SQL Management Studio), determine qué tablas son válidas (ver "Reglas de validación de tablas"), y para cada una de esas tablas válidas extraiga su nombre, los campos de su clave primaria, y si existen campos que identifiquen "empresa" o "planta" dentro o fuera de la clave. El resultado se escribe en el archivo fijo [CARPETA_INPUTS]\IndiceSQL.json, para ser usado como insumo de otros procesos (infoPgm.py, infoTabla.py).

# Parámetros iniciales
Incorporar parámetros desde archivo .env referenciando las variables de la forma:[VARIABLE]

# Entradas
IndiceSQL.py no recibe flags ni argumentos de línea de comandos. Todas sus entradas son rutas fijas, resueltas contra la carpeta definida en [CARPETA_DATOS] de archivo .env:
* Archivo Excel de originación : [CARPETA_DATOS]\XLS\Originacion_Integrado.xlsx
* Archivo SQL con los CREATE : [CARPETA_DATOS]\SQL\tablasSQL.sql
* Carpeta de fuentes COBOL : [CARPETA_DATOS]\Fuentes (solo se recorre si hace falta; ver "Reglas de validación de tablas")
* Carpeta de archivos XFD : [CARPETA_DATOS]\XFD (solo se recorre si hace falta; ver "Reglas de validación de tablas")
* Ejemplo de ejecución :
```
      python IndiceSQL.py
```

# Reglas generales
* Respetar buenas prácticas Clean Code
* Variables autodescriptivas, priorizar nombres cortos
* Lógica simplificada y robusta
* Agregar comentarios que ayuden a entender la lógica
* Los archivos de texto/JSON generados como insumo para otro script (ej. indiceXFD.json, cacheIdxCBL.json, cacheInfCBL.json) pueden haber sido creados por ejecución directa en consola (donde la redirección `>` de PowerShell suele generar UTF-16LE con BOM) o por un agente de IA escribiendo el archivo (normalmente UTF-8). Si en algún punto este script necesitara leer alguno de esos archivos, debe detectar el encoding real (BOM UTF-16LE/BE, UTF-8 con o sin BOM) en vez de asumir uno fijo

# Reglas específicas
* Nombre del programa IndiceSQL.py
* Guardar en [CARPETA_PROYECTO]\Tools
* Se ejecutará desde un agente de IA
* Debe incorporar el contenido del archivo .env del proyecto
* El archivo .sql puede contener más de una sentencia CREATE; se deben procesar todas las tablas que contenga
* Si no existe el archivo Excel, se considera error
* Si no existe el archivo SQL, se considera error
* Si el archivo SQL no contiene ninguna sentencia "CREATE TABLE", se considera error
* En la hoja "Integrado" del Excel, los encabezados de columna están en la 2da fila (la 1ra fila es un título combinado que se ignora)
* Si la hoja "Integrado" del Excel no contiene las columnas "NombreTabla" o "audit_fecha" (encabezados de la 2da fila), se considera error
* La carpeta de fuentes COBOL [CARPETA_DATOS]\Fuentes solo se valida y se recorre cuando es necesaria (ver "Reglas de validación de tablas"); si llega a hacer falta y no existe, o no contiene archivos .CBL/.cbl, se considera error
* La carpeta de archivos XFD [CARPETA_DATOS]\XFD solo se valida y se recorre cuando es necesaria (ver "Reglas de validación de tablas"); si llega a hacer falta y no existe, o no contiene archivos .xfd, se considera error
* Los archivos .CBL pueden no estar en UTF-8 (encoding legado tipo Windows-1252); leerlos con manejo de encoding tolerante

# Reglas de validación de tablas (Excel + CBL + XFD)
Antes de parsear el archivo SQL, se arma una lista interna de nombres de tabla considerados válidos, recorriendo la hoja "Integrado" del Excel (datos a partir de la 3ra fila, ya que la 2da son los encabezados):
* Se lee la columna "NombreTabla" como nombre de tabla y "audit_fecha" como fecha de auditoría, fila por fila
* Se considera "audit_fecha" null cuando la celda está vacía (sin valor) o cuando su valor, convertido a texto y sin distinguir mayúsculas/minúsculas, es exactamente "NULL" (tal como viene cargado en el Excel real, como texto literal en vez de celda vacía)
* Si "audit_fecha" no es null -> la tabla de esa fila es válida
* Si "audit_fecha" es null -> se busca el nombre de tabla primero en los .CBL y, si ahí no aparece, en los .XFD (ver más abajo). Si no aparece en ninguno de los dos, no es válida (se descarta)

## Búsqueda en los .CBL
* Se busca en los archivos .CBL de [CARPETA_DATOS]\Fuentes (no recursivo en subcarpetas), ignorando las líneas comentadas (columna 7 con '*' según convención COBOL de formato fijo)
* Los .CBL se recorren en orden cronológico según su fecha de última modificación en disco (mtime), de más nuevo a más viejo
* Se considera encontrada la tabla si su nombre aparece como palabra completa (sin distinguir mayúsculas/minúsculas), inmediatamente precedido (permitiendo espacios en blanco entre medio) por alguna de estas palabras clave: FROM, JOIN, UPDATE, INTO, DELETE, MERGE
* No se distingue si esa ocurrencia está dentro de SQL embebido, SQL dinámico armado con STRING, o cualquier otro contexto del archivo: alcanza con la coincidencia de texto
* Basta que la tabla aparezca una vez en un .CBL para considerarla válida; encontrada la primera coincidencia, se deja de buscar esa tabla en los .CBL (no hace falta revisar el resto de los .CBL) y se continúa con la siguiente tabla pendiente
* Por eficiencia, recorrer cada .CBL una sola vez y, en esa misma pasada, verificar todas las tablas todavía pendientes de validar (no releer el archivo por cada tabla)
* Si ninguna tabla queda pendiente de validar, no hace falta leer la carpeta Fuentes en absoluto

## Búsqueda en los .XFD (solo para las tablas que no se encontraron en ningún .CBL)
* Se busca en los archivos .xfd de [CARPETA_DATOS]\XFD (no recursivo en subcarpetas), igual que hace IndiceXFD.py
* Los .xfd se recorren en orden cronológico según su fecha de última modificación en disco (mtime), de más nuevo a más viejo
* En cada archivo .xfd, el nombre de tabla SQL está en la Identification Section, primera línea de datos con formato `XFD,<n>,<archivo>,<tablaSQL>,<n>`: se compara el 4to campo (sin distinguir mayúsculas/minúsculas) contra cada tabla pendiente
* Basta que la tabla aparezca en un .xfd para considerarla válida; encontrada la primera coincidencia, se deja de buscar esa tabla (no hace falta revisar el resto de los .xfd) y se continúa con la siguiente tabla pendiente
* Por eficiencia, recorrer cada .xfd una sola vez y, en esa misma pasada, verificar todas las tablas todavía pendientes de validar (no releer el archivo por cada tabla)
* Si ninguna tabla quedó pendiente luego de la búsqueda en los .CBL, no hace falta leer la carpeta XFD en absoluto
* Si una tabla tampoco aparece en ningún .xfd, no es válida (se descarta)

* El nombre de tabla de cada fila del Excel se deduplica sin distinguir mayúsculas/minúsculas: si varias filas corresponden a la misma tabla, basta con que una sola cumpla alguna de las condiciones anteriores (Excel, CBL o XFD) para que la tabla quede marcada como válida
* Esta lista interna de tablas válidas se usa únicamente para filtrar la salida (ver "Salidas"); no se informa por separado en el JSON de salida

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
* Solo se incluyen en la salida las tablas del archivo SQL que además figuren en la lista interna de tablas válidas (ver "Reglas de validación de tablas"), comparando el nombre de tabla sin distinguir mayúsculas/minúsculas; las demás tablas del SQL se descartan sin generar error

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
  - Si no existe el archivo Excel
  - Si no existe el archivo SQL
  - Si el archivo SQL no contiene ninguna sentencia CREATE TABLE
  - Si a la hoja "Integrado" del Excel le falta la columna "NombreTabla" o "audit_fecha" (en la 2da fila)
  - Si hace falta validar alguna tabla contra los .CBL y la carpeta [CARPETA_DATOS]\Fuentes no existe, o no contiene archivos .CBL/.cbl
  - Si, luego de buscar en los .CBL, todavía hace falta validar alguna tabla contra los .XFD y la carpeta [CARPETA_DATOS]\XFD no existe, o no contiene archivos .xfd

* Si no hay errores, escribir el archivo [CARPETA_INPUTS]\IndiceSQL.json (codificación UTF-8) con el JSON descripto más abajo, y mostrar por consola un mensaje breve de confirmación (path del archivo generado y cantidad de tablas incluidas)

* Requisitos estrictos del JSON escrito en [CARPETA_INPUTS]\IndiceSQL.json:
  * **Formato visual:** El JSON debe estar formateado (pretty-printed) utilizando estrictamente 2 espacios de indentación por nivel. No uses tabulaciones ni 4 espacios.
  * Se crea un solo objeto raíz con dos propiedades, en este orden: "configuracion" y "tablasSQL"
  * "configuracion" : objeto que informa cómo se hizo la solicitud, con las propiedades :
    * "archivoExcel" : el path absoluto resuelto del Excel de originación
    * "archivoSQL" : el path absoluto resuelto del archivo SQL
    * "fechaArchivoSQL" : Fecha y hora de última modificación del archivo SQL, en disco (mtime), hora local del equipo. Formato ISO 8601 (AAAA-MM-DDTHH:MM:SS)
    * "BaseDatos" : nombre de la base de datos utilizada, se extrae a continuación de la instrucción **USE** en 1er renglón con texto del archivo SQL
    * "FechaGeneracion" : Fecha y hora del día en que fue generado el json. Formato ISO 8601 (AAAA-MM-DDTHH:MM:SS)
  * "tablasSQL" : array con un objeto por cada tabla del archivo SQL que resultó válida (ver "Reglas de parseo del archivo SQL")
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

    Ejemplo del contenido esperado para Inputs\IndiceSQL.json (observa los 2 espacios)
      ``` json
      {
        "configuracion": {
          "archivoExcel": "c:\\datos\\XLS\\Originacion_Integrado.xlsx",
          "archivoSQL": "c:\\datos\\SQL\\tablasSQL.sql",
          "fechaArchivoSQL": "2026-12-15T23:11:40",
          "BaseDatos": "Originacion_New",
          "FechaGeneracion": "2026-12-28T10:00:00"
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
