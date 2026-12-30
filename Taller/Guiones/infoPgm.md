# Rol
Sos un Ingeniero de Software Senior experto en Python.

# Objetivo
Crear un script de Python de alta precisión llamado infoPgm.py que, dado uno o varios programas COBOL (o todos los de una carpeta de fuentes .CBL), informe qué tablas SQL usa cada uno, distinguiendo acceso nativo COBOL y SQL embebido (directo o armado dinámicamente con STRING), y qué operación se realiza en cada caso. Es el mismo tipo de análisis que infoTabla.py, pero la salida se agrupa por programa en lugar de por tabla.

# Parámetros iniciales
Incorporar parámetros desde archivo .env referenciando las variables de la forma:[VARIABLE]

# Entradas
Opción obligatoria
* Carpeta contenedora de fuentes COBOL :
  - Flag : -c
  - Argumento : path de la carpeta a recorrer.
  - Ejemplos :
```
      python infoPgm.py -c "c:\desa\fuentes"
```

Opciones opcionales (selección de tablas a buscar; -t y -l son excluyentes entre sí)
* Nombre de una única tabla SQL :
  - Flag : -t
  - Argumento : nombre de la tabla SQL a analizar.
  - Ejemplos :
```
      python infoPgm.py -c "c:\desa\fuentes" -t "ETAPA"
```
* Archivo de texto con lista de tablas SQL :
  - Flag : -l
  - Argumento : path+nombre de un archivo de texto plano con una tabla SQL por línea (se ignoran líneas vacías).
  - Ejemplos :
```
      python infoPgm.py -c "c:\desa\fuentes" -l "tablas.txt"
      python infoPgm.py -c "c:\desa\fuentes" -l "c:\desa\tablas.txt"
```
* Si no se indica -t ni -l : se analizan, en cada programa, todas las tablas SQL conocidas (ver "Reglas de búsqueda en índices" y "Selección de tablas sin -t/-l")

Opciones opcionales (selección de programas a procesar; -p y -pl son excluyentes entre sí)
* Nombre de un único programa a procesar :
  - Flag : -p
  - Argumento : nombre de un archivo fuente dentro de la carpeta indicada con -c, con o sin extensión .CBL (si no se indica extensión, se asume .CBL).
  - Ejemplos :
```
      python infoPgm.py -c "c:\desa\fuentes" -p "PL-203"
      python infoPgm.py -c "c:\desa\fuentes" -p "PL-203.CBL"
```
* Archivo de texto con lista de programas a procesar :
  - Flag : -pl
  - Argumento : path+nombre de un archivo de texto plano con un nombre de programa por línea (con o sin extensión .CBL; si no se indica extensión, se asume .CBL). Se ignoran líneas vacías.
  - Ejemplos :
```
      python infoPgm.py -c "c:\desa\fuentes" -pl "programas.txt"
      python infoPgm.py -c "c:\desa\fuentes" -pl "c:\desa\programas.txt"
```
* Si no se indica -p ni -pl : se procesan todos los .CBL/.cbl de -c

Opciones opcionales (filtro de salida; -a y -u son excluyentes entre sí)
* Incluir en el resultado todos los programas, aunque no tengan tablas asociadas :
  - Flag : -a
  - Argumento : ninguno (flag booleano)
  - Ejemplos :
```
      python infoPgm.py -c "c:\desa\fuentes" -a
```
* Incluir en el resultado únicamente los programas sin tablas asociadas :
  - Flag : -u
  - Argumento : ninguno (flag booleano)
  - Ejemplos :
```
      python infoPgm.py -c "c:\desa\fuentes" -u
```

Opción opcional (generación de inventario e índice de programas)
* Generar "cacheIdxCBL.json" e "cacheInfCBL.json" :
  - Flag : -i
  - Argumento : ninguno (flag booleano)
  - Ejemplos :
```
      python infoPgm.py -c "c:\desa\fuentes" -i
```
  - Ver "Reglas específicas opción -i" para su comportamiento completo

# Reglas generales
* Respetar buenas prácticas Clean Code
* Variables autodescriptivas, priorizar nombres cortos
* Lógica simplificada y robusta
* Agregar comentarios que ayuden a entender la lógica
* La interpretación de los flags debe ser case-sensitive
* Los archivos de texto/JSON generados como insumo para otro script (ej. `indiceXFD.json`, `indiceSQL.json`) pueden haber sido creados por ejecución directa en consola (donde la redirección `>` de PowerShell suele generar UTF-16LE con BOM) o por un agente de IA escribiendo el archivo (normalmente UTF-8). Todo script que lea un archivo de este tipo debe detectar el encoding real (BOM UTF-16LE/BE, UTF-8 con o sin BOM) en vez de asumir uno fijo, para funcionar igual sin importar el origen de ejecución

# Reglas específicas
* Nombre del programa infoPgm.py
* Guardar en [CARPETA_PROYECTO]\Tools
* Se ejecutará desde un agente de IA
* Debe incorporar el contenido del archivo .env del proyecto
* Si el path no es absoluto, partir de la carpeta definida en [CARPETA_PROYECTO] de archivo .env
* Leer el índice de tablas-COBOL desde el path fijo [CARPETA_INPUTS]\indiceXFD.json (no se parametriza por flag)
* Leer el índice de tablas SQL desde el path fijo [CARPETA_INPUTS]\indiceSQL.json (no se parametriza por flag)
* Procesar únicamente archivos con extensión .CBL o .cbl dentro de la carpeta indicada por -c (no recursivo en subcarpetas)
* Si se indica -p o -pl, restringir el procesamiento solo a los programas resueltos por esa opción (ver "Reglas específicas opción -p y -pl"); si no se indica ninguna de las dos, se procesan todos los .CBL/.cbl de -c (comportamiento por defecto)
* Los archivos .CBL pueden no estar en UTF-8 (encoding legado tipo Windows-1252); leerlos con manejo de encoding tolerante

