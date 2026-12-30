---
name: estructura-tablas
description: Informa la clave de las tablas SQL y de su archivo COBOL (XFD), y si tienen campos de empresa y/o planta dentro o fuera de la clave. Usar cuando el usuario pregunte por la clave o estructura de una tabla, qué tablas no tienen empresa o planta en la clave, qué archivo XFD o registro COBOL corresponde a una tabla, o pida regenerar los índices.
---

# Estructura de tablas

Responde desde dos índices ya generados. No leas el .sql ni los .xfd para deducir claves por tu cuenta.

| Índice | Script que lo genera | Instructivo | Contenido |
|---|---|---|---|
| `Outputs/indiceSQL.json` | `Tools/BuscaCampoSQL.py` | `Instructivos/BuscaCampoSQLInstr.md` | Objeto con `configuracion` (incluye `BaseDatos`) y `tablasSQL`; por tabla SQL: clave, `empresaEnClave`, `empresaFueraClave`, `plantaEnClave`, `plantaFueraClave`, `matchClaveIN`, `matchClaveOUT` |
| `Outputs/indiceXFD.json` | `Tools/IndiceXFD.py` | `Instructivos/IndiceXFDInstr.md` | Objeto con `configuracion` y `archivosXFD`; por archivo XFD: registro COBOL, `tablaSQL`, clave y campos de la clave con offset y longitud |

## Paso 1 - Usar o regenerar los índices
- Si existen, usarlos tal cual.
- Regenerarlos solo si faltan o el usuario indica que cambiaron los XFD o el .sql. Desde la raíz del proyecto, con la herramienta Bash (no PowerShell, para que queden en UTF-8):
  ```
  PYTHONIOENCODING=utf-8 python Tools/BuscaCampoSQL.py -s "SQL\TablasSQL.sql" > Outputs/indiceSQL.json
  PYTHONIOENCODING=utf-8 python Tools/IndiceXFD.py -d "XFD" > Outputs/indiceXFD.json
  ```
  Las rutas se resuelven contra `CARPETA_DATOS`. Si un script da error, informarlo tal cual y no usar un índice a medio generar.
- Las advertencias de IndiceXFD por XFD inválidos no son error: esos archivos quedan fuera del índice. Mencionarlos si el usuario pregunta por ellos.

## Paso 2 - Buscar
- En `indiceSQL.json` las tablas están en el array `tablasSQL` (el objeto `configuracion` no es una tabla).
- En `indiceXFD.json` las tablas están en el array `archivosXFD` (el objeto `configuracion` no es una tabla).
- Cruzar ambos índices por nombre de tabla (`tabla` en SQL, `tablaSQL` en XFD), sin distinguir mayúsculas.
- Empresa/planta se detecta así: nombre de columna que contiene "EMP" o "PLA" y tipo exactamente `int`. Puede haber falsos positivos o negativos: si un resultado parece raro, decirlo.

## Paso 3 - Responder
Sin JSON crudo salvo que se pida. Para una tabla: clave SQL, clave XFD (si tiene archivo COBOL) y situación de empresa/planta. Para listados, una tabla con una fila por tabla y columnas Empresa en clave / Planta en clave / Fuera de clave.

## Limitaciones a informar si vienen al caso
- Una tabla sin PRIMARY KEY aparece con clave vacía (no es error).
- Todavía no hay comparación campo a campo entre XFD y CREATE (pendiente: ListaTablas).
