# Instructivo - IndiceXFD.py

## Objetivo
`IndiceXFD.py` recorre una carpeta de archivos `.XFD` (formato ACUCOBOL-GT) y genera un índice con, por cada archivo: registro COBOL, tabla SQL equivalente, clave primaria y detalle de offset/longitud de los campos que la componen. Este índice es insumo de otros procesos (por ejemplo `infoTabla.py`).

El resultado se entrega como JSON por consola.

## Ubicación
```
[CARPETA_PROYECTO]\Tools\IndiceXFD.py
```

## Requisitos previos
1. Python 3 instalado (no usa paquetes externos).
2. Archivo `.env` en la raíz del proyecto (`[CARPETA_PROYECTO]\.env`) con al menos:
   ```
   CARPETA_PROYECTO=D:\ProyectosAGD\ReqMauro
   CARPETA_DATOS=D:\ProyectosAGD\ReqMauro\Workspace
   ```

## Sintaxis
```
python IndiceXFD.py -d "carpeta_xfd"
```

## Flags

| Flag | Obligatorio | Descripción |
|------|-------------|-------------|
| `-d` | Sí | Carpeta que contiene los archivos `.xfd` a procesar (no recorre subcarpetas). |

Reglas:
* El flag es **case-sensitive** (`-d` en minúscula).
* El argumento debe ir entre comillas dobles.
* Si el path de `-d` no es absoluto, se resuelve:
  - 1ra instancia: contra la carpeta definida en `CARPETA_DATOS` del `.env`.
  - 2da instancia: si `CARPETA_DATOS` no está definida, contra la carpeta desde donde se ejecuta el script.

## Ejemplos
```
python IndiceXFD.py -d "Workspace\XFD"
python IndiceXFD.py -d "c:\datos\xfd"
```

## Reglas de parseo del .XFD
* Archivo dividido en secciones identificadas por líneas que comienzan con `# [...]` (Identification, Key, Condition, Field Section). Se ignoran las líneas comentadas (que empiezan con `#` en columna 1).
* **Identification Section**: primera línea de datos con formato `XFD,<n>,<registro>,<tablaSQL>,<n>`. Se extraen el 3er campo (registro COBOL) y el 4to campo (tabla SQL).
* **Key Section**: se toma únicamente el primer bloque de índice (el primario): una línea de cabecera, una línea con la cantidad de campos de la clave, y esa cantidad de líneas con los nombres de campo, en orden.
* **Field Section**: cada línea de datos tiene formato `offset,longitud,tipo,longitud2,signo,dec,redef,nivel,nombre_campo`. Se extraen nombre, offset y longitud de cada campo.
* Si un archivo `.xfd` no respeta esta estructura mínima (falta alguna sección), se reporta como inválido (advertencia por stderr) y se continúa con el resto de la carpeta, sin interrumpir el proceso.

## Salida
JSON por consola (indentado con 2 espacios), un objeto raíz con `configuracion` (datos de la solicitud) y `archivosXFD` (un objeto por cada archivo `.xfd` procesado correctamente):
```json
{
  "configuracion": {
    "carpetaXFD": "D:\\ProyectosAGD\\ReqMauro\\Workspace\\XFD",
    "FechaGeneracion": "2026-12-15T23:11:40"
  },
  "archivosXFD": [
    {
      "archivoXFD": "auditor.xfd",
      "fechaArchivo": "2026-12-15T23:11:39",
      "archivo": "AR-AUDITOR",
      "tablaSQL": "AUDITOR",
      "registro": "AR-AUDITOR-REC",
      "clave": ["EMPRESA-AUDIT", "PLANTA-AUDIT", "FECHA-AUDIT", "HORA-AUDIT"],
      "camposClave": [
        { "nombre": "EMPRESA-AUDIT", "offset": 0, "longitud": 8 },
        { "nombre": "PLANTA-AUDIT", "offset": 8, "longitud": 8 }
      ]
    }
  ]
}
```
* `configuracion.carpetaXFD`: path absoluto resuelto de la carpeta indicada en `-d`.
* `configuracion.FechaGeneracion`: fecha y hora en que se generó el índice.
* `archivoXFD`: nombre del archivo `.xfd` procesado. `fechaArchivo`: fecha de última modificación del archivo en disco. `archivo`: nombre de archivo nativo COBOL. `registro`: nombre del registro COBOL.
* Los archivos `.xfd` inválidos no se incluyen en `archivosXFD`: se informan aparte como advertencia por stderr, sin detener el procesamiento de los demás.

## Errores posibles
El script termina con mensaje de error (stderr) y código de salida distinto de 0 si:
* Se repite el flag `-d`.
* Falta el flag `-d`.
* La carpeta indicada no existe.
* La carpeta no contiene archivos `.xfd`.
* Se indica un flag inválido.