# Reglas específicas opción -t y -l
* Los argumentos deben ir envueltos entre comillas dobles
* Si no se indica path absoluto en -l :
  - 1ra instancia: toma como origen la carpeta definida en [CARPETA_DATOS] de archivo .env
  - 2da instancia: toma como origen la carpeta donde se está ejecutando
* -t y -l son opcionales y mutuamente excluyentes entre sí (pueden indicarse ambos ausentes; no pueden indicarse los dos a la vez; si se indican ambos, es error)
* Si no se indica ninguna de las dos, se analizan todas las tablas conocidas (ver "Selección de tablas sin -t/-l")
* Si el archivo -l no existe, se considera error
* Si el archivo -l existe pero no contiene ninguna línea válida (vacío o solo líneas en blanco), no se considera error: se procesa como lista vacía de tablas (ningún programa tendrá tablas asociadas)
* Si una tabla aparece repetida (sin distinguir mayúsculas/minúsculas) en el archivo -l, se deduplica: se procesa una sola vez, respetando la grafía de su primera aparición

# Reglas específicas opción -p y -pl
* Los argumentos deben ir envueltos entre comillas dobles
* -p y -pl son opcionales y mutuamente excluyentes entre sí (pueden indicarse ambos ausentes; no pueden indicarse los dos a la vez)
* Si no se indica path absoluto en -pl:
  - 1ra instancia: toma como origen la carpeta definida en [CARPETA_DATOS] de archivo .env
  - 2da instancia: toma como origen la carpeta donde se está ejecutando
* Si el nombre de programa (en -p, o en una línea de -pl) no incluye extensión, se asume `.CBL`
* -p: si el programa resultante no existe en la carpeta -c, no se considera error; simplemente no hay programas que procesar (el array "programas" de salida queda vacío, salvo que -u lo incluya según corresponda; ver "Reglas específicas opción -a y -u")
* -pl: si el archivo de lista no existe, se considera error
* -pl: si el archivo existe pero no contiene ninguna línea válida (vacío o solo líneas en blanco), no se considera error: se procesa como lista vacía de programas (ningún .CBL es analizado)
* -pl: si un programa aparece repetido (sin distinguir mayúsculas/minúsculas) en el archivo, se deduplica: se procesa una sola vez, respetando la grafía de su primera aparición
* -pl: si alguno de los programas listados no existe en la carpeta -c, no se considera error; esa línea simplemente no aporta resultados (se ignora)

# Reglas específicas opción -c
* El argumento debe ir envuelto entre comillas dobles
* Si no se indica path absoluto en -c :
  - 1ra instancia: toma como origen la carpeta definida en [CARPETA_DATOS] de archivo .env
  - 2da instancia: toma como origen la carpeta donde se está ejecutando
* Si la carpeta -c no existe, o no contiene archivos .CBL/.cbl, se considera error

# Reglas específicas opción -a y -u
* Flags booleanos (no llevan argumento)
* -a y -u son mutuamente excluyentes entre sí (pueden indicarse ambos ausentes; no pueden indicarse los dos a la vez; si se indican ambos, es error)
* Un "programa" no tiene tablas asociadas cuando su propiedad "tablas" queda como array vacío `[]`
* Comportamiento por defecto (ni -a ni -u indicados): el array "programas" de salida excluye los programas sin tablas asociadas; solo se informan los que tienen al menos una tabla
* Con -a: el array "programas" de salida incluye todos los programas procesados (los resueltos según -p/-pl, o todos los .CBL/.cbl de -c si no se indicó ninguno), tengan o no tablas asociadas
* Con -u: el array "programas" de salida incluye únicamente los programas sin tablas asociadas
* Este filtro se aplica solo sobre qué programas se incluyen en el array "programas" de salida; no cambia la detección de accesos ni el contenido de cada objeto de programa

# Reglas específicas opción -i
* Flag booleano (no lleva argumento)
* Es incompatible con -t, -l, -p, -pl y -u : si se indica -i junto con cualquiera de esos cinco flags, se considera error (ver "Salidas")
* Si se indica junto con -a, se ignora -a silenciosamente (sin mensaje de error) y se aplica el comportamiento de -i
* Con -i, se analizan todas las tablas conocidas (igual que sin -t/-l) y se procesan todos los .CBL/.cbl de -c (igual que sin -p/-pl); -c sigue siendo obligatoria y se usa de la misma forma que en el resto del script
* Con -i se generan, en una sola ejecución, dos archivos en la carpeta definida en [CARPETA_INPUTS] del .env (crear la carpeta si no existe):
  - **"cacheIdxCBL.json"**: inventario con los datos de los programas (ver "Salidas - cacheIdxCBL.json")
  - **"cacheInfCBL.json"**: el mismo resultado que se mostraría por consola en modo -a (ver "Salidas - cacheInfCBL.json")
* Tras generar ambos archivos, se muestra por consola el resumen descripto en "Salidas - resumen por consola con -i" (y no el JSON de resultado de tablas)

