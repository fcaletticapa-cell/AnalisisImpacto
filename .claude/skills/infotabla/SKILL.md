---
name: infotabla
description: Informa qué programas COBOL usan una o varias tablas SQL y cómo (acceso nativo COBOL, SQL embebido o SQL dinámico dudoso, con sus operaciones). Usar cuando el usuario pregunte dónde se usa una tabla, qué programas la leen o modifican, qué tablas no se usan en ningún programa, o pida el uso de tablas dentro de programas puntuales.
---

# InfoTabla

Detecta el uso de tablas SQL en los fuentes COBOL ejecutando `Tools/infoTabla.py`. Mismo análisis que infopgm, pero agrupado por tabla. El análisis lo hace siempre el script: no leas fuentes .CBL para deducir usos por tu cuenta.

## Archivos relacionados
- Script: `Tools/infoTabla.py`
- Instructivo completo (flags, errores, formato de salida): `Documentos/Instructivos/infoTablaInstr.md`
- Índices que usa, en `Inputs/` (ruta fija, resuelta contra `CARPETA_INPUTS` del `.env`, no se parametriza por flag):
  - `Inputs/indiceXFD.json` e `Inputs/indiceSQL.json`: se consultan siempre (también con `-t`/`-l` puntual) para resolver el registro COBOL y para la propiedad `indiceReferencia`. Ver la skill estructura-tablas para generarlos; si no están en `Inputs/`, copiarlos ahí.
  - `Inputs/cacheIdxCBL.json` e `Inputs/cacheInfCBL.json`: cache de programas generado por `infoPgm.py -i`. Son opcionales: si existen y están vigentes, infoTabla.py los usa en vez de releer toda la carpeta de fuentes (más rápido); infoTabla.py nunca los genera.

Todas las rutas son relativas a la raíz del proyecto. Ejecutar los comandos desde esa raíz, con la herramienta Bash.

## Paso 1 - Verificar los índices de tablas
- Si `Inputs/indiceXFD.json` e `Inputs/indiceSQL.json` existen, el script los usa tal cual. No regenerarlos en cada consulta.
- Si falta alguno, o el usuario indica que cambiaron los XFD o el .sql, regenerarlo como indica la skill estructura-tablas y copiar el resultado a `Inputs/` (mismo nombre de archivo). Si da error, informarlo y no continuar.
- Sin `Inputs/indiceXFD.json` no se detecta acceso nativo COBOL (solo SQL). Sin `Inputs/indiceSQL.json` se pierde parte de `indiceReferencia` y el enriquecimiento del modo "todas las tablas".

## Paso 2 - Armar el comando

| El usuario pide | Flag |
|---|---|
| Una tabla | `-t "TABLA"` |
| Varias tablas | `-l "<ruta absoluta de la lista>"` |
| Todas las tablas conocidas | sin `-t` ni `-l` |
| Limitar a un programa | `-p "PROGRAMA"` |
| Limitar a varios programas | `-pl "<ruta absoluta de la lista>"` |
| Ver también tablas sin uso | `-a` |
| Ver solo tablas sin uso | `-u` |

- `-c "Fuentes"` va siempre. Se resuelve contra `CARPETA_DATOS` del `.env`.
- `-t`/`-l` son excluyentes y opcionales (sin ninguno, se analizan todas las tablas conocidas); igual que `-p`/`-pl` y `-a`/`-u`.
- infoTabla.py no tiene flag `-i`: no genera el cache de programas, solo lo consume si ya existe (ver `infoPgm.py -i`).
- Para listas, escribir un nombre por línea en `Outputs/temp/` (por ejemplo `Outputs/temp/tablas.txt`) y pasar la ruta absoluta.
- Los argumentos siempre entre comillas dobles.

Ejemplos:
```
python Tools/infoTabla.py -c "Fuentes" -t "ETAPA"
python Tools/infoTabla.py -c "Fuentes" -l "D:\ProyectosAGD\ReqMauro\Outputs\temp\tablas.txt" -a
python Tools/infoTabla.py -c "Fuentes" -t "ETAPA" -p "PL-203"
```

Si la consulta abarca muchas tablas o toda la carpeta, guardar la salida en `Outputs/temp/` (con `PYTHONIOENCODING=utf-8 ... > Outputs/temp/infoTabla.json`) y leer el archivo, en lugar de tomarla de la consola.

## Paso 3 - Interpretar el resultado
- Si el script da error, informarlo tal cual. No reintentar con otros flags sin avisar.
- `indiceReferencia`: en cuál(es) de los dos índices aparece la tabla: `"XFD/SQL"`, `"XFD"`, `"SQL"` o `"Desconocido"` (no está en ninguno; solo pasa con tablas detectadas libremente en modo "todas las tablas").
- Si `archivo` es `null`, la tabla no tiene equivalente COBOL en el índice XFD: informar solo sus usos SQL y aclararlo.
- `programas: []` (con `-a`) significa sin uso detectado. Si se usó `-p`/`-pl`, puede ser que el programa no exista en Fuentes: aclararlo.
- Tipos de acceso:
  - `NATIVO`: verbos COBOL sobre el archivo (OPEN, CLOSE, READ, START, DELETE, WRITE, REWRITE)
  - `EMBEBIDO`: SQL con uso cierto de la tabla
  - `DINAMICO`: SQL armado con STRING que no se pudo confirmar. `INDETERMINADO` indica que no se detectó el verbo. Siempre marcarlo como **a revisar manualmente**.
- `parametros.Observaciones` (si aparece): avisa que se leyó toda la carpeta sin cache de programas vigente (no es eficiente) o que el cache usado puede estar desactualizado. Mencionarlo al usuario, no es un error.

## Paso 4 - Responder
No mostrar el JSON crudo salvo que el usuario lo pida. Armar un informe breve:
- Por tabla: archivo COBOL y XFD asociados (o "sin equivalente COBOL"), e `indiceReferencia` si es relevante (por ejemplo, tablas "Desconocido").
- Por programa: tipo de acceso y operaciones. Si son muchos programas, usar una tabla.
- Al final, los casos `DINAMICO` agrupados como "a revisar".
- Totales al inicio cuando haya varias tablas o más de 10 programas.

## Limitaciones a informar si vienen al caso
- No se analizan copybooks: un acceso que está dentro de un COPY no se atribuye al programa que lo incluye.
- No se recorren subcarpetas de Fuentes.
- El SQL dinámico se resuelve sin conocer el valor de las variables; por eso existen los casos dudosos.
