# Instructivo - infoPgm.py

## Objetivo
`infoPgm.py` recibe una carpeta de fuentes COBOL (y, opcionalmente, un subconjunto de programas y/o de tablas) y detecta, por cada programa, qué tablas SQL usa, distinguiendo:
* **Acceso nativo COBOL** (OPEN, CLOSE, READ, START, DELETE, WRITE, REWRITE sobre el registro COBOL equivalente). `OPEN` y `CLOSE` detectan el archivo en cualquier posición de su lista, incluso cuando `OPEN` combina varios modos (INPUT/OUTPUT/I-O/EXTEND) en una sola sentencia partida en varios renglones.
* **SQL embebido directo** (bloques `EXEC SQL ... END-EXEC`), y uso cierto de SQL dinámico.
* **SQL dinámico dudoso** armado con `STRING` e invocado con `PREPARE`/`EXECUTE IMMEDIATE`, cuando no se puede determinar con certeza el verbo SQL o si la tabla quedó partida entre dos literales por una variable intercalada. Todo el análisis se resuelve en Python, sin servicios externos ni IA.

Es el mismo análisis que `infoTabla.py`, pero el resultado se agrupa por **programa** en lugar de por tabla.

El resultado se entrega como JSON por consola.

## Ubicación
```
[CARPETA_PROYECTO]\Tools\infoPgm.py
```

## Requisitos previos
1. Python 3 instalado (no usa paquetes externos).
2. Archivo `.env` en la raíz del proyecto (`[CARPETA_PROYECTO]\.env`) con al menos:
   ```
   CARPETA_PROYECTO=D:\ProyectosAGD\ReqMauro
   CARPETA_DATOS=D:\ProyectosAGD\ReqMauro\Workspace
   CARPETA_INPUTS=${CARPETA_PROYECTO}\Inputs
   ```
3. Los índices `[CARPETA_INPUTS]\indiceXFD.json` y `[CARPETA_INPUTS]\indiceSQL.json` deben existir previamente (se generan con `IndiceXFD.py` y `BuscaCampoSQL.py`, ver sus instructivos). Sus rutas son **fijas**: no se pasan por flag, siempre se leen de `CARPETA_INPUTS` (por defecto, carpeta `Inputs` del proyecto, si la variable no está definida). `indiceSQL.json` se consulta siempre, también con `-t`/`-l` puntual (solo para determinar `indiceReferencia`, ver más abajo; no cambia `tablaCobol`/`archivoXFD` ni la detección de accesos).
   * Sin `indiceXFD.json`: `infoPgm.py` igual funciona, pero no podrá resolver el registro COBOL ni detectar accesos nativos.
   * Sin `indiceSQL.json`: igual funciona; solo se pierde parte de `indiceReferencia` y el enriquecimiento del modo sin `-t`/`-l` (la detección libre de tablas no indexadas sigue aplicando, ver más abajo).

## Sintaxis
```
python infoPgm.py -c "carpeta_fuentes"
python infoPgm.py -c "carpeta_fuentes" -t "NOMBRE_TABLA"
python infoPgm.py -c "carpeta_fuentes" -l "archivo_lista_tablas.txt"
python infoPgm.py -c "carpeta_fuentes" -p "NOMBRE_PROGRAMA"
python infoPgm.py -c "carpeta_fuentes" -pl "archivo_lista_programas.txt"
python infoPgm.py -c "carpeta_fuentes" -a
python infoPgm.py -c "carpeta_fuentes" -u
python infoPgm.py -c "carpeta_fuentes" -i
```
Los flags pueden combinarse (ej. `-t` junto con `-pl`, o `-l` junto con `-p`, etc.), salvo `-i` (ver más abajo).

## Flags

