# Rol
Sos un Ingeniero de Software Senior experto en Python.

# Objetivo
Crear un script de Python de alta precisión llamado infoTabla.py que, dada una o varias tablas SQL (o todas las conocidas), busque su registro COBOL equivalente en el índice generado por IndiceXFD.py y recorra una carpeta de fuentes .CBL para detectar e informar en qué programas se usa cada tabla, distinguiendo acceso nativo COBOL y SQL embebido (directo o armado dinámicamente con STRING), y qué operación se realiza en cada caso. Es el mismo tipo de análisis que infoPgm.py, pero la salida se agrupa por tabla en lugar de por programa.

Para acelerar las consultas, infoTabla.py puede aprovechar el cache de programas ("cacheIdxCBL.json"/"cacheInfCBL.json") generado por `infoPgm.py -i`, invirtiendo su agrupación (de programa→tablas a tabla→programas) en lugar de releer y reprocesar los fuentes. infoTabla.py **no genera** ese cache: no incorpora ningún flag equivalente a `-i` de infoPgm.py, solo lo consume si ya existe y está vigente.

# Parámetros iniciales
Incorporar parámetros desde archivo .env referenciando las variables de la forma:[VARIABLE]

# Entradas
Opción obligatoria
* Carpeta contenedora de fuentes COBOL :
  - Flag : -c
  - Argumento : path de la carpeta a recorrer.
  - Ejemplos :
```
      python infoTabla.py -c "c:\desa\fuentes"
```

Opciones opcionales (selección de tablas a buscar; -t y -l son excluyentes entre sí)
* Nombre de una única tabla SQL :
  - Flag : -t
  - Argumento : nombre de la tabla SQL a analizar.
  - Ejemplos :
```
      python infoTabla.py -c "c:\desa\fuentes" -t "ETAPA"
```
* Archivo de texto con lista de tablas SQL :
  - Flag : -l
  - Argumento : path+nombre de un archivo de texto plano con una tabla SQL por línea (se ignoran líneas vacías).
  - Ejemplos :
```
      python infoTabla.py -c "c:\desa\fuentes" -l "tablas.txt"
      python infoTabla.py -c "c:\desa\fuentes" -l "c:\desa\tablas.txt"
```
* Si no se indica -t ni -l : se analizan todas las tablas conocidas (ver "Reglas de búsqueda en índices" y "Selección de tablas sin -t/-l")

Opciones opcionales (selección de programas a procesar; -p y -pl son excluyentes entre sí)
* Nombre de un único programa a procesar :
  - Flag : -p
  - Argumento : nombre de un archivo fuente dentro de la carpeta indicada con -c, con o sin extensión .CBL (si no se indica extensión, se asume .CBL).
  - Ejemplos :
```
      python infoTabla.py -c "c:\desa\fuentes" -t "ETAPA" -p "PL-203"
      python infoTabla.py -c "c:\desa\fuentes" -t "ETAPA" -p "PL-203.CBL"
```
* Archivo de texto con lista de programas a procesar :
  - Flag : -pl
  - Argumento : path+nombre de un archivo de texto plano con un nombre de programa por línea (con o sin extensión .CBL; si no se indica extensión, se asume .CBL). Se ignoran líneas vacías.
  - Ejemplos :
```
      python infoTabla.py -c "c:\desa\fuentes" -t "ETAPA" -pl "programas.txt"
      python infoTabla.py -c "c:\desa\fuentes" -t "ETAPA" -pl "c:\desa\programas.txt"
```
* Si no se indica -p ni -pl : se procesan todos los .CBL/.cbl de -c

Opciones opcionales (filtro de salida; -a y -u son excluyentes entre sí)
* Incluir en el resultado todas las tablas, aunque no tengan programas asociados :
  - Flag : -a
  - Argumento : ninguno (flag booleano)
  - Ejemplos :