# Reglas de búsqueda en índices
* Índice tablas-COBOL (indiceXFD.json) : objeto raíz con "configuracion" y "archivosXFD"; este último es el array de objetos con, al menos, "tablaSQL", "archivo", "archivoXFD" y "registro". Se indexa por "tablaSQL" en mayúsculas; si una tabla aparece más de una vez, se conserva la primera. Si el archivo no existe, se continúa sin datos de este índice (diccionario vacío)
* Índice tablas SQL (indiceSQL.json) : objeto raíz con "configuracion" y "tablasSQL"; este último es el array de objetos con, al menos, "tabla". Se indexa por "tabla" en mayúsculas; si una tabla aparece más de una vez, se conserva la primera. Si el archivo no existe, se continúa sin datos de este índice (diccionario vacío)
* Ambos índices se cargan una única vez por ejecución (ver "Estrategia de procesamiento")

## Selección de tablas con -t o -l
* Se busca cada tabla pedida (la de -t, o cada línea de -l) en el diccionario de indiceXFD.json por "tablaSQL" (sin distinguir mayúsculas/minúsculas); si hay coincidencia, se usan su "archivo" y "registro" (para nativo) y su "archivoXFD"; si no hay coincidencia, "tablaCobol" y "archivoXFD" quedan null y solo se busca SQL embebido/dinámico
* A diferencia de versiones anteriores, también se busca siempre, independientemente del resultado anterior, en indiceSQL.json por "tabla" (sin distinguir mayúsculas/minúsculas); ese resultado no cambia "tablaCobol"/"archivoXFD" ni la detección de accesos, solo se usa para determinar "indiceReferencia" (ver "indiceReferencia"), igual que hace infoTabla.py

## Selección de tablas sin -t ni -l (modo "todas las tablas")
* Se arma una única lista de tablas candidatas, combinando ambos índices :
  - Primero todas las tablas de indiceXFD.json (con su "archivo", "registro" y "archivoXFD")
  - Luego las tablas de indiceSQL.json que no estén ya en indiceXFD.json (comparando "tabla" vs "tablaSQL" sin distinguir mayúsculas/minúsculas); para estas, "tablaCobol" y "archivoXFD" quedan null
* Si una misma tabla (sin distinguir mayúsculas/minúsculas) está en ambos índices, prevalece la información de indiceXFD.json
* Para cada tabla de esta lista combinada se determina "indiceReferencia" según en cuál(es) de los dos índices está presente (ver "indiceReferencia")
* Para cada tabla de esta lista combinada se busca, en cada programa, acceso nativo (solo las que tienen "archivo") y SQL embebido/dinámico (todas), con las mismas reglas de detección que en el modo -t/-l
* Si ninguno de los dos índices existe o no aportan tablas, la lista combinada queda vacía (no por eso deja de aplicarse la detección libre del punto siguiente)

## Detección libre de tablas no indexadas (solo modo "todas las tablas")
* Además de la lista combinada de índices, en cada programa se detecta libremente, dentro de los bloques SQL ya aislados (embebido y dinámico), cualquier nombre que aparezca en posición de tabla (tras FROM/JOIN/UPDATE/INTO/MERGE, opcionalmente precedido de un calificador de esquema), sin exigir que esté en indiceXFD.json ni en indiceSQL.json
* Se aplican las mismas reglas de clasificación que en "SQL embebido directo" y "SQL dinámico" (verbo, frontera/sin frontera, INDETERMINADO), pero por cada nombre hallado en vez de por una tabla puntual
* Para estas tablas detectadas libremente, "tablaCobol" y "archivoXFD" quedan en null e "indiceReferencia" es "Desconocido"; nunca se busca acceso nativo para ellas (no hay forma de saber el archivo/registro COBOL equivalente sin un índice)
* Un nombre ya presente en la lista combinada de índices no se duplica como detección libre (prevalece su entrada de índice)
* Esta detección libre solo aplica en el modo sin -t ni -l; si se indicó -t o -l, solo se busca la tabla o lista de tablas pedida, sin detección libre adicional
* La desambiguación de "tablaCobol" repetido (más abajo) se aplica igual sobre el resultado combinado (índices + detección libre), aunque en la práctica nunca afecta a las tablas detectadas libremente porque estas no tienen "tablaCobol"

## indiceReferencia
Propiedad que informa en cuál(es) de los dos índices de tablas aparece cada tabla analizada, sin importar el modo de selección (-t, -l o "todas las tablas"), igual criterio que infoTabla.py :
* `"XFD/SQL"` : la tabla está en indiceXFD.json y en indiceSQL.json
* `"XFD"` : la tabla está solo en indiceXFD.json
* `"SQL"` : la tabla está solo en indiceSQL.json
* `"Desconocido"` : la tabla no está en ninguno de los dos índices (solo puede ocurrir en el modo "todas las tablas", vía detección libre; ver "Detección libre de tablas no indexadas")

