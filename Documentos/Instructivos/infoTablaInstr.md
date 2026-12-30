# Instructivo - infoTabla.py

## Objetivo
`infoTabla.py` recibe una o varias tablas SQL (o todas las conocidas) y detecta en qué programas COBOL de una carpeta de fuentes se usa cada una, distinguiendo:
* **Acceso nativo COBOL** (OPEN, CLOSE, READ, START, DELETE, WRITE, REWRITE sobre el registro COBOL equivalente). `OPEN` y `CLOSE` detectan el archivo en cualquier posición de su lista, incluso cuando `OPEN` combina varios modos (INPUT/OUTPUT/I-O/EXTEND) en una sola sentencia partida en varios renglones.
* **SQL embebido directo** (bloques `EXEC SQL ... END-EXEC`), y uso cierto de SQL dinámico.
* **SQL dinámico dudoso** armado con `STRING` e invocado con `PREPARE`/`EXECUTE IMMEDIATE`, cuando no se puede determinar con certeza el verbo SQL o si la tabla quedó partida entre dos literales por una variable intercalada. Todo el análisis se resuelve en Python, sin servicios externos ni IA.

Es el mismo análisis que `infoPgm.py`, pero el resultado se agrupa por **tabla** en lugar de por programa.

El resultado se entrega como JSON por consola.

## Ubicación
```
[CARPETA_PROYECTO]\Tools\infoTabla.py
```

## Requisitos previos
1. Python 3 instalado (no usa paquetes externos).
2. Archivo `.env` en la raíz del proyecto (`[CARPETA_PROYECTO]\.env`) con al menos:
   ```
   CARPETA_PROYECTO=D:\ProyectosAGD\ReqMauro
   CARPETA_DATOS=D:\ProyectosAGD\ReqMauro\Workspace
   CARPETA_INPUTS=${CARPETA_PROYECTO}\Inputs
   ```
3. Los índices `[CARPETA_INPUTS]\indiceXFD.json` y `[CARPETA_INPUTS]\indiceSQL.json` deben existir previamente (se generan con `IndiceXFD.py` y `BuscaCampoSQL.py`, ver sus instructivos). Sus rutas son **fijas**: no se pasan por flag, siempre se leen de `CARPETA_INPUTS` (por defecto, carpeta `Inputs` del proyecto, si la variable no está definida). A diferencia de `infoPgm.py`, `infoTabla.py` consulta **siempre** ambos índices, también cuando se indica `-t` o `-l`.
   * Sin `indiceXFD.json`: `infoTabla.py` igual funciona, pero no podrá resolver el registro COBOL ni detectar accesos nativos (solo analizará SQL embebido/dinámico).
   * Sin `indiceSQL.json`: igual funciona; solo cambia que se pierde parte de la clasificación `indiceReferencia` y el enriquecimiento del modo "todas las tablas" (la detección libre de tablas no indexadas sigue aplicando).
4. Opcional: el cache de programas `[CARPETA_INPUTS]\cacheIdxCBL.json` y `[CARPETA_INPUTS]\cacheInfCBL.json`, generado exclusivamente con `python infoPgm.py -c ... -i`. `infoTabla.py` no lo genera (no tiene flag `-i`): si existe y está vigente para la carpeta `-c` usada, lo consume para acelerar la consulta; si no existe o no aplica, funciona igual leyendo los fuentes directamente.

## Sintaxis
```
python infoTabla.py -c "carpeta_fuentes"
python infoTabla.py -c "carpeta_fuentes" -t "NOMBRE_TABLA"
python infoTabla.py -c "carpeta_fuentes" -l "archivo_lista.txt"
python infoTabla.py -c "carpeta_fuentes" -t "NOMBRE_TABLA" -p "NOMBRE_PROGRAMA"
python infoTabla.py -c "carpeta_fuentes" -t "NOMBRE_TABLA" -pl "archivo_lista_programas.txt"
python infoTabla.py -c "carpeta_fuentes" -l "archivo_lista.txt" -a
python infoTabla.py -c "carpeta_fuentes" -l "archivo_lista.txt" -u
```