```
      python infoTabla.py -c "c:\desa\fuentes" -t "ETAPA" -a
      python infoTabla.py -c "c:\desa\fuentes" -l "tablas.txt" -a
```
* Incluir en el resultado únicamente las tablas sin programas asociados :
  - Flag : -u
  - Argumento : ninguno (flag booleano)
  - Ejemplos :
```
      python infoTabla.py -c "c:\desa\fuentes" -t "ETAPA" -u
      python infoTabla.py -c "c:\desa\fuentes" -l "tablas.txt" -u
```

# Reglas generales
* Respetar buenas prácticas Clean Code
* Variables autodescriptivas, priorizar nombres cortos
* Lógica simplificada y robusta
* Agregar comentarios que ayuden a entender la lógica
* La interpretación de los flags debe ser case-sensitive
* infoTabla.py no incorpora ningún flag equivalente a `-i` de infoPgm.py: nunca genera ni actualiza "cacheIdxCBL.json" ni "cacheInfCBL.json". Esos archivos se generan únicamente con `python infoPgm.py -c ... -i`
* Los archivos de texto/JSON generados como insumo para otro script (ej. `indiceXFD.json`, `indiceSQL.json`, `cacheIdxCBL.json`, `cacheInfCBL.json`) pueden haber sido creados por ejecución directa en consola (donde la redirección `>` de PowerShell suele generar UTF-16LE con BOM) o por un agente de IA escribiendo el archivo (normalmente UTF-8). Todo script que lea un archivo de este tipo debe detectar el encoding real (BOM UTF-16LE/BE, UTF-8 con o sin BOM) en vez de asumir uno fijo, para funcionar igual sin importar el origen de ejecución

# Reglas específicas
* Nombre del programa infoTabla.py
* Guardar en [CARPETA_PROYECTO]\Tools
* Se ejecutará desde un agente de IA
* Debe incorporar el contenido del archivo .env del proyecto
* Si el path no es absoluto, partir de la carpeta definida en [CARPETA_PROYECTO] de archivo .env
* Leer el índice de tablas-COBOL desde el path fijo [CARPETA_INPUTS]\indiceXFD.json (no se parametriza por flag)
* Leer el índice de tablas SQL desde el path fijo [CARPETA_INPUTS]\indiceSQL.json (no se parametriza por flag); a diferencia de infoPgm.py, este índice se consulta siempre, también cuando se indica -t o -l (ver "Selección de tablas con -t o -l")
* Si existen, leer el cache de programas desde los paths fijos [CARPETA_INPUTS]\cacheIdxCBL.json y [CARPETA_INPUTS]\cacheInfCBL.json (no se parametrizan por flag; ver "Uso del cache de programas")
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
* -p: si el programa resultante no existe en la carpeta -c, no se considera error; simplemente no se encuentra uso de la tabla en ningún programa (cada tabla analizada queda con "programas": [])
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
* Una tabla "no tiene programas asociados" cuando su propiedad "programas" queda como array vacío `[]`, sin importar su "indiceReferencia"
* Comportamiento por defecto (ni -a ni -u indicados): el array "tablas" de salida excluye las tablas sin programas asociados; solo se informan las que tienen al menos un programa
* Con -a: el array "tablas" de salida incluye todas las tablas analizadas (las de -t/-l, o la lista combinada del modo "todas las tablas"), tengan o no programas asociados
* Con -u: el array "tablas" de salida incluye únicamente las tablas sin programas asociados
* -a y -u no cambian **qué conjunto de tablas se analiza** (eso lo define -t/-l, o el modo "todas las tablas" si no se indica ninguno): solo cambian cuáles de esas tablas ya analizadas se incluyen en la salida según tengan o no programas asociados
* Cuando se usa el cache de programas (ver "Uso del cache de programas"), una tabla "no tiene programas asociados" simplemente porque no tiene entrada en el diccionario invertido de cacheInfCBL.json, en lugar de haberse confirmado releyendo los fuentes; el resultado es equivalente