## Desambiguación de tablaCobol repetido
Puede ocurrir que dos o más tablas distintas (ej. ETAPA y ETAPAS) compartan el mismo "tablaCobol" en indiceXFD.json (mismo archivo/registro COBOL). En ese caso, para un mismo programa, se debe desambiguar cuál de ellas es la realmente usada :
* Se verifica, para cada una, si el nombre base de su "archivoXFD" (sin la extensión .xfd) aparece como miembro de un COPY en el programa (ej. `COPY "ETAPA.SEL".` o `COPY "ETAPA.CPY".` confirman la tabla ETAPA), sin distinguir mayúsculas/minúsculas
* Si una sola queda confirmada, se informa solo esa (se descartan las demás del grupo)
* Si ninguna queda confirmada, se descartan todas las del grupo (no se informa ese "tablaCobol" repetido en ese programa)
* Las tablas que no comparten "tablaCobol" con ninguna otra en el mismo programa no se ven afectadas por esta regla
* Esta desambiguación aplica en cualquier modo de selección de tablas (-t, -l o sin ninguno)

# Uso de índice de programas (cacheIdxCBL.json / cacheInfCBL.json) sin -i
Aplica a toda ejecución sin -i (con o sin -t/-l/-p/-pl, con o sin -a/-u). El objetivo es evitar releer y reprocesar todos los .CBL de -c cuando ya existe un índice vigente generado por una corrida anterior con -i. Este chequeo se hace antes del "Paso 2" de "Estrategia de procesamiento".

## Determinación de "apto"
* Antes de leer los .CBL de -c, buscar el archivo [CARPETA_INPUTS]\cacheIdxCBL.json
* Se considera "apto" cuando se cumplen todas estas condiciones:
  - Inputs\cacheIdxCBL.json existe
  - Su "configuracion.carpetaFuentes" coincide (path absoluto resuelto, sin distinguir mayúsculas/minúsculas) con la carpeta -c de esta ejecución
  - Inputs\cacheInfCBL.json también existe
* Si no se cumple alguna condición, se considera "no apto"

## Determinación de "vigente" (solo si es "apto")
* Se arma la lista "archivos" tal como ya se hace hoy: todos los .CBL de -c, filtrados por -p/-pl si se indicó alguno (igual que el resto del script)
* Por cada nombre de esa lista "archivos", se busca su entrada en cacheIdxCBL.json (por "archivo", sin distinguir mayúsculas/minúsculas)
* Se considera "vigente" cuando se cumple, para absolutamente todos los archivos de "archivos" :
  - Existe una entrada correspondiente en cacheIdxCBL.json (no falta ninguno)
  - La "ultimaModif" registrada en cacheIdxCBL.json coincide exactamente con la fecha de última modificación actual del archivo en disco
* Si falta la entrada de algún archivo, o alguna fecha no coincide, se considera "no vigente"
* Esta verificación se hace solo sobre los archivos relevantes para esta ejecución (los de la lista "archivos"); no importan otras entradas de cacheIdxCBL.json que no correspondan a esos archivos

## Comportamiento según el resultado
* **No apto** : se ejecuta el procesamiento normal, leyendo y analizando cada .CBL de "archivos" desde la carpeta -c (Pasos 2 a 4 de "Estrategia de procesamiento", sin cambios). Se agrega en "configuracion" la propiedad "Observaciones" indicando que el proceso fue correcto pero no eficiente (ver "Salidas - Observaciones")
* **Apto y vigente** : en lugar de leer y procesar los .CBL desde la carpeta, se extrae la información ya calculada desde Inputs\cacheInfCBL.json (ver "Filtrado de cacheInfCBL.json cuando se usa como fuente"). No se agrega "Observaciones"
* **Apto y no vigente** : igual que el punto anterior (se extraen los datos desde Inputs\cacheInfCBL.json en lugar de leer la carpeta), pero se agrega en "configuracion" la propiedad "Observaciones" indicando que el índice puede estar desactualizado (ver "Salidas - Observaciones")

## Filtrado de cacheInfCBL.json cuando se usa como fuente (apto, vigente o no)
* "programas" : se conservan solo los que están en la lista "archivos" de esta ejecución (por nombre, sin distinguir mayúsculas/minúsculas), en el mismo orden que "archivos"
* Dentro de cada programa, "tablas" :
  - Con -t o -l : se conservan solo las tablas cuyo "tablaSQL" (sin distinguir mayúsculas/minúsculas) coincide con alguna de las pedidas, en el orden en que fueron pedidas (igual criterio que sin índice)
  - Sin -t ni -l : se conservan todas tal cual están en cacheInfCBL.json (ya vienen en orden alfabético)
* Luego se aplica el filtro -a/-u sobre el array "programas" resultante, igual que en el resto del guion
* El resto de "configuracion" (grupoTablas, grupoPgms, carpetaFuentes, modoRespuesta) se arma igual que siempre, en base a los flags de esta ejecución, no a los del índice

# Estrategia de procesamiento (rendimiento)
Mismo criterio que infoTabla.py : el bucle externo recorre los programas y el interno las tablas a buscar en cada uno (las de -t/-l, o la lista combinada del modo "todas las tablas"), nunca al revés. Cada archivo .CBL se lee y se preprocesa una única vez por ejecución. Estos pasos se omiten cuando aplica "Apto y vigente" o "Apto y no vigente" de "Uso de índice de programas" (se usa Inputs\cacheInfCBL.json en su lugar).