## Flags

| Flag | Obligatorio | Descripción |
|------|-------------|-------------|
| `-c` | Sí | Carpeta que contiene los fuentes `.CBL`/`.cbl` a analizar (no recorre subcarpetas). |
| `-t` | No (excluyente con `-l`) | Nombre de una única tabla SQL a analizar, entre comillas dobles. |
| `-l` | No (excluyente con `-t`) | Path a un archivo de texto plano con una tabla SQL por línea. Se ignoran líneas vacías y se deduplican tablas repetidas (sin distinguir mayúsculas/minúsculas). |
| `-p` | No (excluyente con `-pl`) | Nombre de un único programa dentro de `-c` a procesar, con o sin extensión `.CBL` (si falta, se asume `.CBL`). Si no existe en `-c`, no es error: el resultado queda sin programas para ninguna tabla. |
| `-pl` | No (excluyente con `-p`) | Path a un archivo de texto plano con un nombre de programa por línea (con o sin extensión `.CBL`). Se ignoran líneas vacías, se deduplican programas repetidos (sin distinguir mayúsculas/minúsculas) y los que no existan en `-c` simplemente se ignoran (no es error). |
| `-a` | No (excluyente con `-u`) | Flag booleano (sin argumento). Incluye en el resultado todas las tablas analizadas, tengan o no programas asociados. |
| `-u` | No (excluyente con `-a`) | Flag booleano (sin argumento). Incluye en el resultado únicamente las tablas sin programas asociados. |

Reglas:
* Los flags son **case-sensitive** (`-t`, `-l`, `-c`, `-p`, `-pl`, `-a`, `-u` en minúscula).
* `-t` y `-l` son opcionales y mutuamente excluyentes entre sí. Si no se indica ninguno, se analizan **todas las tablas conocidas** (ver "Selección de tablas sin -t/-l").
* `-p` y `-pl` son opcionales y mutuamente excluyentes entre sí; si no se indica ninguno, se procesan todos los `.CBL`/`.cbl` de `-c` (comportamiento por defecto).
* `-a` y `-u` son opcionales y mutuamente excluyentes entre sí.
* `infoTabla.py` no tiene flag `-i`: nunca genera ni actualiza el cache de programas (`cacheIdxCBL.json`/`cacheInfCBL.json`). Eso se hace únicamente con `python infoPgm.py -c ... -i`.
* Si el path de `-c`, `-l` o `-pl` no es absoluto, se resuelve:
  - 1ra instancia: contra la carpeta definida en `CARPETA_DATOS` del `.env`.
  - 2da instancia: si `CARPETA_DATOS` no está definida, contra la carpeta desde donde se ejecuta el script.

## Selección de tablas con -t o -l
Para cada tabla pedida se busca en `indiceXFD.json` (para resolver `archivo`/`registro`/`archivoXFD`) y, siempre también, en `indiceSQL.json` (para determinar `indiceReferencia`), aunque la tabla ya se haya resuelto por XFD.

## Selección de tablas sin -t/-l
Cuando no se indica `-t` ni `-l`, se arma una lista combinada de tablas candidatas:
1. Todas las tablas de `indiceXFD.json` (con su registro COBOL asociado).
2. Las tablas de `indiceSQL.json` que no estén ya en `indiceXFD.json` (comparando sin distinguir mayúsculas/minúsculas); para estas, no hay registro COBOL asociado (no se busca acceso nativo).

Esa lista combinada se busca en cada programa, igual que si se hubiera pasado con `-l`. Si una tabla está en ambos índices, prevalece la información de `indiceXFD.json`.