# Reglas de búsqueda en índices
* Índice tablas-COBOL (indiceXFD.json) : objeto raíz con "configuracion" y "archivosXFD"; este último es el array de objetos con, al menos, "tablaSQL", "archivo", "archivoXFD" y "registro". Se indexa por "tablaSQL" en mayúsculas; si una tabla aparece más de una vez, se conserva la primera. Si el archivo no existe, se continúa sin datos de este índice (diccionario vacío)
* Índice tablas SQL (indiceSQL.json) : objeto raíz con "configuracion" y "tablasSQL"; este último es el array de objetos con, al menos, "tabla". Se indexa por "tabla" en mayúsculas; si una tabla aparece más de una vez, se conserva la primera. Si el archivo no existe, se continúa sin datos de este índice (diccionario vacío)
* Cache de programas (cacheIdxCBL.json / cacheInfCBL.json) : generados exclusivamente por `infoPgm.py -i`. Son opcionales y solo se usan para acelerar la obtención de "programas" por tabla, nunca para resolver "archivo"/"archivoXFD"/"indiceReferencia" (eso siempre sale de indiceXFD.json/indiceSQL.json). Ver "Uso del cache de programas"
* Los dos índices (indiceXFD.json, indiceSQL.json) se cargan una única vez por ejecución, se use o no el cache de programas

## Selección de tablas con -t o -l
Para cada tabla pedida (la de -t, o cada línea de -l):
* Se busca en indiceXFD.json por "tablaSQL" (sin distinguir mayúsculas/minúsculas); si hay coincidencia, se usan su "archivo" y "registro" (para nativo) y su "archivoXFD"; si hay más de una coincidencia, se toma la primera
* Se busca también, siempre (a diferencia de infoPgm.py), en indiceSQL.json por "tabla" (sin distinguir mayúsculas/minúsculas), independientemente de si hubo coincidencia en indiceXFD.json
* Con el resultado de ambas búsquedas se determina "indiceReferencia" (ver "indiceReferencia")
* Si no hubo coincidencia en indiceXFD.json (esté o no en indiceSQL.json), "archivo" y "archivoXFD" quedan null y solo se busca SQL embebido/dinámico (no se busca acceso nativo)

## Selección de tablas sin -t ni -l (modo "todas las tablas")
* Se arma una única lista de tablas candidatas, combinando ambos índices :
  - Primero todas las tablas de indiceXFD.json (con su "archivo", "registro" y "archivoXFD")
  - Luego las tablas de indiceSQL.json que no estén ya en indiceXFD.json (comparando "tabla" vs "tablaSQL" sin distinguir mayúsculas/minúsculas); para estas, "archivo" y "archivoXFD" quedan null
* Si una misma tabla (sin distinguir mayúsculas/minúsculas) está en ambos índices, prevalece la información de indiceXFD.json
* Para cada tabla de esta lista combinada se determina "indiceReferencia" según en cuál(es) de los dos índices está presente (ver "indiceReferencia")
* Si ninguno de los dos índices existe o no aportan tablas, la lista combinada queda vacía (no por eso deja de aplicarse la detección libre del punto siguiente)

## Detección libre de tablas no indexadas (solo modo "todas las tablas")
* Cuando el análisis se hace releyendo los fuentes (sin cache de programas utilizable, ver "Uso del cache de programas"): además de la lista combinada de índices, se detecta libremente, en cada programa, dentro de los bloques SQL ya aislados (embebido y dinámico), cualquier nombre que aparezca en posición de tabla (tras FROM/JOIN/UPDATE/INTO/MERGE, opcionalmente precedido de un calificador de esquema), sin exigir que esté en indiceXFD.json ni en indiceSQL.json
* Cuando el análisis se obtiene desde el cache de programas (cacheInfCBL.json): la detección libre no se repite; en su lugar, se incorporan a la lista de tablas a reportar los nombres de tabla que ya figuren en las entradas de cacheInfCBL.json (porque infoPgm.py los detectó libremente al generar el cache) y que no estén en indiceXFD.json ni en indiceSQL.json
* En ambos casos, para estas tablas "archivo" y "archivoXFD" quedan en null e "indiceReferencia" es "Desconocido"; nunca se busca acceso nativo para ellas
* Un nombre ya presente en la lista combinada de índices no se duplica como detección libre (prevalece su entrada de índice)
* Esta detección libre solo aplica en el modo sin -t ni -l; si se indicó -t o -l, solo se busca la tabla o lista de tablas pedida, sin detección libre adicional