* **Paso 1 - Preparar las tablas (una sola vez):**
  - Cargar indiceXFD.json e indiceSQL.json una única vez cada uno
  - Armar la lista de tablas a analizar: las de -t/-l contra indiceXFD.json, o la lista combinada de ambos índices si no se indicó -t ni -l
  - En lugar de precompilar una expresión regular por tabla, armar un solo patrón combinado (alternativa de todos los nombres conocidos) por cada necesidad: uno por cada verbo de acceso nativo (OPEN/READ/START/DELETE sobre los "archivo"; WRITE/REWRITE sobre los "registro") y uno para detectar cualquier tabla conocida en texto SQL (FROM/JOIN/UPDATE/INTO/MERGE). Esto evita recorrer el texto completo del programa una vez por cada tabla: se recorre una vez por patrón combinado, sin importar cuántas tablas haya
* **Paso 2 - Preprocesar cada programa (una sola vez por archivo):** por cada .CBL a procesar (después de aplicar -p o -pl):
  - Leerlo del disco una única vez
  - Obtener su fecha de última modificación (ver "ultimaModif")
  - Quitar las líneas comentadas
  - Generar el texto con los bloques EXEC SQL blanqueados (para acceso nativo)
  - Extraer y clasificar los bloques EXEC SQL: descartar los de control y, en cada bloque de datos, dejar el verbo principal y el texto a analizar
  - Extraer, en una sola pasada por el programa, las variables usadas en sentencias PREPARE...FROM o EXECUTE IMMEDIATE (en lugar de volver a recorrer el programa completo por cada bloque STRING encontrado)
  - Extraer los bloques STRING...END-STRING asociados a un PREPARE/EXECUTE IMMEDIATE (usando el resultado anterior para decidir, por simple pertenencia, si corresponden a una sentencia dinámica), con sus variantes "con frontera" y "sin frontera" y su verbo
  - Extraer los nombres base de los miembros COPY del programa (ver "Desambiguación de tablaCobol repetido")
  - Con los patrones combinados del Paso 1, extraer también aquí (una sola vez por programa) qué identificadores aparecen con cada verbo de acceso nativo y qué tablas conocidas aparecen en los bloques SQL
  - Ninguno de estos resultados depende de una tabla puntual, por eso se calculan antes de recorrer la lista de tablas a analizar
* **Paso 3 - Evaluar las tablas sobre el programa preprocesado:** con el programa ya preprocesado, recorrer todas las tablas a analizar. Para cada una, el acceso nativo y el SQL embebido/dinámico salen por simple consulta sobre lo ya extraído en el Paso 2 (sin volver a recorrer el texto por tabla), con el mismo resultado que aplicar las reglas de infoTabla.py tabla por tabla. Si no se indicó -t ni -l, aplicar además la detección libre de tablas no indexadas (ver "Detección libre de tablas no indexadas"), excluyendo los nombres ya cubiertos por la lista combinada de índices
* **Paso 4 - Acumular resultados:**
  - Por cada programa, ir agregando (en el orden en que se evaluaron) las tablas con al menos un acceso detectado
  - Si no se indicó -t ni -l, reordenar alfabéticamente por "tablaSQL" el conjunto resultante (índices + detección libre) antes de continuar (ver "Orden de salida")
  - Antes de agregar el programa al resultado, aplicar la desambiguación de "tablaCobol" repetido sobre las tablas detectadas en ese programa
  - Al terminar todos los programas, armar la salida respetando el orden de los programas procesados (ver "Orden de salida")
* **Liberar memoria:** no mantener en memoria el texto de todos los programas a la vez; se procesa un programa por vez y se descarta su texto antes de pasar al siguiente
* El resultado debe ser idéntico al que se obtendría analizando cada programa por separado; esta estrategia solo cambia el rendimiento, no las reglas de detección

# Orden de salida
* "programas" : en el orden en que se recorrieron los archivos de -c (orden alfabético de listado de la carpeta), filtrados según -p/-pl si corresponde
* "tablas" dentro de cada programa :
  - Con -t o -l : en el orden de la tabla de -t/-l (igual criterio que infoTabla.py)
  - Sin -t ni -l (modo "todas las tablas") : orden alfabético por "tablaSQL" (sin distinguir mayúsculas/minúsculas)

# Reglas de búsqueda - Acceso nativo COBOL
* Solo aplica a tablas con "archivo" resuelto (desde indiceXFD.json)
* Ignorar las líneas comentadas (columna 7 con '*' según convención COBOL de formato fijo)
* Se considera uso nativo cada ocurrencia, fuera de comentarios, de:
  - `OPEN` (en cualquiera de sus modos: INPUT, OUTPUT, I-O, EXTEND) seguido del nombre de archivo (ej. `OPEN I-O AR-ETAPA`). Una misma sentencia `OPEN` puede listar varios archivos a continuación de un mismo modo (ej. `OPEN INPUT AR-ETAPA AR-PRODUCTO AR-PLANTA`) y puede combinar varios modos en una sola sentencia, cada uno con su propia lista (ej. `OPEN INPUT AR-ETAPA AR-PRODUCTO I-O AR-CIRCUITO AR-CIRCUITO1.`), incluso partida en varios renglones. Se debe detectar el archivo buscado en cualquier posición de la lista de su modo, no solo si es el primero inmediatamente después de la palabra INPUT/OUTPUT/I-O/EXTEND
  - `CLOSE <archivo>` (verbo nativo de cierre de archivo; no confundir con `CLOSE` de cursor dentro de un bloque `EXEC SQL`, que se descarta como bloque de control). Igual que `OPEN`, puede listar varios archivos (ej. `CLOSE AR-ETAPA AR-PRODUCTO AR-PLANTA.`), incluso partida en varios renglones; se debe detectar el archivo buscado en cualquier posición de la lista
  - `READ <archivo>`
  - `START <archivo>`
  - `DELETE <archivo>` (verbo nativo; no debe estar dentro de un bloque EXEC SQL)
  - `WRITE <registro>`
  - `REWRITE <registro>`
