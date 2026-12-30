---
name: dependencias
description: Informa las dependencias de los programas COBOL - a qué programas, funciones nativas AcuCobol o funciones Windows llaman por CALL, y qué copybooks incluyen por COPY. Usar cuando el usuario pregunte qué llama un programa, qué copybooks usa, o quién llama a un programa o incluye un copybook.
---

# Dependencias

Lo resuelve siempre `Tools/DependenciasFuentes.py`. No leas fuentes .CBL para deducir dependencias por tu cuenta.

## Archivos relacionados
- Script: `Tools/DependenciasFuentes.py`
- Instructivo completo: `Instructivos/DependenciasFuentesInstr.md`
- Catálogos: `Inputs/fx_AcuCobol.json` y `Inputs/fx_Windows.json` (los usa el script solo).

Ejecutar desde la raíz del proyecto, con la herramienta Bash.

## Paso 1 - Armar el comando
**Atención:** a diferencia de las otras herramientas, este script resuelve `-c` contra `CARPETA_PROYECTO`, por eso va `"Workspace\Fuentes"` y no `"Fuentes"`.

| El usuario pide | Flag |
|---|---|
| Un programa | `-p "PROGRAMA"` (sin extensión) |
| Solo CALL | `-t "CALL"` |
| Solo COPY | `-t "COPY"` |
| Ambos | sin `-t` |

```
python Tools/DependenciasFuentes.py -c "Workspace\Fuentes" -p "PL-206"
python Tools/DependenciasFuentes.py -c "Workspace\Fuentes" -t "COPY"
```

Preguntas inversas ("quién llama a X", "qué programas incluyen el copybook Y"): correr sin `-p`, guardar con `PYTHONIOENCODING=utf-8 ... > Outputs/temp/dependencias.json` y buscar en ese archivo.

## Paso 2 - Interpretar el resultado
- Si el script da error, informarlo tal cual.
- `{}` con `-p`: el programa no está en la carpeta. Informarlo así.
- `recursos` se clasifica en `fxCobol`, `fxWindows`, `programas` (existen en Fuentes) y `noIdentificados`.
- `copybooks` va en el orden en que aparecen en el fuente.

## Paso 3 - Responder
Sin JSON crudo salvo que se pida. Por programa: CALL agrupados por tipo y lista de copybooks. Destacar los `noIdentificados`.

## Limitaciones a informar si vienen al caso
- No se detectan CALL a variable (dinámicos) ni COPY sin comillas. Si el usuario busca una dependencia que no aparece, aclarar esto antes de afirmar que no existe.
- No se recorren subcarpetas ni se siguen copybooks anidados.
