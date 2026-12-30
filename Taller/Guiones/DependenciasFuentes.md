# Rol
Sos un Ingeniero de Software Senior experto en Python.

# Objetivo
Crear un script de Python de alta precisión llamado DependenciasFuentes.py que, dada una carpeta de fuentes .CBL, detecte para cada archivo fuente sus dependencias declaradas mediante las instrucciones CALL y COPY. Las dependencias de CALL se clasifican en: función nativa COBOL, función Windows, otro programa de la misma carpeta, u otro destino no identificado. Las dependencias de COPY (copybooks) solo se listan, sin clasificar.

# Parámetros iniciales
Incorporar parámetros desde archivo .env referenciando las variables de la forma:[VARIABLE]

# Entradas
Opciones obligatorias
* Carpeta contenedora de fuentes COBOL :
  - Flag : -c
  - Argumento : path de la carpeta a recorrer.
  - Ejemplos :
```
      python DependenciasFuentes.py -c "c:\desa\fuentes"
      python DependenciasFuentes.py -c "\fuentes"
```

Opciones opcionales
* Nombre de un programa puntual a analizar :
  - Flag : -p
  - Argumento : nombre del programa a analizar (sin extensión), presente en la carpeta indicada por -c.
  - Si no se indica -p, se analizan todos los archivos .CBL/.cbl de la carpeta -c (comportamiento actual, sin cambios)
  - Ejemplos :
```
      python DependenciasFuentes.py -c "c:\desa\fuentes" -p "PL-206"
```
* Tipo de dependencia a analizar :
  - Flag : -t
  - Argumento : "CALL" o "COPY" (no distingue mayúsculas/minúsculas en el valor; mutuamente excluyentes entre sí)
  - Si no se indica -t, se analizan ambos tipos de dependencia (comportamiento actual, sin cambios)
  - Ejemplos :
```
      python DependenciasFuentes.py -c "c:\desa\fuentes" -t "CALL"
      python DependenciasFuentes.py -c "c:\desa\fuentes" -t "copy"
```

# Reglas generales
* Respetar buenas prácticas Clean Code
* Variables autodescriptivas, priorizar nombres cortos
* Lógica simplificada y robusta
* Agregar comentarios que ayuden a entender la lógica
* La interpretación de los flags debe ser case-sensitive

# Reglas específicas
* Nombre del programa DependenciasFuentes.py
* Guardar en [CARPETA_PROYECTO]\Tools
* Se ejecutará desde un agente de IA
* Debe incorporar el contenido del archivo .env del proyecto
* Si el path no es absoluto, partir de la carpeta definida en [CARPETA_PROYECTO] de archivo .env
* Leer el catálogo de funciones nativas COBOL desde el path fijo [CARPETA_PROYECTO]\Inputs\fx_AcuCobol.json (no se parametriza por flag)
* Leer el catálogo de funciones Windows desde el path fijo [CARPETA_PROYECTO]\Inputs\fx_Windows.json (no se parametriza por flag)
* Procesar únicamente archivos con extensión .CBL o .cbl dentro de la carpeta indicada por -c (no recursivo en subcarpetas)
* Los archivos .CBL pueden no estar en UTF-8 (encoding legado tipo Windows-1252); leerlos con manejo de encoding tolerante
* Informar una entrada de salida por cada archivo .CBL/.cbl encontrado en la carpeta -c, tenga o no dependencias detectadas

# Reglas específicas opción -c
* El argumento debe ir envuelto entre comillas dobles
* Si no se indica path absoluto, toma como origen la carpeta donde se está ejecutando
* Si la carpeta -c no existe, o no contiene archivos .CBL/.cbl, se considera error

# Reglas específicas opción -p
* El argumento debe ir envuelto entre comillas dobles
* Es opcional; es compatible y se combina siempre con -c (no la reemplaza)
* La comparación contra los archivos de la carpeta -c se hace por el nombre sin extensión, sin distinguir mayúsculas/minúsculas (ej. -p "PL-206" matchea "PL-206.cbl" o "PL-206.CBL")
* Si -p no matchea ningún archivo de la carpeta -c, no se considera error: se devuelve un objeto JSON vacío `{}` como salida, en lugar del array habitual (ver "Salidas")
* Si -p matchea un archivo, se analiza únicamente ese archivo (se ignoran los demás .CBL/.cbl de la carpeta)