* Por cada tabla con al menos una coincidencia en un programa, registrar la lista de operaciones distintas encontradas (sin duplicados): OPEN, CLOSE, READ, START, DELETE, WRITE, REWRITE

# Reglas de búsqueda - SQL embebido directo
* Aislar los bloques de texto entre `EXEC SQL` y `END-EXEC` (sin distinguir mayúsculas/minúsculas)
* Descartar bloques de control que no son operaciones de datos: OPEN/FETCH/CLOSE de cursor, COMMIT, ROLLBACK, WHENEVER, INCLUDE, BEGIN/END DECLARE SECTION
* Si el bloque es `DECLARE <cursor> CURSOR FOR <select...>`, analizar el texto a partir de la palabra `FOR` como si fuera el cuerpo de un SELECT
* Determinar el verbo principal del bloque según la primera palabra clave de datos presente: SELECT (incluye variantes con WITH), UPDATE, INSERT, DELETE, MERGE
* Dentro del texto de ese verbo, buscar el nombre de cada tabla a analizar como palabra completa (sin distinguir mayúsculas/minúsculas), ya sea luego de FROM, JOIN, UPDATE, INTO o MERGE [INTO], opcionalmente precedido de un calificador de esquema (ej. `dbo.`)
* Si la tabla aparece, registrar esa operación para esa tabla en ese programa

# Reglas de búsqueda - SQL dinámico (STRING + PREPARE/EXECUTE IMMEDIATE)
* Detectar bloques `STRING ... END-STRING` cuya cláusula `INTO <variable>` sea usada luego, en el mismo programa, en un `EXEC SQL PREPARE <cursor> FROM :<misma variable>` o `EXECUTE IMMEDIATE :<misma variable>`
* Concatenar únicamente los literales de texto (operandos entre comillas) de la sentencia STRING, en el orden en que aparecen, ignorando los operandos que sean variables (sin intentar resolver su valor)
* Aplicar sobre ese texto concatenado la misma lógica de detección de verbo y búsqueda de tabla que en SQL embebido directo
* Todo se resuelve en Python, sin consultar servicios externos ni APIs de IA. Los casos que no se pueden resolver con certeza no se descartan: se informan como dudosos para revisión manual (ver "Clasificación del resultado")

## Detalle de implementación: variantes del texto concatenado
* Se arman dos variantes del texto concatenado a partir de los operandos del STRING (ignorando los que sean variables):
  - **Con frontera**: cada variable intercalada se reemplaza por un caracter de frontera (no alfanumérico), de forma que una coincidencia de tabla nunca cruce el límite entre dos literales
  - **Sin frontera**: los literales se concatenan de forma directa, sin ningún separador en el lugar de la variable (simula el peor caso en que el valor de la variable uniera dos literales de forma contigua)
* Verbo: se busca primero en la variante "con frontera"; si no se encuentra, en la variante "sin frontera". Si no aparece en ninguna, el verbo queda indeterminado
* Tabla: se busca primero en la variante "con frontera" y, si no aparece, en la variante "sin frontera"

## Clasificación del resultado
Para cada bloque STRING y cada tabla analizada:

| Tabla en "con frontera" | Tabla solo en "sin frontera" | Verbo determinado | Resultado |
|---|---|---|---|
| Sí | - | Sí | Uso cierto: se registra el verbo en el acceso "EMBEBIDO" |
| Sí | - | No | Dudoso: se registra "INDETERMINADO" en el acceso "DINAMICO" |
| No | Sí | Sí | Dudoso (tabla posiblemente partida por una variable): se registra el verbo en el acceso "DINAMICO" |
| No | Sí | No | Dudoso: se registra "INDETERMINADO" en el acceso "DINAMICO" |
| No | No | - | Se descarta el bloque: no hay evidencia de uso de la tabla |

* Un bloque sin ninguna evidencia de la tabla nunca se informa, aunque su verbo sea indeterminado; así se evita marcar como dudosas todas las tablas en todos los programas con SQL dinámico
* Si en un mismo programa una operación resultó cierta (EMBEBIDO) para la tabla, no se repite esa misma operación en DINAMICO

# ultimaModif
* Fecha y hora de última modificación del archivo .CBL en disco (mtime), hora local del equipo
* Formato : ISO 8601 `AAAA/MM/DDTHH:MM:SS` (ej. `2026/03/25T15:30:10`)

# Salidas

* Mostrar mensaje de error :
  - Si se repite alguna opción
  - Si falta la opción -c
  - Si la carpeta -c no existe
  - Si se ingresó un flag no válido
  - Si la carpeta -c no contiene archivos .CBL/.cbl
  - Si se indican -t y -l a la vez
  - Si el archivo -l no existe (cuando se indicó -l)
  - Si se indican -p y -pl a la vez
  - Si el archivo -pl no existe (cuando se indicó -pl)
  - Si se indican -a y -u a la vez
  - Si se indica -i junto con -t, -l, -p, -pl o -u

Con -i (y sin los errores anteriores): generar "cacheIdxCBL.json" e "cacheInfCBL.json" según se describe en "Salidas - cacheIdxCBL.json" y "Salidas - cacheInfCBL.json", y mostrar por consola el resumen de "Salidas - resumen por consola con -i". No aplican a este modo los puntos siguientes (formato de JSON de resultado de tablas por consola)