## indiceReferencia
Propiedad que informa en cuál(es) de los dos índices de tablas aparece cada tabla analizada, sin importar el modo de selección (-t, -l o "todas las tablas"):
* `"XFD/SQL"` : la tabla está en indiceXFD.json y en indiceSQL.json
* `"XFD"` : la tabla está solo en indiceXFD.json
* `"SQL"` : la tabla está solo en indiceSQL.json
* `"Desconocido"` : la tabla no está en ninguno de los dos índices (solo puede ocurrir en el modo "todas las tablas", vía detección libre; ver "Detección libre de tablas no indexadas")

## Desambiguación de tablaCobol repetido
Puede ocurrir que dos o más tablas distintas (ej. ETAPA y ETAPAS) compartan el mismo "archivo"/"registro" COBOL en indiceXFD.json (mismo archivo/registro COBOL). Esto solo puede afectar el resultado cuando se analiza releyendo los fuentes (sin cache de programas utilizable; con cache, ver más abajo). En ese caso, para cada programa donde se detecte coincidencia de más de una de esas tablas, se debe desambiguar cuál es la realmente usada :
* Se verifica, para cada una, si el nombre base de su "archivoXFD" (sin la extensión .xfd) aparece como miembro de un COPY en ese programa (ej. `COPY "ETAPA.SEL".` o `COPY "ETAPA.CPY".` confirman la tabla ETAPA), sin distinguir mayúsculas/minúsculas
* Si una sola queda confirmada, se conserva ese programa solo en "programas" de esa tabla (se descarta de las demás del grupo, solo para ese programa)
* Si ninguna queda confirmada, se descarta ese programa de "programas" de todas las tablas del grupo (no de la tabla en sí, que puede seguir teniendo otros programas)
* Las tablas que no comparten "archivo"/"registro" COBOL con ninguna otra no se ven afectadas por esta regla
* Esta desambiguación aplica en cualquier modo de selección de tablas (-t, -l o "todas las tablas")
* Cuando el resultado se obtiene desde el cache de programas (cacheInfCBL.json), esta desambiguación ya viene resuelta (fue aplicada por infoPgm.py al generar el cache) y no se vuelve a aplicar

# Uso del cache de programas (cacheIdxCBL.json / cacheInfCBL.json)
infoTabla.py no genera estos archivos (no incorpora flag -i): se generan exclusivamente con `python infoPgm.py -c ... -i`. Si existen y están vigentes para la carpeta -c de esta ejecución, infoTabla.py los usa para evitar releer y reprocesar todos los .CBL, invirtiendo su agrupación por programa a una agrupación por tabla. Este chequeo se hace antes de iniciar el análisis, para cualquier combinación de -t/-l/-p/-pl/-a/-u.

## Determinación de "apto"
* Antes de leer los .CBL de -c, buscar el archivo [CARPETA_INPUTS]\cacheIdxCBL.json
* Se considera "apto" cuando se cumplen todas estas condiciones:
  - Inputs\cacheIdxCBL.json existe
  - Su "configuracion.carpetaFuentes" coincide (path absoluto resuelto, sin distinguir mayúsculas/minúsculas) con la carpeta -c de esta ejecución
  - Inputs\cacheInfCBL.json también existe
* Si no se cumple alguna condición, se considera "no apto"