# Reglas específicas opción -t
* El argumento debe ir envuelto entre comillas dobles
* Es opcional; es compatible y se combina siempre con -c y -p
* El flag -t en sí es case-sensitive (como el resto de los flags), pero su argumento ("CALL" / "COPY") no distingue mayúsculas/minúsculas (ej. "CALL", "call", "Call" son equivalentes)
* Si se indica un valor distinto de "CALL" o "COPY", se considera error
* Si -t no se indica, se analizan ambos tipos de dependencia (CALL y COPY)
* Si -t "CALL", la salida de cada programa solo incluye la propiedad "recursos" (sin "copybooks")
* Si -t "COPY", la salida de cada programa solo incluye la propiedad "copybooks" (sin "recursos")

# Reglas de catálogos (Inputs)
* fx_AcuCobol.json: array "Routines", cada elemento con propiedad "routine" (nombre de función/rutina nativa COBOL). Si el archivo no existe o no puede leerse, se considera catálogo vacío (no se detectan dependencias de este tipo), sin generar error
* fx_Windows.json: objeto con "win32_functions" (una propiedad por cada DLL, ej. "user32.dll", cuyo valor es un array de nombres de función) y "win32_libraries" (array con los nombres de las DLL del catálogo, ej. "user32.dll"). Se debe unificar en un solo conjunto todas las funciones de todas las DLL de "win32_functions" junto con los nombres de DLL de "win32_libraries" (un CALL al nombre de la DLL también cuenta como dependencia a función Windows). Si el archivo no existe o no puede leerse, se considera catálogo vacío (no se detectan dependencias de este tipo), sin generar error
* La comparación del nombre detectado en el CALL contra ambos catálogos no distingue mayúsculas/minúsculas

# Reglas de búsqueda de CALL
* Ignorar las líneas comentadas (columna 7 con '*' según convención COBOL de formato fijo)
* Se considera una dependencia cada ocurrencia, fuera de comentarios, de `CALL "literal"` o `CALL 'literal'` (CALL con nombre de programa/rutina literal entre comillas)
* No se analizan los CALL dinámicos (`CALL identificador-de-datos`, sin comillas); se ignoran sin reportarlos
* Por cada literal detectado, clasificar la dependencia en una única categoría, con esta prioridad:
  1. **Función nativa COBOL**: el literal coincide con algún "routine" del catálogo fx_AcuCobol.json
  2. **Función Windows**: el literal coincide con alguna función del catálogo fx_Windows.json
  3. **Otro programa**: el literal coincide (sin distinguir mayúsculas/minúsculas, sin extensión) con el nombre de algún archivo .CBL/.cbl presente en la misma carpeta -c (incluido el propio archivo analizado, en caso de llamada recursiva a sí mismo)
  4. **No identificado**: el literal no matchea ninguno de los casos anteriores
* Por cada archivo .CBL, registrar los literales detectados en la lista que corresponda a su categoría, sin duplicados (comparación sin distinguir mayúsculas/minúsculas, respetando la grafía de su primera aparición)
* Dentro de "recursos" (y solo ahí), cada uno de los 4 arrays ("fxCobol", "fxWindows", "programas", "noIdentificados") se ordena alfabéticamente sin distinguir mayúsculas/minúsculas, una vez eliminados los duplicados (reemplaza el orden de primera aparición)

# Reglas de búsqueda de COPY
* Ignorar las líneas comentadas (columna 7 con '*' según convención COBOL de formato fijo)
* Se considera una dependencia cada ocurrencia, fuera de comentarios, de `COPY "literal"` o `COPY 'literal'` (COPY con nombre de copybook literal entre comillas, que ya incluye su extensión, ej. `COPY "ETAPA.CPY"`)
* No se analizan las sentencias COPY sin comillas (identificador simple, sin extensión explícita); se ignoran sin reportarlas
* No se clasifica el copybook ni se valida su existencia física en disco: se informa tal cual aparece el literal (nombre+extensión)
* Por cada archivo .CBL, registrar los copybooks detectados en "copybooks", sin duplicados (comparación sin distinguir mayúsculas/minúsculas, respetando la grafía de su primera aparición), en el orden en que aparecen en el fuente (no se ordena alfabéticamente, a diferencia de "recursos")