Sin -i: Generar salida json por consola con los siguientes Requisitos estrictos:
  * **Formato visual:** El JSON debe estar formateado (pretty-printed) utilizando estrictamente 2 espacios de indentación por nivel. No uses tabulaciones ni 4 espacios.
  * Se crea un solo objeto raíz con dos propiedades, en este orden: "configuracion" y "programas"
  * "configuracion" : objeto que informa cómo se hizo la solicitud, con las propiedades :
    * "grupoTablas" : con -t, el nombre de tabla indicado; con -l, el path absoluto resuelto del archivo de lista de tablas; si no se indicó ninguna de las dos, el string "Todos"
    * "grupoPgms" : con -p, el nombre de programa indicado; con -pl, el path absoluto resuelto del archivo de lista de programas; si no se indicó ninguna de las dos, el string "Todos"
    * "carpetaFuentes" : el path absoluto resuelto de la carpeta indicada en -c
    * "modoRespuesta" : con -a, el string "Todos"; con -u, el string "Solo programas sin tablas asociadas"; si no se indicó -a ni -u, el string "Solo programas con tablas asociadas"
    * "Observaciones" (opcional) : solo se incluye cuando corresponde según "Uso de índice de programas" (caso "no apto" o "apto y no vigente"); ver "Salidas - Observaciones" para el texto. Si no hay nada que observar, no se incluye la propiedad
  * "programas" : array con un objeto por cada programa que corresponda incluir según -a/-u (ver "Reglas específicas opción -a y -u"): por defecto, solo los programas con al menos una tabla asociada; con -a, todos los programas procesados; con -u, solo los que no tienen tablas asociadas
  * Las propiedades no solicitadas no deben incluirse.
  * Cada objeto del array "programas" tiene las propiedades siguientes :
    * "archivo" : nombre del archivo .CBL (sin path)
    * "ultimaModif" : fecha de última modificación del archivo (ver "ultimaModif")
    * "tablas" : array con un objeto por cada tabla detectada en ese programa, con las propiedades :
      * "tablaSQL" : nombre de la tabla SQL
      * "indiceReferencia" : "XFD/SQL" / "XFD" / "SQL" / "Desconocido", según en cuál(es) de los dos índices aparece (ver "indiceReferencia")
      * "tablaCobol" : nombre de archivo COBOL encontrado en indiceXFD.json, o null si no se encontró
      * "archivoXFD" : nombre del archivo .xfd correspondiente, o null si no se encontró
      * "Accesos" : array con un objeto por cada tipo de acceso detectado para esa tabla en ese programa ("NATIVO", "EMBEBIDO" y/o "DINAMICO"), en ese orden. Si un tipo de acceso no fue encontrado, no se incluye su objeto. Cada objeto tiene las propiedades :
        * "tipoAcceso" : "NATIVO" / "EMBEBIDO" / "DINAMICO"
        * "operaciones" : array con las operaciones detectadas para ese tipo de acceso, sin duplicados. En "DINAMICO" puede incluir "INDETERMINADO" cuando no se pudo determinar el verbo SQL

    Ejemplo del formato esperado (comportamiento por defecto, -t "ETAPA")
      ``` json
       python infoPgm.py -c "c:\desa\fuentes" -t "ETAPA"
      {
        "configuracion": {
          "grupoTablas": "ETAPA",
          "grupoPgms": "Todos",
          "carpetaFuentes": "c:\\desa\\fuentes",
          "modoRespuesta": "Solo programas con tablas asociadas"
        },
        "programas": [
          {
            "archivo": "PL-203.CBL",
            "ultimaModif": "25/03/2026 15:30:10",
            "tablas": [
              {
                "tablaSQL": "ETAPA",
                "indiceReferencia": "XFD",
                "tablaCobol": "AR-ETAPA",
                "archivoXFD": "etapa.xfd",
                "Accesos": [
                  {
                    "tipoAcceso": "NATIVO",
                    "operaciones": [
                      "OPEN",
                      "READ",
                      "WRITE",
                      "REWRITE",
                      "DELETE"
                    ]
                  },
                  {
                    "tipoAcceso": "EMBEBIDO",
                    "operaciones": [
                      "SELECT",
                      "UPDATE"
                    ]
                  },
                  {
                    "tipoAcceso": "DINAMICO",
                    "operaciones": [
                      "DELETE",
                      "INDETERMINADO"
                    ]
                  }
                ]
              }
            ]
          }
        ]
      }
      ```

    Mismo caso con -a (observa que ahora aparece "PL-204.CBL", con "tablas": [])
      ``` json
       python infoPgm.py -c "c:\desa\fuentes" -t "ETAPA" -a
      {
        "configuracion": {
          "grupoTablas": "ETAPA",
          "grupoPgms": "Todos",
          "carpetaFuentes": "c:\\desa\\fuentes",
          "modoRespuesta": "Todos"
        },
        "programas": [
          {
            "archivo": "PL-203.CBL",
            "ultimaModif": "25/03/2026 15:30:10",
            "tablas": [
              {
                "tablaSQL": "ETAPA",
                "indiceReferencia": "XFD",
                "tablaCobol": "AR-ETAPA",
                "archivoXFD": "etapa.xfd",
                "Accesos": [
                  {
                    "tipoAcceso": "NATIVO",
                    "operaciones": [
                      "OPEN",
                      "READ",
                      "WRITE",
                      "REWRITE",
                      "DELETE"
                    ]
                  }
                ]
              }
            ]
          },
          {
            "archivo": "PL-204.CBL",
            "ultimaModif": "02/02/2026 09:12:40",
            "tablas": []
          }
        ]
      }
      ```

    Mismo caso con -u (solo queda "PL-204.CBL", que es el único sin tablas asociadas)
      ``` json
       python infoPgm.py -c "c:\desa\fuentes" -t "ETAPA" -u
      {
        "configuracion": {
          "grupoTablas": "ETAPA",
          "grupoPgms": "Todos",
          "carpetaFuentes": "c:\\desa\\fuentes",
          "modoRespuesta": "Solo programas sin tablas asociadas"
        },
        "programas": [
          {
            "archivo": "PL-204.CBL",
            "ultimaModif": "02/02/2026 09:12:40",
            "tablas": []
          }
        ]
      }
      ```