| Flag | Obligatorio | Descripción |
|------|-------------|-------------|
| `-c` | Sí | Carpeta que contiene los fuentes `.CBL`/`.cbl` a analizar (no recorre subcarpetas). |
| `-t` | No (excluyente con `-l`) | Nombre de una única tabla SQL a analizar, entre comillas dobles. |
| `-l` | No (excluyente con `-t`) | Path a un archivo de texto plano con una tabla SQL por línea. Se ignoran líneas vacías y se deduplican tablas repetidas (sin distinguir mayúsculas/minúsculas). |
| `-p` | No (excluyente con `-pl`) | Nombre de un único programa dentro de `-c` a procesar, con o sin extensión `.CBL` (si falta, se asume `.CBL`). Si no existe en `-c`, no es error: el resultado queda sin ese programa. |
| `-pl` | No (excluyente con `-p`) | Path a un archivo de texto plano con un nombre de programa por línea (con o sin extensión `.CBL`). Se ignoran líneas vacías, se deduplican programas repetidos (sin distinguir mayúsculas/minúsculas) y los que no existan en `-c` simplemente se ignoran (no es error). |
| `-a` | No (excluyente con `-u`) | Flag booleano (sin argumento). Incluye en el resultado todos los programas procesados, tengan o no tablas asociadas. |
| `-u` | No (excluyente con `-a`) | Flag booleano (sin argumento). Incluye en el resultado únicamente los programas sin tablas asociadas. |
| `-i` | No (excluyente con `-t`, `-l`, `-p`, `-pl` y `-u`) | Flag booleano (sin argumento). Genera/actualiza el inventario de programas (`cacheIdxCBL.json` y `cacheInfCBL.json`) en vez de mostrar el JSON de tablas. Ver "Modo índice (-i)". |

Reglas:
* Los flags son **case-sensitive** (`-t`, `-l`, `-c`, `-p`, `-pl`, `-a`, `-u`, `-i` en minúscula).
* `-t` y `-l` son opcionales y mutuamente excluyentes entre sí. Si no se indica ninguno, se analizan **todas las tablas conocidas** en cada programa (ver "Selección de tablas sin -t/-l").
* `-p` y `-pl` son opcionales y mutuamente excluyentes entre sí. Si no se indica ninguno, se procesan todos los `.CBL`/`.cbl` de `-c`.
* `-a` y `-u` son opcionales y mutuamente excluyentes entre sí.
* `-i` no puede combinarse con `-t`, `-l`, `-p`, `-pl` ni `-u` (error si se intenta). Combinado con `-a`, este último se ignora sin error.
* Si el path de `-c`, `-l` o `-pl` no es absoluto, se resuelve:
  - 1ra instancia: contra la carpeta definida en `CARPETA_DATOS` del `.env`.
  - 2da instancia: si `CARPETA_DATOS` no está definida, contra la carpeta desde donde se ejecuta el script.

## Selección de tablas sin -t/-l
Cuando no se indica `-t` ni `-l`, se arma una lista combinada de tablas candidatas:
1. Todas las tablas de `indiceXFD.json` (con su registro COBOL asociado).
2. Las tablas de `indiceSQL.json` que no estén ya en `indiceXFD.json` (comparando sin distinguir mayúsculas/minúsculas); para estas, no hay registro COBOL asociado (no se busca acceso nativo).

Esa lista combinada se busca en cada programa, igual que si se hubiera pasado con `-l`. Si una tabla está en ambos índices, prevalece la información de `indiceXFD.json`.

### Detección libre de tablas no indexadas
Además de la lista combinada de índices, en este mismo modo (sin `-t`/`-l`) `infoPgm.py` detecta libremente, dentro del SQL embebido y dinámico de cada programa, cualquier nombre que aparezca en posición de tabla (tras `FROM`/`JOIN`/`UPDATE`/`INTO`/`MERGE`), aunque no figure en ningún índice. Esto es necesario porque los índices (`indiceXFD.json`/`indiceSQL.json`) suelen cubrir solo un subconjunto de tablas, y un programa real puede usar muchas más.
* Para estas tablas, `tablaCobol` y `archivoXFD` quedan en `null` e `indiceReferencia` es `"Desconocido"` (no hay forma de saber el archivo/registro COBOL equivalente sin un índice); nunca se busca acceso nativo para ellas.
* Un nombre ya cubierto por la lista combinada de índices no se duplica.
* Esta detección libre **no aplica** si se usó `-t` o `-l`: en esos casos solo se informa la tabla (o lista de tablas) pedida explícitamente.

## indiceReferencia
Propiedad que informa en cuál(es) de los dos índices de tablas aparece cada tabla analizada, sin importar el modo de selección (`-t`, `-l` o "todas las tablas"), igual criterio que `infoTabla.py`:
* `"XFD/SQL"`: la tabla está en `indiceXFD.json` y en `indiceSQL.json`.
* `"XFD"`: la tabla está solo en `indiceXFD.json`.
* `"SQL"`: la tabla está solo en `indiceSQL.json`.
* `"Desconocido"`: la tabla no está en ninguno de los dos índices (solo ocurre en el modo "todas las tablas", vía detección libre).

## Modo índice (-i)
Pensado para acelerar ejecuciones posteriores sobre la misma carpeta `-c`, evitando releer y reprocesar todos los `.CBL` en cada consulta.