### Detección libre de tablas no indexadas
Además de la lista combinada de índices, en este modo (sin `-t`/`-l`) `infoTabla.py` detecta libremente cualquier nombre que aparezca en posición de tabla dentro del SQL de cada programa, aunque no figure en ningún índice (igual criterio que `infoPgm.py`).
* Para estas tablas, `archivo` y `archivoXFD` quedan en `null` e `indiceReferencia` es `"Desconocido"`; nunca se busca acceso nativo para ellas.
* Un nombre ya cubierto por la lista combinada de índices no se duplica.
* Esta detección libre **no aplica** si se usó `-t` o `-l`.
* Si hay cache de programas vigente (ver "Cache de programas"), esta detección libre no se repite: los nombres ya detectados libremente por `infoPgm.py` al generar el cache se toman de ahí.

## indiceReferencia
Propiedad que informa en cuál(es) de los dos índices de tablas aparece cada tabla analizada, sin importar el modo de selección (`-t`, `-l` o "todas las tablas"):
* `"XFD/SQL"`: la tabla está en `indiceXFD.json` y en `indiceSQL.json`.
* `"XFD"`: la tabla está solo en `indiceXFD.json`.
* `"SQL"`: la tabla está solo en `indiceSQL.json`.
* `"Desconocido"`: la tabla no está en ninguno de los dos índices (solo ocurre en el modo "todas las tablas", vía detección libre).

## Cache de programas
Generado exclusivamente con `python infoPgm.py -c ... -i`, en `[CARPETA_INPUTS]\cacheIdxCBL.json` (inventario) y `[CARPETA_INPUTS]\cacheInfCBL.json` (detalle, agrupado por programa). `infoTabla.py` no lo genera: solo lo usa, si existe y está vigente para la carpeta `-c` de esta ejecución, para no releer y reprocesar los `.CBL`.

* **Apto**: existen ambos archivos y `cacheIdxCBL.json.configuracion.carpetaFuentes` coincide con la carpeta `-c` de esta ejecución.
* **Vigente** (solo si apto): para todos los `.CBL` relevantes (tras aplicar `-p`/`-pl`), la fecha de modificación registrada en `cacheIdxCBL.json` coincide con la actual en disco.
* **No apto**: se lee y procesa la carpeta completa, como si no existiera cache. Se agrega `parametros.Observaciones` avisando que no es eficiente y sugiriendo generar el cache con `infoPgm.py -i`.
* **Apto y vigente**: se obtiene el resultado invirtiendo `cacheInfCBL.json` (de agrupado por programa a agrupado por tabla), sin releer los fuentes. No se agrega `Observaciones`.
* **Apto y no vigente**: igual que el anterior (se usa el cache), pero se agrega `Observaciones` avisando que puede estar desactualizado.

Cuando se usa el cache, la desambiguación de `tablaCobol` repetido (ver más abajo) ya viene resuelta, porque fue aplicada por `infoPgm.py` al generar el cache.

## Ejemplos
```
python infoTabla.py -c "Workspace\Fuentes"
python infoTabla.py -c "Workspace\Fuentes" -t "ETAPA"
python infoTabla.py -c "Workspace\Fuentes" -l "Workspace\TXT\ListaTablas.txt"
python infoTabla.py -c "Workspace\Fuentes" -t "ETAPA" -p "PL-203"
python infoTabla.py -c "Workspace\Fuentes" -t "ETAPA" -pl "Workspace\TXT\ListaProgramas.txt"
python infoTabla.py -c "Workspace\Fuentes" -l "Workspace\TXT\ListaTablas.txt" -a
python infoTabla.py -c "Workspace\Fuentes" -l "Workspace\TXT\ListaTablas.txt" -u
```