# Salidas - cacheIdxCBL.json
* Se graba en la carpeta definida en [CARPETA_INPUTS] del .env, con nombre fijo "cacheIdxCBL.json"
* Objeto raíz con tres propiedades, en este orden: "configuracion", "cantidadPgm" y "programas"
* "configuracion" : objeto con las propiedades :
  * "carpetaFuentes" : path absoluto resuelto de la carpeta indicada en -c (de donde se leyeron los programas)
  * "fechaCreacion" : fecha y hora de creación del archivo, mismo formato que "ultimaModif"
* "cantidadPgm" : cantidad de programas listados en "programas" (equivale a la longitud de ese array)
* "programas" : array con un objeto por cada .CBL/.cbl de la carpeta -c (todos, sin aplicar ningún filtro de tablas ni de programas), en el mismo orden que en "Orden de salida". Cada objeto tiene las propiedades :
  * "archivo" : nombre del archivo .CBL (sin path)
  * "ultimaModif" : fecha de última modificación del archivo (ver "ultimaModif")
  * "tamanio" : tamaño del archivo en bytes

Ejemplo:
  ``` json
  {
    "configuracion": {
      "carpetaFuentes": "c:\\desa\\fuentes",
      "fechaCreacion": "2026/12/18T10:00:00"
    },
    "cantidadPgm": 2,
    "programas": [
      {
        "archivo": "PL-203.CBL",
        "ultimaModif": "2026/03/25T15:30:10",
        "tamanio": 48213
      },
      {
        "archivo": "PL-204.CBL",
        "ultimaModif": "2026/02/02T09:12:40",
        "tamanio": 12044
      }
    ]
  }
  ```

# Salidas - cacheInfCBL.json
* Se graba en la carpeta definida en [CARPETA_INPUTS] del .env, con nombre fijo "cacheInfCBL.json"
* Contiene exactamente el mismo JSON que se mostraría por consola si se ejecutara el script con -a (sin -t/-l/-p/-pl, todas las tablas y todos los programas, formato y contenido idénticos a los descriptos en "Salidas" para el modo -a)

# Salidas - resumen por consola con -i
* Con -i, en vez del JSON de resultado de tablas, se muestra por consola un único objeto JSON (pretty-printed, 2 espacios) con las propiedades, en este orden :
  * "archivosGenerados" : array con un objeto por cada archivo generado (siempre los dos, en este orden: cacheIdxCBL.json, cacheInfCBL.json), con las propiedades :
    * "archivo" : nombre del archivo generado
    * "path" : path absoluto del archivo generado
  * "inicio" : fecha y hora de inicio de la ejecución, mismo formato que "ultimaModif"
  * "fin" : fecha y hora de fin de la ejecución (al terminar de grabar ambos archivos), mismo formato que "ultimaModif"

Ejemplo:
  ``` json
   python infoPgm.py -c "c:\desa\fuentes" -i
  {
    "archivosGenerados": [
      {
        "archivo": "cacheIdxCBL.json",
        "path": "D:\\ProyectosAGD\\ReqMauro\\Inputs\\cacheIdxCBL.json"
      },
      {
        "archivo": "cacheInfCBL.json",
        "path": "D:\\ProyectosAGD\\ReqMauro\\Inputs\\cacheInfCBL.json"
      }
    ],
    "inicio": "2026/12/18T10:00:00",
    "fin": "2026/12/18T10:00:05"
  }
  ```

# Salidas - Observaciones
* Propiedad opcional dentro de "configuracion" del JSON de resultado (sin -i) : solo se incluye en los casos "no apto" o "apto y no vigente" de "Uso de índice de programas"; si no hay nada que observar (caso "apto y vigente", o directamente no hay índice que considerar porque sí se usó -i), no se incluye la propiedad
* Texto cuando "no apto" (se leyó la carpeta completa, sin índice utilizable) :
  `"El proceso se ejecutó leyendo todos los programas desde la carpeta de fuentes. Es correcto pero no eficiente: generar el índice con 'python infoPgm.py -c ... -i' permitiría agilizar las próximas consultas."`
* Texto cuando "apto y no vigente" (se usó el índice existente, pero no coincide con el estado actual de la carpeta) :
  `"Los datos surgen del índice existente (Inputs/cacheInfCBL.json), que podría estar desactualizado o incompleto respecto a los fuentes actuales. Se recomienda regenerarlo con 'python infoPgm.py -c ... -i'."`