Con `-i` se generan dos archivos en `[CARPETA_INPUTS]` (se crea la carpeta si no existe):
* **`cacheIdxCBL.json`**: inventario de los `.CBL`/`.cbl` de `-c` (archivo, última modificación, tamaño).
* **`cacheInfCBL.json`**: el mismo resultado que se obtendría ejecutando el script en modo `-a` (todas las tablas, todos los programas).

En vez del JSON de tablas, se muestra por consola un resumen con los archivos generados y el tiempo de inicio/fin:
```json
{
  "archivosGenerados": [
    { "archivo": "cacheIdxCBL.json", "path": "D:\\ProyectosAGD\\ReqMauro\\Inputs\\cacheIdxCBL.json" },
    { "archivo": "cacheInfCBL.json", "path": "D:\\ProyectosAGD\\ReqMauro\\Inputs\\cacheInfCBL.json" }
  ],
  "inicio": "2026/12/18T10:00:00",
  "fin": "2026/12/18T10:00:05"
}
```

### Uso automático del índice en ejecuciones sin -i
Toda ejecución sin `-i` (con cualquier combinación de `-t`/`-l`/`-p`/`-pl`/`-a`/`-u`) verifica primero si existe un índice utilizable:
* **No apto** (falta algún archivo del índice, o corresponde a otra carpeta `-c`): se lee y procesa la carpeta completa como siempre. Se agrega `configuracion.Observaciones` avisando que es correcto pero no eficiente, y sugiriendo generar el índice con `-i`.
* **Apto y vigente** (el índice existe, es de esta misma carpeta, y la fecha de modificación de cada `.CBL` relevante coincide con la registrada): se usan los datos ya calculados de `cacheInfCBL.json` en lugar de releer los fuentes. No se agrega `Observaciones`.
* **Apto pero no vigente** (el índice existe y es de esta carpeta, pero algún `.CBL` cambió o no está registrado): igual se usan los datos de `cacheInfCBL.json`, pero se agrega `configuracion.Observaciones` avisando que el índice puede estar desactualizado y sugiriendo regenerarlo con `-i`.

En los tres casos el resultado mostrado respeta igual los flags `-t`/`-l`, `-p`/`-pl` y `-a`/`-u` de la ejecución.

## Ejemplos
```
python infoPgm.py -c "Workspace\Fuentes"
python infoPgm.py -c "Workspace\Fuentes" -t "ETAPA"
python infoPgm.py -c "Workspace\Fuentes" -l "Workspace\TXT\ListaTablas.txt"
python infoPgm.py -c "Workspace\Fuentes" -p "PL-203"
python infoPgm.py -c "Workspace\Fuentes" -pl "Workspace\TXT\ListaProgramas.txt"
python infoPgm.py -c "Workspace\Fuentes" -a
python infoPgm.py -c "Workspace\Fuentes" -u
python infoPgm.py -c "Workspace\Fuentes" -i
```

## Salida
JSON por consola (indentado con 2 espacios), con la estructura:
```json
{
  "configuracion": {
    "grupoTablas": "ETAPA",
    "grupoPgms": "Todos",
    "carpetaFuentes": "D:\\ProyectosAGD\\ReqMauro\\Workspace\\Fuentes",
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
            { "tipoAcceso": "NATIVO", "operaciones": ["OPEN", "READ"] },
            { "tipoAcceso": "EMBEBIDO", "operaciones": ["SELECT", "UPDATE"] },
            { "tipoAcceso": "DINAMICO", "operaciones": ["DELETE", "INDETERMINADO"] }
          ]
        }
      ]
    }
  ]
}
```
* `configuracion` informa cómo se hizo la solicitud:
  * `grupoTablas`: con `-t`, el nombre de tabla indicado; con `-l`, el path absoluto resuelto del archivo de lista de tablas; si no se indicó ninguna, `"Todos"`.
  * `grupoPgms`: con `-p`, el nombre de programa indicado; con `-pl`, el path absoluto resuelto del archivo de lista de programas; si no se indicó ninguno, `"Todos"`.
  * `carpetaFuentes`: el path absoluto resuelto de la carpeta indicada en `-c`.
  * `modoRespuesta`: `"Todos"` con `-a`, `"Solo programas sin tablas asociadas"` con `-u`, o `"Solo programas con tablas asociadas"` por defecto.
  * `Observaciones` (opcional, solo en ejecuciones sin `-i`): ver "Uso automático del índice en ejecuciones sin -i".
