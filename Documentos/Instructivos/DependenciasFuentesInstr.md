# Instructivo - DependenciasFuentes.py

## Objetivo
`DependenciasFuentes.py` recorre una carpeta de fuentes COBOL (`.CBL`/`.cbl`) y, por cada archivo, detecta sus dependencias declaradas mediante las instrucciones:
* **CALL** (literal): clasificado en **función nativa COBOL**, **función Windows**, **otro programa** de la misma carpeta, u **otro destino no identificado**.
* **COPY** (literal): se listan los **copybooks** referenciados (nombre + extensión), sin clasificar.

El resultado se entrega como JSON por consola.

## Ubicación
```
[CARPETA_PROYECTO]\Tools\DependenciasFuentes.py
```

## Requisitos previos
1. Python 3 instalado (no usa paquetes externos).
2. Archivo `.env` en la raíz del proyecto (`[CARPETA_PROYECTO]\.env`) con al menos:
   ```
   CARPETA_PROYECTO=D:\ProyectosAGD\ReqMauro
   ```
3. Catálogos fijos (no se parametrizan por flag):
   * `[CARPETA_PROYECTO]\Inputs\fx_AcuCobol.json` : rutinas nativas ACUCOBOL-GT (array `Routines`, cada una con `routine`).
   * `[CARPETA_PROYECTO]\Inputs\fx_Windows.json` : funciones y DLL de Windows (`win32_functions` por DLL + `win32_libraries`). Si falta alguno de los dos archivos, se considera catálogo vacío para ese tipo de dependencia (no genera error).

## Sintaxis
```
python DependenciasFuentes.py -c "carpeta_fuentes"
python DependenciasFuentes.py -c "carpeta_fuentes" -p "nombre_programa"
python DependenciasFuentes.py -c "carpeta_fuentes" -t "CALL"
python DependenciasFuentes.py -c "carpeta_fuentes" -t "COPY"
```

## Flags

| Flag | Obligatorio | Descripción |
|------|-------------|-------------|
| `-c` | Sí | Carpeta que contiene los fuentes `.CBL`/`.cbl` a analizar (no recorre subcarpetas). |
| `-p` | No | Nombre de un único programa a analizar, sin extensión (ej. `"PL-206"`). Matchea sin distinguir mayúsculas/minúsculas contra los archivos de `-c`. Si no se indica, se analizan todos los archivos de la carpeta. |
| `-t` | No | Tipo de dependencia a analizar: `"CALL"` o `"COPY"` (mutuamente excluyentes). El valor no distingue mayúsculas/minúsculas (`"CALL"`, `"call"`, `"Call"` son equivalentes). Si no se indica, se analizan ambos tipos. |

Reglas:
* Los nombres de los flags (`-c`, `-p`, `-t`) son **case-sensitive**; el valor de `-t` no lo es.
* Los argumentos van entre comillas dobles.
* Si el path de `-c` no es absoluto, se resuelve contra `CARPETA_PROYECTO`.

## Ejemplos
```
python DependenciasFuentes.py -c "Workspace\Fuentes"
python DependenciasFuentes.py -c "Workspace\Fuentes" -p "PL-206"
python DependenciasFuentes.py -c "Workspace\Fuentes" -t "CALL"
python DependenciasFuentes.py -c "Workspace\Fuentes" -p "PL-203" -t "COPY"
```

## Reglas de búsqueda de CALL
* Ignora líneas comentadas (columna 7 = `*`).
* Solo analiza `CALL "literal"` / `CALL 'literal'`; los CALL dinámicos (a variable, sin comillas) se ignoran sin reportarlos.
* Clasificación por prioridad: 1) función nativa COBOL (catálogo `fx_AcuCobol.json`), 2) función Windows (catálogo `fx_Windows.json`, incluye nombres de DLL), 3) otro programa (archivo `.CBL/.cbl` presente en la misma carpeta `-c`, incluso llamada recursiva a sí mismo), 4) no identificado.
* Dentro de `recursos`, los 4 arrays se ordenan alfabéticamente (sin distinguir mayúsculas/minúsculas), sin duplicados.

## Reglas de búsqueda de COPY
* Ignora líneas comentadas (columna 7 = `*`).
* Solo analiza `COPY "literal"` / `COPY 'literal'` (el literal ya incluye la extensión, ej. `COPY "ETAPA.CPY"`); los COPY sin comillas se ignoran sin reportarlos.
* No se clasifica ni se valida contra disco: se informa tal cual aparece el literal.
* `copybooks` mantiene el orden de aparición en el fuente (no se ordena alfabéticamente, a diferencia de `recursos`).

## Salida
JSON por consola (indentado con 2 espacios), un array con un objeto por cada archivo `.CBL/.cbl` procesado:
```json
[
  {
    "programa": "PL-203.CBL",
    "recursos": {
      "fxCobol": ["C$JUSTIFY"],
      "fxWindows": ["MessageBoxA"],
      "programas": ["PL-205"],
      "noIdentificados": ["RUTEXT01"]
    },
    "copybooks": ["ETAPA.SEL", "ETAPA.CPY", "acugui.def"]
  }
]
```
* Con `-t "CALL"`, cada objeto omite `copybooks`.
* Con `-t "COPY"`, cada objeto omite `recursos`.
* Con `-p` apuntando a un programa existente, el array tiene un único elemento.
* Con `-p` apuntando a un programa que no existe en la carpeta `-c`, la salida es un objeto JSON vacío `{}` (no es error).

## Errores posibles
El script termina con mensaje de error (stderr) y código de salida distinto de 0 si:
* Se repite algún flag.
* Falta `-c`.
* La carpeta de `-c` no existe o no contiene archivos `.CBL`/`.cbl`.
* Se indica un flag inválido.
* `-t` trae un valor distinto de `"CALL"` o `"COPY"`.

## Notas
* Los fuentes `.CBL` se leen tolerando encodings legados (UTF-8 con fallback a Windows-1252).
* Algunos copybooks pueden incluir un path completo con backslash (ej. `"\DESA\WINACO\FUENTES\FLEMAE.SEL"`); en el JSON de salida esto se ve correctamente escapado como `\\` (regla estándar de JSON para representar un backslash literal), no es un error del script.
