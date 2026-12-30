---
name: infopgm
description: Informa qué tablas SQL usa uno o varios programas COBOL y cómo (acceso nativo COBOL, SQL embebido o SQL dinámico dudoso, con sus operaciones), agrupado por programa. Usar cuando el usuario pregunte qué tablas usa un programa, qué programas no usan ninguna tabla, o pida el uso de tablas visto desde los programas. Si la pregunta parte de una tabla ("dónde se usa X"), usar la skill infotabla.
---

# InfoPgm

Mismo análisis que infotabla, pero agrupado por programa. Lo hace siempre `Tools/infoPgm.py`: no leas fuentes .CBL para deducir usos por tu cuenta.

## Archivos relacionados
- Script: `Tools/infoPgm.py`
- Instructivo completo (flags, errores, formato de salida): `Documentos/Instructivos/infoPgmInstr.md`
- Índices que usa, en `Inputs/` (ruta fija, resuelta contra `CARPETA_INPUTS` del `.env`, no se parametriza por flag):
  - `Inputs/indiceXFD.json` (recomendado) y `Inputs/indiceSQL.json` (se usa cuando no se restringe a tablas puntuales). Ver la skill estructura-tablas para generarlos; si no están en `Inputs/`, copiarlos ahí (o regenerarlos directamente con esa salida).
  - `Inputs/cacheIdxCBL.json` e `Inputs/cacheInfCBL.json`: inventario e información de programas ya calculada, generados por este mismo script con `-i`. Son opcionales: si existen y están vigentes, el script los usa en vez de releer toda la carpeta de fuentes (más rápido); si no existen o quedaron desactualizados, igual funciona, solo que avisa en `configuracion.Observaciones`.

Todas las rutas son relativas a la raíz del proyecto. Ejecutar los comandos desde esa raíz, con la herramienta Bash.

## Paso 1 - Verificar los índices de tablas
- Si `Inputs/indiceXFD.json` y `Inputs/indiceSQL.json` existen, el script los usa tal cual. No regenerarlos en cada consulta.
- Si falta alguno, o el usuario indica que cambiaron los XFD o el .sql, regenerarlo como indica la skill estructura-tablas y copiar el resultado a `Inputs/` (mismo nombre de archivo). Si da error, informarlo y no continuar.
- Sin `Inputs/indiceXFD.json` no se detecta acceso nativo COBOL (solo SQL). Sin `Inputs/indiceSQL.json` se pierde parte de `indiceReferencia` y el enriquecimiento del modo "todas las tablas" (la detección libre de tablas sigue funcionando igual).
- `indiceSQL.json` se consulta siempre, también con `-t`/`-l` puntual (solo para `indiceReferencia`, no cambia la detección de accesos).

## Paso 2 - Armar el comando

| El usuario pide | Flag |
|---|---|
| Un programa | `-p "PROGRAMA"` |
| Varios programas | `-pl "<ruta absoluta de la lista>"` |
| Todos los programas | sin `-p` ni `-pl` |
| Restringir a una tabla | `-t "TABLA"` |
| Restringir a varias tablas | `-l "<ruta absoluta de la lista>"` |
| Ver también programas sin tablas | `-a` |
| Ver solo programas sin tablas | `-u` |
| Generar/actualizar el inventario de programas (`cacheIdxCBL.json`/`cacheInfCBL.json`) | `-i` |

- `-c "Fuentes"` va siempre. Se resuelve contra `CARPETA_DATOS` del `.env`.
- `-p`/`-pl`, `-t`/`-l` y `-a`/`-u` son excluyentes de a pares. Se pueden combinar entre grupos.
- `-i` es excluyente con `-t`, `-l`, `-p`, `-pl` y `-u`; combinado con `-a` lo ignora en silencio. Con `-i` no se muestra el JSON de tablas, sino un resumen de los archivos generados.
- Para listas, escribir un nombre por línea en `Outputs/temp/` y pasar la ruta absoluta.
- Sin `-t`/`-l` el script además detecta tablas libremente en el SQL: puede devolver muchas tablas por programa, es esperado.
- Si se analizan muchos programas, guardar la salida con `PYTHONIOENCODING=utf-8 ... > Outputs/temp/infoPgm.json` y leer el archivo.

Ejemplos:
```
python Tools/infoPgm.py -c "Fuentes" -p "PL-203"
python Tools/infoPgm.py -c "Fuentes" -t "ETAPA" -a
python Tools/infoPgm.py -c "Fuentes" -i
PYTHONIOENCODING=utf-8 python Tools/infoPgm.py -c "Fuentes" > Outputs/temp/infoPgm.json
```

## Paso 3 - Interpretar el resultado
- Si el script da error, informarlo tal cual. No reintentar con otros flags sin avisar.
- `indiceReferencia`: en cuál(es) de los dos índices aparece la tabla: `"XFD/SQL"`, `"XFD"`, `"SQL"` o `"Desconocido"` (no está en ninguno; solo pasa con tablas detectadas libremente en modo "todas las tablas").
- `tablaCobol` en `null`: la tabla no tiene equivalente COBOL (o se detectó libremente). Informar solo sus usos SQL.
- `tablas: []` (con `-a`): sin uso detectado. Si se usó `-p`/`-pl`, puede ser que el programa no exista en Fuentes: aclararlo.
- Tipos de acceso: `NATIVO` (verbos COBOL), `EMBEBIDO` (SQL con uso cierto), `DINAMICO` (SQL armado con STRING no confirmado; `INDETERMINADO` = verbo no detectado). `DINAMICO` siempre va como **a revisar manualmente**.
- `configuracion.Observaciones` (si aparece, en ejecuciones sin `-i`): avisa que se leyó toda la carpeta sin índice vigente (no es eficiente) o que el índice usado puede estar desactualizado. Mencionarlo al usuario, no es un error.
- Con `-i`: el resultado no trae tablas, sino la lista de archivos generados (`cacheIdxCBL.json`, `cacheInfCBL.json`) y el tiempo que tomó. Avisar que es correcto regenerarlo si los fuentes cambiaron.

## Paso 4 - Responder
Sin JSON crudo salvo que se pida. Informe breve:
- Por programa: fecha de última modificación y, por cada tabla, archivo COBOL asociado (si tiene), tipo de acceso y operaciones. Si son muchas, usar una tabla.
- Al final, los casos `DINAMICO` agrupados como "a revisar".
- Totales al inicio si hay varios programas.

## Limitaciones a informar si vienen al caso
- No se analizan copybooks: un acceso dentro de un COPY no se atribuye al programa que lo incluye.
- No se recorren subcarpetas de Fuentes.