* `ultimaModif`: fecha y hora de última modificación del archivo `.CBL` en disco (hora local), formato `DD/MM/AAAA HH:MM:SS`.
* `indiceReferencia`: ver "indiceReferencia".
* `tablaCobol` y `archivoXFD` quedan en `null` si la tabla no se encontró en `indiceXFD.json`, o si fue detectada libremente (modo sin `-t`/`-l`, ver "Detección libre de tablas no indexadas"); en ambos casos tampoco se busca acceso nativo para esa tabla, solo SQL embebido/dinámico.
* `tablas` es un array vacío si no se detectó ninguna tabla en ese programa.
* `tipoAcceso` puede ser `NATIVO`, `EMBEBIDO` o `DINAMICO` (en ese orden; se omite el que no tenga coincidencias):
  * `EMBEBIDO`: SQL directo (`EXEC SQL`), y SQL dinámico donde la tabla se detectó con certeza.
  * `DINAMICO`: SQL dinámico dudoso — el verbo no pudo determinarse (`"INDETERMINADO"` entre las operaciones) o la tabla pudo haber quedado partida entre dos literales por una variable intercalada. No se repite en `DINAMICO` una operación ya confirmada en `EMBEBIDO` para esa misma tabla.
* Orden de `"tablas"` dentro de cada programa: si se usó `-t`/`-l`, el orden pedido; si no se indicó ninguno (modo "todas las tablas"), orden alfabético por `tablaSQL` (índices + detección libre).

Con `-i`, en lugar de este JSON se muestra el resumen descripto en "Modo índice (-i)".

### Desambiguación de `tablaCobol` repetido
Puede ocurrir que dos o más tablas distintas (ej. `ETAPA` y `ETAPAS`) compartan el mismo `tablaCobol` en `indiceXFD.json` (mismo archivo/registro COBOL). En ese caso, para un mismo programa, `infoPgm.py` desambigua cuál de ellas es la realmente usada:
* Verifica, para cada una, si el nombre base de su `archivoXFD` (sin la extensión `.xfd`) aparece como miembro de un `COPY` en el programa (ej. `COPY "ETAPA.SEL".` o `COPY "ETAPA.CPY".` confirman la tabla `ETAPA`), sin distinguir mayúsculas/minúsculas.
* Si una sola queda confirmada, se informa solo esa (se descartan las demás del grupo).
* Si ninguna queda confirmada, se descartan todas las del grupo para ese programa.
* Las tablas que no comparten `tablaCobol` con ninguna otra en el mismo programa no se ven afectadas. Esta regla aplica en cualquier modo (`-t`, `-l` o sin ninguno).

### Filtro de programas sin tablas asociadas (`-a` / `-u`)
Un programa "no tiene tablas asociadas" cuando su `tablas` queda como array vacío `[]`. Este filtro decide qué programas entran al array `"programas"` de salida; no cambia la detección de accesos:
* **Por defecto** (ni `-a` ni `-u`): el array `"programas"` excluye los programas sin tablas asociadas; solo se informan los que tienen al menos una tabla.
* **Con `-a`**: el array `"programas"` incluye todos los programas procesados, tengan o no tablas asociadas.
* **Con `-u`**: el array `"programas"` incluye únicamente los programas sin tablas asociadas.

## Errores posibles
El script termina con mensaje de error (stderr) y código de salida distinto de 0 si:
* Se repite algún flag.
* Falta `-c`.
* La carpeta de `-c` no existe o no contiene archivos `.CBL`/`.cbl`.
* Se indican `-t` y `-l` a la vez.
* El archivo de `-l` no existe (cuando se indicó `-l`).
* Se indican `-p` y `-pl` a la vez.
* El archivo de `-pl` no existe (cuando se indicó `-pl`).
* Se indican `-a` y `-u` a la vez.
* Se indica `-i` junto con `-t`, `-l`, `-p`, `-pl` o `-u`.
* Se indica un flag inválido.

## Notas
* Los fuentes `.CBL` se leen tolerando encodings legados (UTF-8 con fallback a Windows-1252).
* Las líneas comentadas (columna 7 = `*`) se ignoran en la detección.
* Por rendimiento, cada archivo `.CBL` se lee y preprocesa una única vez (sin importar cuántas tablas se analicen): el script recorre primero los programas y, por cada uno, evalúa todas las tablas a buscar. Si hay un índice de programas vigente (ver "Modo índice (-i)"), ni siquiera se releen los fuentes.