## Determinación de "vigente" (solo si es "apto")
* Se arma la lista "archivos": todos los .CBL de -c, filtrados por -p/-pl si se indicó alguno (igual que el resto del guion)
* Por cada nombre de esa lista "archivos", se busca su entrada en cacheIdxCBL.json (por "archivo", sin distinguir mayúsculas/minúsculas)
* Se considera "vigente" cuando se cumple, para absolutamente todos los archivos de "archivos" :
  - Existe una entrada correspondiente en cacheIdxCBL.json (no falta ninguno)
  - La "ultimaModif" registrada en cacheIdxCBL.json coincide exactamente con la fecha de última modificación actual del archivo en disco
* Si falta la entrada de algún archivo, o alguna fecha no coincide, se considera "no vigente"

## Comportamiento según el resultado
* **No apto** : se ejecuta el procesamiento normal, leyendo y analizando cada .CBL de "archivos" desde la carpeta -c (ver "Estrategia de procesamiento (rendimiento)" y las reglas de búsqueda). Se agrega en "parametros" la propiedad "Observaciones" indicando que el proceso fue correcto pero no eficiente, y sugiriendo generar el cache con `infoPgm.py -i` (ver "Salidas - Observaciones")
* **Apto y vigente** : en lugar de leer y procesar los .CBL desde la carpeta, se obtienen los resultados invirtiendo cacheInfCBL.json (ver "Inversión de cacheInfCBL.json"). No se agrega "Observaciones"
* **Apto y no vigente** : igual que el punto anterior (se invierte cacheInfCBL.json en lugar de leer la carpeta), pero se agrega en "parametros" la propiedad "Observaciones" indicando que el cache puede estar desactualizado (ver "Salidas - Observaciones")

## Inversión de cacheInfCBL.json (agrupar por tabla en lugar de por programa)
* Se recorre el array "programas" de cacheInfCBL.json, restringido a los que están en la lista "archivos" de esta ejecución (por nombre, sin distinguir mayúsculas/minúsculas)
* Por cada "tabla" dentro de cada programa considerado, se agrega una entrada `{"programa": <archivo del programa>, "Accesos": <Accesos de esa tabla en ese programa>}` en un diccionario auxiliar indexado por "tablaSQL" en mayúsculas
* Para cada tabla a informar (la de -t/-l, o la lista combinada del modo "todas las tablas", incluida la detección libre vía cache, ver "Detección libre de tablas no indexadas"), se busca su entrada en este diccionario (sin distinguir mayúsculas/minúsculas) y se usa tal cual como su "programas"; si la tabla no tiene entrada (ningún programa la usa), su "programas" queda en `[]`
* "archivo", "archivoXFD" e "indiceReferencia" de cada tabla se resuelven siempre contra indiceXFD.json/indiceSQL.json (ver "Selección de tablas con -t o -l" / "Selección de tablas sin -t/-l"), nunca desde el cache de programas
* Dentro de cada tabla, el orden de "programas" es el orden en que aparecen en cacheInfCBL.json (ya vienen en orden alfabético de archivo)
* La desambiguación de tablaCobol repetido ya viene resuelta en cacheInfCBL.json (fue aplicada por infoPgm.py al generarlo); no se vuelve a aplicar

# Estrategia de procesamiento (rendimiento)
Esta sección (y las reglas de búsqueda que siguen) solo aplica cuando el cache de programas no es utilizable ("no apto", ver "Uso del cache de programas"); si es "apto" (vigente o no), el resultado sale de invertir cacheInfCBL.json, sin releer los fuentes.

La carpeta -c puede contener miles de fuentes y la lista -l cientos de tablas. El orden de los bucles es obligatorio: **el bucle externo recorre los programas y el interno las tablas**, nunca al revés. Cada archivo .CBL se lee y se preprocesa una única vez por ejecución, sin importar cuántas tablas se analicen.