# Salidas

* Mostrar mensaje de error :
  - Si se repite alguna opción
  - Si falta la opción -c
  - Si la carpeta -c no existe
  - Si se ingresó un flag no válido
  - Si la carpeta -c no contiene archivos .CBL/.cbl
  - Si -t trae un valor distinto de "CALL" o "COPY"
  Generar salida json por consola con los siguientes Requisitos estrictos:
  * **Formato visual:** El JSON debe estar formateado (pretty-printed) utilizando estrictamente 2 espacios de indentación por nivel. No uses tabulaciones ni 4 espacios.
  * Se crea un array con un objeto por cada archivo .CBL/.cbl procesado.
  * Las propiedades no solicitadas no deben incluirse.
  * Cada objeto del array tiene las propiedades siguientes :
    * "programa" : nombre del archivo .CBL/.cbl (sin path)
    * "recursos" : objeto con las dependencias de CALL (se omite si -t "COPY"), con las propiedades :
      * "fxCobol" : array con los nombres de función nativa COBOL llamados, sin duplicados
      * "fxWindows" : array con los nombres de función Windows llamados, sin duplicados
      * "programas" : array con los nombres de otros programas (archivos .CBL/.cbl de la misma carpeta) llamados, sin duplicados
      * "noIdentificados" : array con los literales de CALL que no matchearon ninguna categoría anterior, sin duplicados
    * "copybooks" : array con los nombres (con extensión) de los copybooks referenciados por COPY, sin duplicados (se omite si -t "CALL")

    Ejemplo del formato esperado, sin -t (observa los 2 espacios)
      ``` json
       python DependenciasFuentes.py -c "c:\desa\fuentes"
      [
        {
          "programa": "PL-203.CBL",
          "recursos": {
            "fxCobol": [
              "C$JUSTIFY"
            ],
            "fxWindows": [
              "MessageBoxA"
            ],
            "programas": [
              "PL-205"
            ],
            "noIdentificados": [
              "RUTEXT01"
            ]
          },
          "copybooks": [
            "ETAPA.SEL",
            "ETAPA.CPY",
            "acugui.def"
          ]
        },
        {
          "programa": "PL-205.CBL",
          "recursos": {
            "fxCobol": [],
            "fxWindows": [],
            "programas": [],
            "noIdentificados": []
          },
          "copybooks": []
        }
      ]
      ```

    Ejemplo con -t "CALL" (sin "copybooks")
      ``` json
       python DependenciasFuentes.py -c "c:\desa\fuentes" -t "CALL"
      [
        {
          "programa": "PL-203.CBL",
          "recursos": {
            "fxCobol": [
              "C$JUSTIFY"
            ],
            "fxWindows": [
              "MessageBoxA"
            ],
            "programas": [
              "PL-205"
            ],
            "noIdentificados": [
              "RUTEXT01"
            ]
          }
        }
      ]
      ```

    Ejemplo con -t "COPY" (sin "recursos")
      ``` json
       python DependenciasFuentes.py -c "c:\desa\fuentes" -t "copy"
      [
        {
          "programa": "PL-203.CBL",
          "copybooks": [
            "ETAPA.SEL",
            "ETAPA.CPY",
            "acugui.def"
          ]
        }
      ]
      ```

    Ejemplo con -p apuntando a un programa existente (array con un único elemento)
      ``` json
       python DependenciasFuentes.py -c "c:\desa\fuentes" -p "PL-203"
      [
        {
          "programa": "PL-203.CBL",
          "recursos": {
            "fxCobol": [
              "C$JUSTIFY"
            ],
            "fxWindows": [
              "MessageBoxA"
            ],
            "programas": [
              "PL-205"
            ],
            "noIdentificados": [
              "RUTEXT01"
            ]
          },
          "copybooks": [
            "ETAPA.SEL",
            "ETAPA.CPY",
            "acugui.def"
          ]
        }
      ]
      ```

    Ejemplo con -p apuntando a un programa inexistente en la carpeta -c
      ``` json
       python DependenciasFuentes.py -c "c:\desa\fuentes" -p "NOEXISTE"
      {}
      ```