## Salida
JSON por consola (indentado con 2 espacios), con la estructura:
```json
{
  "parametros": {
    "grupoTablas": "ETAPA",
    "grupoPgms": "Todos",
    "carpetaFuentes": "D:\\ProyectosAGD\\ReqMauro\\Workspace\\Fuentes",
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
* `parametros` informa cómo se hizo la solicitud:
  * `grupoTablas`: con `-t`, el nombre de tabla indicado; con `-l`, el path absoluto resuelto del archivo de lista de tablas; si no se indicó ninguna, `"Todos"`.
  * `grupoPgms`: con `-p`, el nombre de programa indicado; con `-pl`, el path absoluto resuelto del archivo de lista de programas; si no se indicó ninguno, `"Todos"`.
  * `carpetaFuentes`: el path absoluto resuelto de la carpeta indicada en `-c`.
  * `modoRespuesta`: `"Todos"` con `-a`, `"Solo tablas sin programas asociados"` con `-u`, o `"Solo tablas con programas asociados"` por defecto.
  * `Observaciones` (opcional): ver "Cache de programas".
* `indiceReferencia`: ver "indiceReferencia".
* `archivo` y `archivoXFD` quedan en `null` si la tabla no se encontró en `indiceXFD.json` (en ese caso tampoco se busca acceso nativo, solo SQL embebido/dinámico).
* `programas` es un array vacío si no se detectó ningún uso de la tabla.
* `tipoAcceso` puede ser `NATIVO`, `EMBEBIDO` o `DINAMICO` (en ese orden; se omite el que no tenga coincidencias):
  * `EMBEBIDO`: SQL directo (`EXEC SQL`), y SQL dinámico donde la tabla se detectó con certeza.
  * `DINAMICO`: SQL dinámico dudoso — el verbo no pudo determinarse (`"INDETERMINADO"` entre las operaciones) o la tabla pudo haber quedado partida entre dos literales por una variable intercalada. No se repite en `DINAMICO` una operación ya confirmada en `EMBEBIDO` para ese mismo programa.
* Orden de `"tablas"`: con `-t`/`-l`, el orden pedido; sin ninguno (modo "todas las tablas"), orden alfabético por `tablaSQL` (índices + detección libre).
* Orden de `"programas"` dentro de cada tabla: en el orden en que se recorrieron (o en que figuran en el cache de programas, ya alfabético).

### Desambiguación de tablaCobol repetido
Puede ocurrir que dos o más tablas distintas (ej. `ETAPA` y `ETAPAS`) compartan el mismo archivo/registro COBOL en `indiceXFD.json`. Cuando el resultado sale de leer los fuentes directamente (sin cache de programas utilizable), `infoTabla.py` desambigua, para cada programa, cuál de ellas es la realmente usada:
* Verifica si el nombre base del `archivoXFD` de cada una (sin la extensión `.xfd`) aparece como miembro de un `COPY` en ese programa (ej. `COPY "ETAPA.SEL".` confirma la tabla `ETAPA`), sin distinguir mayúsculas/minúsculas.
* Si una sola queda confirmada, ese programa se conserva solo en `programas` de esa tabla.
* Si ninguna queda confirmada, ese programa se descarta de `programas` de todas las tablas del grupo.
* Cuando el resultado sale del cache de programas, esta desambiguación ya viene resuelta (la aplicó `infoPgm.py` al generarlo).

### Filtro de tablas sin programas asociados (`-a` / `-u`)
Una tabla "no tiene programas asociados" cuando su `programas` queda como array vacío `[]` (sin importar `indiceReferencia`, `archivo` o `archivoXFD`). Este filtro no cambia qué tablas se analizan (eso lo define `-t`/`-l`, o el modo "todas las tablas"), solo cuáles se incluyen en la salida:
* **Por defecto** (ni `-a` ni `-u`): el array `"tablas"` excluye las tablas sin programas asociados; solo se informan las que tienen al menos un programa.
* **Con `-a`**: el array `"tablas"` incluye todas las tablas analizadas, tengan o no programas asociados.
* **Con `-u`**: el array `"tablas"` incluye únicamente las tablas sin programas asociados.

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
* Se indica un flag inválido.

## Notas
* Los fuentes `.CBL` se leen tolerando encodings legados (UTF-8 con fallback a Windows-1252).
* Las líneas comentadas (columna 7 = `*`) se ignoran en la detección.
* Por rendimiento, cada archivo `.CBL` se lee y preprocesa una única vez (sin importar cuántas tablas se analicen): el script recorre primero los programas y, por cada uno, evalúa todas las tablas a buscar. Si hay un cache de programas vigente, ni siquiera se releen los fuentes (ver "Cache de programas").
