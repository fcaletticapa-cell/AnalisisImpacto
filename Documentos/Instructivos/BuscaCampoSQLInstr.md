# Instructivo - BuscaCampoSQL.py

## Objetivo
`BuscaCampoSQL.py` analiza un archivo `.sql` con sentencias `CREATE TABLE` (exportado desde SQL Server Management Studio) y, para cada tabla encontrada, extrae su nombre, los campos de su clave primaria, y detecta si existen campos que identifiquen "empresa" o "planta", dentro o fuera de la clave. Este índice es insumo de otros procesos.

El resultado se entrega como JSON por consola.

## Ubicación
```
[CARPETA_PROYECTO]\Tools\BuscaCampoSQL.py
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
python BuscaCampoSQL.py -s "archivo.sql"
```

## Flags

| Flag | Obligatorio | Descripción |
|------|-------------|-------------|
| `-s` | Sí | Path+nombre del archivo `.sql` con las sentencias `CREATE TABLE` a analizar. |

Reglas:
* El flag es **case-sensitive** (`-s` en minúscula).
* El argumento debe ir entre comillas dobles.
* Solo se ingresa un archivo.
* Si el path no es absoluto, se resuelve:
  - 1ra instancia: contra la carpeta definida en `CARPETA_DATOS` del `.env`.
  - 2da instancia: si `CARPETA_DATOS` no está definida, contra la carpeta desde donde se ejecuta el script.
* El archivo puede contener más de una sentencia `CREATE TABLE`; se procesan todas.

## Ejemplos
```
python BuscaCampoSQL.py -s "Workspace\SQL\TablasSQL.sql"
python BuscaCampoSQL.py -s "c:\desa\CREATEs.sql"
```

## Reglas de parseo
* Se ignoran sentencias que no sean `CREATE TABLE` (ej. `CREATE VIEW`, `CREATE INDEX`).
* El inicio de cada tabla se detecta con el patrón `CREATE TABLE [esquema.]nombre_tabla`, ignorando corchetes o comillas dobles que envuelvan esquema y/o nombre; el fin de su definición se determina balanceando los paréntesis de la lista de columnas.
* La clave primaria se identifica por una restricción `CONSTRAINT ... PRIMARY KEY (...)`, por `PRIMARY KEY [CLUSTERED|NONCLUSTERED] (...)` a nivel de tabla sin nombre de constraint, o por `PRIMARY KEY` a nivel de columna. Si no hay clave definida, se informa como array vacío (no es error).
* La búsqueda de los patrones empresa/planta se realiza sobre el nombre de cada columna y su tipo de dato (no sobre comentarios).
* Los patrones de nombre de columna se buscan sin distinguir mayúsculas/minúsculas, y el tipo de dato debe ser exactamente `int`:
  - **EMPRESA**: el nombre contiene "EMP" y el tipo es `int`.
  - **PLANTA**: el nombre contiene "PLA" y el tipo es `int`.
* Si al menos un campo matchea un patrón y forma parte de la clave, se marca `...EnClave` en 1; si matchea y no forma parte de la clave, se marca `...FueraClave` en 1.
* `matchClaveIN`/`matchClaveOUT` listan, en orden de aparición, las columnas que matchearon algún patrón dentro/fuera de la clave respectivamente.

## Salida
JSON por consola (indentado con 2 espacios), un objeto raíz con `configuracion` (datos de la solicitud) y `tablasSQL` (un objeto por cada tabla encontrada):
```json
{
  "configuracion": {
    "archivo": "c:\\datos\\CREATEs.sql",
    "fechaArchivo": "2026-12-15T23:11:40",
    "BaseDatos": "Originacion_New"
  },
  "tablasSQL": [
    {
      "tabla": "AUDITOR",
      "clave": ["EMPRESA_AUDIT", "PLANTA_AUDIT", "FECHA_AUDIT", "HORA_AUDIT"],
      "empresaEnClave": 1,
      "empresaFueraClave": 0,
      "plantaEnClave": 1,
      "plantaFueraClave": 0,
      "matchClaveIN": ["EMPRESA_AUDIT", "PLANTA_AUDIT"],
      "matchClaveOUT": []
    }
  ]
}
```
* `configuracion.archivo`: path absoluto resuelto del archivo indicado en `-s`. `configuracion.fechaArchivo`: fecha de última modificación del archivo en disco. `configuracion.BaseDatos`: nombre de base de datos extraído de la instrucción `USE` en el primer renglón con texto del archivo (`null` si no se encuentra).

## Errores posibles
El script termina con mensaje de error (stderr) y código de salida distinto de 0 si:
* Se repite el flag `-s`.
* Falta el flag `-s`.
* El archivo indicado no existe.
* El archivo no contiene ninguna sentencia `CREATE TABLE`.
* Se indica un flag inválido.

## Notas
* El archivo `.sql` se lee tolerando BOM UTF-16 (típico de exportaciones de SSMS) y UTF-8 con o sin BOM.
* Los patrones empresa/planta son el punto de ajuste más probable de este script: ante falsos positivos o negativos, se corrige el guion fuente (`Taller\Guiones\BuscaCampoSQL.md`, sección de patrones) y se regenera el programa.
* La detección de tipo `int` es exacta (no incluye `bigint`, `smallint` ni `tinyint`).