* **Paso 1 - Preparar las tablas (una sola vez):**
  - Cargar indiceXFD.json e indiceSQL.json una única vez cada uno
  - Armar la lista de tablas a analizar: las de -t/-l (con su "indiceReferencia"), o la lista combinada de ambos índices si no se indicó -t ni -l
  - En lugar de precompilar una expresión regular por tabla, armar un solo patrón combinado (alternativa de todos los nombres conocidos) por cada necesidad: uno por cada verbo de acceso nativo (OPEN/READ/START/DELETE sobre los "archivo"; WRITE/REWRITE sobre los "registro") y uno para detectar cualquier tabla conocida en texto SQL (FROM/JOIN/UPDATE/INTO/MERGE). Esto evita recorrer el texto completo del programa una vez por cada tabla: se recorre una vez por patrón combinado, sin importar cuántas tablas haya
* **Paso 2 - Preprocesar cada programa (una sola vez por archivo):** por cada .CBL a procesar (después de aplicar -p o -pl):
  - Leerlo del disco una única vez
  - Quitar las líneas comentadas
  - Generar el texto con los bloques EXEC SQL blanqueados (para acceso nativo)
  - Extraer y clasificar los bloques EXEC SQL: descartar los de control y, en cada bloque de datos, dejar el verbo principal y el texto a analizar
  - Extraer, en una sola pasada por el programa, las variables usadas en sentencias PREPARE...FROM o EXECUTE IMMEDIATE (en lugar de volver a recorrer el programa completo por cada bloque STRING encontrado)
  - Extraer los bloques STRING...END-STRING asociados a un PREPARE/EXECUTE IMMEDIATE (usando el resultado anterior para decidir, por simple pertenencia, si corresponden a una sentencia dinámica), con sus variantes "con frontera" y "sin frontera" y su verbo
  - Extraer los nombres base de los miembros COPY del programa (ver "Desambiguación de tablaCobol repetido")
  - Con los patrones combinados del Paso 1, extraer también aquí (una sola vez por programa) qué identificadores aparecen con cada verbo de acceso nativo y qué tablas conocidas aparecen en los bloques SQL
  - Si no se indicó -t ni -l, aplicar también aquí la detección libre de tablas no indexadas (ver "Detección libre de tablas no indexadas")
  - Ninguno de estos resultados depende de una tabla puntual, por eso se calculan antes de recorrer la lista de tablas a analizar
* **Paso 3 - Evaluar las tablas sobre el programa preprocesado:** con el programa ya preprocesado, recorrer todas las tablas a analizar (las de -t/-l, la lista combinada, y las detectadas libremente). Para cada una, el acceso nativo y el SQL embebido/dinámico salen por simple consulta sobre lo ya extraído en el Paso 2 (sin volver a recorrer el texto por tabla)
* **Paso 4 - Acumular resultados:**
  - Ir agregando las coincidencias en una estructura por tabla, creada en el Paso 1 (y ampliada, en modo "todas las tablas", con cada nombre nuevo que aparezca por detección libre)
  - Antes de agregar un programa a "programas" de una tabla, aplicar la desambiguación de "archivo"/"registro" COBOL repetido entre tablas del mismo grupo (ver "Desambiguación de tablaCobol repetido")
  - Al terminar todos los programas, armar la salida respetando el orden de las tablas (ver "Orden de salida")
* **Liberar memoria:** no mantener en memoria el texto de todos los programas a la vez; se procesa un programa por vez y se descarta su texto antes de pasar al siguiente
* El resultado debe ser idéntico al que se obtendría analizando cada tabla por separado; esta estrategia solo cambia el rendimiento, no las reglas de detección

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
* Por cada archivo .CBL donde se detecte al menos una coincidencia, registrar la lista de operaciones distintas encontradas (sin duplicados): OPEN, CLOSE, READ, START, DELETE, WRITE, REWRITE

# Reglas de búsqueda - SQL embebido directo
* Aislar los bloques de texto entre `EXEC SQL` y `END-EXEC` (sin distinguir mayúsculas/minúsculas)
* Descartar bloques de control que no son operaciones de datos: OPEN/FETCH/CLOSE de cursor, COMMIT, ROLLBACK, WHENEVER, INCLUDE, BEGIN/END DECLARE SECTION
* Si el bloque es `DECLARE <cursor> CURSOR FOR <select...>`, analizar el texto a partir de la palabra `FOR` como si fuera el cuerpo de un SELECT
* Determinar el verbo principal del bloque según la primera palabra clave de datos presente: SELECT (incluye variantes con WITH), UPDATE, INSERT, DELETE, MERGE
* Dentro del texto de ese verbo, buscar el nombre de cada tabla a analizar como palabra completa (sin distinguir mayúsculas/minúsculas), ya sea luego de FROM, JOIN, UPDATE, INTO o MERGE [INTO], opcionalmente precedido de un calificador de esquema (ej. `dbo.`)
* Si la tabla aparece, registrar esa operación para el archivo .CBL correspondiente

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

# Orden de salida
* "tablas" : con -t/-l, en el orden pedido; sin ninguno (modo "todas las tablas"), orden alfabético por "tablaSQL" (índices + detección libre)
* "programas" dentro de cada tabla :
  - Sin cache de programas (análisis propio) : en el orden en que se recorrieron los archivos de -c (orden alfabético de listado de la carpeta), filtrados según -p/-pl si corresponde
  - Con cache de programas (ver "Inversión de cacheInfCBL.json") : en el orden en que aparecen en cacheInfCBL.json (ya alfabético por archivo)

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

  Generar salida json por consola con los siguientes Requisitos estrictos:
  * **Formato visual:** El JSON debe estar formateado (pretty-printed) utilizando estrictamente 2 espacios de indentación por nivel. No uses tabulaciones ni 4 espacios.
  * Se crea un solo objeto raíz con dos propiedades, en este orden: "parametros" y "tablas"
  * "parametros" : objeto que informa cómo se hizo la solicitud, con las propiedades :
    * "grupoTablas" : con -t, el nombre de tabla indicado; con -l, el path absoluto resuelto del archivo de lista de tablas; si no se indicó ninguna de las dos, el string "Todos"
    * "grupoPgms" : con -p, el nombre de programa indicado; con -pl, el path absoluto resuelto del archivo de lista de programas; si no se indicó ninguna de las dos, el string "Todos"
    * "carpetaFuentes" : el path absoluto resuelto de la carpeta indicada en -c
    * "modoRespuesta" : con -a, el string "Todos"; con -u, el string "Solo tablas sin programas asociados"; si no se indicó -a ni -u, el string "Solo tablas con programas asociados"
    * "Observaciones" (opcional) : solo se incluye cuando corresponde según "Uso del cache de programas" (caso "no apto" o "apto y no vigente"); ver "Salidas - Observaciones". Si no hay nada que observar, no se incluye la propiedad
  * "tablas" : array con un objeto por cada tabla analizada que corresponda incluir según -a/-u (ver "Reglas específicas opción -a y -u"): por defecto (sin -a ni -u) solo las tablas con al menos un programa asociado; con -a, todas las tablas analizadas; con -u, solo las que no tienen programas asociados. Sin el filtro, con -t ese array tendría un único elemento; con -l, un elemento por cada tabla distinta del archivo, en el mismo orden en que aparecen; sin -t ni -l, un elemento por cada tabla de la lista combinada de índices más las detectadas libremente
  * Las propiedades no solicitadas no deben incluirse.
  * Cada objeto del array "tablas" tiene las propiedades siguientes :
    * "tablaSQL" : nombre de tabla SQL (el indicado por -t, la línea correspondiente del archivo -l, o el nombre resuelto en modo "todas las tablas")
    * "indiceReferencia" : "XFD/SQL" / "XFD" / "SQL" / "Desconocido", según en cuál(es) de los dos índices aparece (ver "indiceReferencia")
    * "archivo" : nombre de archivo COBOL encontrado en indiceXFD.json, o null si no se encontró
    * "archivoXFD" : nombre del archivo .xfd correspondiente, o null si no se encontró
    * "programas" : array con un objeto por cada archivo .CBL donde se detectó uso de la tabla, con las propiedades :
      * "programa" : nombre del archivo .CBL (sin path)
      * "Accesos" : array con un objeto por cada tipo de acceso detectado en ese programa ("NATIVO", "EMBEBIDO" y/o "DINAMICO"), en ese orden. Si un tipo de acceso no fue encontrado, no se incluye su objeto. Cada objeto tiene las propiedades :
        * "tipoAcceso" : "NATIVO" / "EMBEBIDO" / "DINAMICO"
        * "operaciones" : array con las operaciones detectadas para ese tipo de acceso, sin duplicados. En "DINAMICO" puede incluir "INDETERMINADO" cuando no se pudo determinar el verbo SQL

    Ejemplo del formato esperado (comportamiento por defecto, -t "ETAPA")
      ``` json
       python infoTabla.py -c "c:\desa\fuentes" -t "ETAPA"
      {
        "parametros": {
          "grupoTablas": "ETAPA",
          "grupoPgms": "Todos",
          "carpetaFuentes": "c:\\desa\\fuentes",
          "modoRespuesta": "Solo tablas con programas asociados"
        },
        "tablas": [
          {
            "tablaSQL": "ETAPA",
            "indiceReferencia": "XFD/SQL",
            "archivo": "AR-ETAPA",
            "archivoXFD": "etapa.xfd",
            "programas": [
              {
                "programa": "PL-203.CBL",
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

    Mismo caso con -a (observa que ahora aparece "AUDITOR", con "programas": [] e "indiceReferencia": "SQL" porque solo está en indiceSQL.json)
      ``` json
       python infoTabla.py -c "c:\desa\fuentes" -l "tablas.txt" -a
      {
        "parametros": {
          "grupoTablas": "c:\\desa\\fuentes\\tablas.txt",
          "grupoPgms": "Todos",
          "carpetaFuentes": "c:\\desa\\fuentes",
          "modoRespuesta": "Todos"
        },
        "tablas": [
          {
            "tablaSQL": "ETAPA",
            "indiceReferencia": "XFD/SQL",
            "archivo": "AR-ETAPA",
            "archivoXFD": "etapa.xfd",
            "programas": [
              {
                "programa": "PL-203.CBL",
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
          },
          {
            "tablaSQL": "AUDITOR",
            "indiceReferencia": "SQL",
            "archivo": null,
            "archivoXFD": null,
            "programas": []
          }
        ]
      }
      ```

    Mismo caso con -u (solo queda "AUDITOR", que es la única sin programas asociados)
      ``` json
       python infoTabla.py -c "c:\desa\fuentes" -l "tablas.txt" -u
      {
        "parametros": {
          "grupoTablas": "c:\\desa\\fuentes\\tablas.txt",
          "grupoPgms": "Todos",
          "carpetaFuentes": "c:\\desa\\fuentes",
          "modoRespuesta": "Solo tablas sin programas asociados"
        },
        "tablas": [
          {
            "tablaSQL": "AUDITOR",
            "indiceReferencia": "SQL",
            "archivo": null,
            "archivoXFD": null,
            "programas": []
          }
        ]
      }
      ```

# Salidas - Observaciones
* Propiedad opcional dentro de "parametros" : solo se incluye en los casos "no apto" o "apto y no vigente" de "Uso del cache de programas"; si no hay nada que observar (caso "apto y vigente", o directamente no existe cache de programas que considerar y por eso se leyó la carpeta... ver más abajo), no se incluye la propiedad
* Texto cuando "no apto" (se leyó la carpeta completa, sin cache de programas utilizable) :
  `"El proceso se ejecutó leyendo todos los programas desde la carpeta de fuentes. Es correcto pero no eficiente: generar el cache con 'python infoPgm.py -c ... -i' permitiría agilizar las próximas consultas."`
* Texto cuando "apto y no vigente" (se usó el cache existente, pero no coincide con el estado actual de la carpeta) :
  `"Los datos surgen del cache existente (Inputs/cacheInfCBL.json), que podría estar desactualizado o incompleto respecto a los fuentes actuales. Se recomienda regenerarlo con 'python infoPgm.py -c ... -i'."`
