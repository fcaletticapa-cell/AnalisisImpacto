"""IndiceSQL.py
A partir del Excel de originacion y el archivo .sql con CREATE TABLE,
determina que tablas son validas (ver guion, seccion "Reglas de
validacion de tablas (Excel + CBL + XFD)") y genera el indice JSON con
clave primaria y deteccion de campos "empresa"/"planta" dentro o fuera
de la clave, escribiendo el resultado en [CARPETA_INPUTS]\\IndiceSQL.json.

Uso:
    python IndiceSQL.py
"""
import datetime
import json
import os
import re
import sys

import openpyxl

ENV_FILENAME = ".env"
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT_FALLBACK = os.path.dirname(SCRIPT_DIR)

ARCHIVO_EXCEL_REL = os.path.join("XLS", "Originacion_Integrado.xlsx")
ARCHIVO_SQL_REL = os.path.join("SQL", "tablasSQL.sql")
CARPETA_FUENTES_REL = "Fuentes"
CARPETA_XFD_REL = "XFD"
HOJA_EXCEL = "Integrado"
COL_NOMBRE_TABLA = "NombreTabla"
COL_AUDIT_FECHA = "audit_fecha"
FILA_ENCABEZADOS = 2

# Patrones de nombre de columna (ver guion, seccion "Reglas de patron empresa/planta")
PATRON_EMPRESA = ("EMP",)
PATRON_PLANTA = ("PLA",)
TIPO_ENTERO = "INT"

# Identificador SQL: con corchetes, con comillas dobles o sin envoltorio
RE_IDENT_PARTE = re.compile(r"\[[^\[\]]+\]|\"[^\"]+\"|[\w]+")
RE_CREATE_TABLE = re.compile(
    r"CREATE\s+TABLE\s+((?:\[[^\[\]]+\]|\"[^\"]+\"|[\w]+)(?:\s*\.\s*(?:\[[^\[\]]+\]|\"[^\"]+\"|[\w]+))?)",
    re.IGNORECASE,
)
RE_COLUMNA = re.compile(r"\[([^\[\]]+)\]\s*\[([^\[\]]+)\]")
RE_PK_CONSTRAINT = re.compile(
    r"CONSTRAINT\s+\[?[\w]+\]?\s+PRIMARY\s+KEY(?:\s+(?:CLUSTERED|NONCLUSTERED))?\s*\(([^()]*)\)",
    re.IGNORECASE,
)
# PRIMARY KEY [CLUSTERED|NONCLUSTERED] (...) a nivel de tabla, sin CONSTRAINT con nombre
RE_PK_SIN_NOMBRE = re.compile(
    r"PRIMARY\s+KEY(?:\s+(?:CLUSTERED|NONCLUSTERED))?\s*\(([^()]*)\)",
    re.IGNORECASE,
)
RE_PK_COLUMNA_INLINE = re.compile(r"^\s*\[([^\[\]]+)\].*PRIMARY\s+KEY", re.IGNORECASE)
RE_USE_DB = re.compile(r"^\s*USE\s+(\[[^\[\]]+\]|\"[^\"]+\"|[\w]+)", re.IGNORECASE)

PALABRAS_CLAVE_TABLA = ("FROM", "JOIN", "UPDATE", "INTO", "DELETE", "MERGE")
# Identificador tras la palabra clave: letras/digitos/guion bajo/guion medio (tipico COBOL),
# con calificador de esquema opcional (ej. "dbo.")
RE_TABLA_TRAS_PALABRA_CLAVE = re.compile(
    r"\b(?:{})\b\s+(?:[\w-]+\.)?([\w-]+)".format("|".join(PALABRAS_CLAVE_TABLA)),
    re.IGNORECASE,
)


def cargar_env(carpeta_proyecto):
    """Lee pares VARIABLE=valor desde el .env del proyecto."""
    variables = {}
    ruta_env = os.path.join(carpeta_proyecto, ENV_FILENAME)
    if not os.path.isfile(ruta_env):
        return variables
    with open(ruta_env, "r", encoding="utf-8") as f:
        for linea in f:
            linea = linea.strip()
            if not linea or linea.startswith("#") or "=" not in linea:
                continue
            clave, valor = linea.split("=", 1)
            valor = valor.strip().strip("'").strip('"')
            variables[clave.strip()] = valor

    # Expande referencias tipo ${VARIABLE} a variables ya definidas en el .env
    for clave, valor in variables.items():
        for match in re.finditer(r"\$\{(\w+)\}", valor):
            referencia = variables.get(match.group(1), "")
            valor = valor.replace(match.group(0), referencia)
        variables[clave] = valor
    return variables


def leer_sql(ruta_archivo):
    """Lee el archivo .sql detectando BOM UTF-16 (tipico export de SSMS)."""
    with open(ruta_archivo, "rb") as f:
        datos = f.read()
    if datos.startswith(b"\xff\xfe") or datos.startswith(b"\xfe\xff"):
        return datos.decode("utf-16")
    if datos.startswith(b"\xef\xbb\xbf"):
        return datos.decode("utf-8-sig")
    return datos.decode("utf-8", errors="replace")


def leer_cbl(ruta_archivo):
    """Lee un .CBL con manejo de encoding tolerante (puede ser legado tipo cp1252)."""
    with open(ruta_archivo, "rb") as f:
        datos = f.read()
    try:
        return datos.decode("utf-8")
    except UnicodeDecodeError:
        return datos.decode("cp1252", errors="replace")


def leer_xfd(ruta_archivo):
    """Lee un archivo .xfd (mismo criterio de encoding que IndiceXFD.py)."""
    with open(ruta_archivo, "r", encoding="utf-8", errors="replace") as f:
        return f.read()


def extraer_tabla_sql_xfd(texto):
    """Extrae el 4to campo de la 1ra linea de datos de la Identification Section.

    Devuelve None si el archivo no tiene esa seccion o esta mal formada
    (no se considera error: simplemente ese .xfd no aporta coincidencia).
    """
    en_identification = False
    for linea in texto.splitlines():
        linea = linea.rstrip("\r\n")
        if linea.startswith("#") and "[" in linea and "]" in linea:
            contenido = linea[linea.find("[") + 1:linea.find("]")].strip().lower()
            en_identification = "identification" in contenido
            continue
        if linea.startswith("#") or not linea.strip():
            continue
        if en_identification:
            partes = linea.split(",")
            return partes[3].strip() if len(partes) >= 4 else None
    return None


def quitar_lineas_comentadas(texto):
    """Quita las lineas comentadas (columna 7 con '*', convencion COBOL de formato fijo)."""
    lineas = []
    for linea in texto.splitlines():
        if len(linea) >= 7 and linea[6] == "*":
            continue
        lineas.append(linea)
    return "\n".join(lineas)


def limpiar_identificador(ident):
    """Quita los corchetes o comillas dobles que envuelven un identificador."""
    ident = ident.strip()
    if ident.startswith("[") and ident.endswith("]"):
        return ident[1:-1]
    if ident.startswith('"') and ident.endswith('"'):
        return ident[1:-1]
    return ident


def extraer_nombre_tabla(bloque_nombre):
    """De '[esquema].[tabla]' (o variantes sin corchetes/comillas) devuelve solo 'tabla'."""
    partes = RE_IDENT_PARTE.findall(bloque_nombre)
    return limpiar_identificador(partes[-1])


def extraer_cuerpo_tabla(texto, inicio_parentesis):
    """Devuelve el cuerpo entre el '(' que abre la tabla y su ')' de cierre."""
    profundidad = 0
    for pos in range(inicio_parentesis, len(texto)):
        if texto[pos] == "(":
            profundidad += 1
        elif texto[pos] == ")":
            profundidad -= 1
            if profundidad == 0:
                return texto[inicio_parentesis + 1:pos]
    raise ValueError("Parentesis sin cerrar en definicion de tabla")


def extraer_clave(cuerpo):
    """Extrae los nombres de columna de la clave primaria del cuerpo de la tabla."""
    match = RE_PK_CONSTRAINT.search(cuerpo) or RE_PK_SIN_NOMBRE.search(cuerpo)
    if match:
        columnas = re.findall(r"\[([^\[\]]+)\]", match.group(1))
        return columnas

    clave = []
    for linea in cuerpo.splitlines():
        match_inline = RE_PK_COLUMNA_INLINE.match(linea)
        if match_inline:
            clave.append(match_inline.group(1))
    return clave


def coincide_patron(nombre_columna, patrones):
    """True si el nombre de columna contiene alguno de los textos del patron."""
    nombre_upper = nombre_columna.upper()
    return any(texto in nombre_upper for texto in patrones)


def es_tipo_entero(tipo_columna):
    """True si el tipo de dato de la columna es exactamente 'int'."""
    return tipo_columna.strip().upper() == TIPO_ENTERO


def analizar_tabla(nombre_tabla, cuerpo):
    """Arma el objeto de salida correspondiente a una tabla."""
    clave = extraer_clave(cuerpo)
    clave_set = set(clave)
    columnas = RE_COLUMNA.findall(cuerpo)  # lista de (nombre, tipo)

    empresa_en_clave = False
    empresa_fuera_clave = False
    planta_en_clave = False
    planta_fuera_clave = False
    match_clave_in = []
    match_clave_out = []

    for nombre_columna, tipo_columna in columnas:
        es_empresa = coincide_patron(nombre_columna, PATRON_EMPRESA) and es_tipo_entero(tipo_columna)
        es_planta = coincide_patron(nombre_columna, PATRON_PLANTA) and es_tipo_entero(tipo_columna)
        if not (es_empresa or es_planta):
            continue

        en_clave = nombre_columna in clave_set
        if es_empresa:
            empresa_en_clave = empresa_en_clave or en_clave
            empresa_fuera_clave = empresa_fuera_clave or not en_clave
        if es_planta:
            planta_en_clave = planta_en_clave or en_clave
            planta_fuera_clave = planta_fuera_clave or not en_clave

        if en_clave:
            match_clave_in.append(nombre_columna)
        else:
            match_clave_out.append(nombre_columna)

    return {
        "tabla": nombre_tabla,
        "clave": clave,
        "empresaEnClave": 1 if empresa_en_clave else 0,
        "empresaFueraClave": 1 if empresa_fuera_clave else 0,
        "plantaEnClave": 1 if planta_en_clave else 0,
        "plantaFueraClave": 1 if planta_fuera_clave else 0,
        "matchClaveIN": match_clave_in,
        "matchClaveOUT": match_clave_out,
    }


def extraer_base_datos(texto):
    """Extrae el nombre de BD de la instruccion USE en el 1er renglon con texto."""
    for linea in texto.splitlines():
        if not linea.strip():
            continue
        match = RE_USE_DB.match(linea)
        return limpiar_identificador(match.group(1)) if match else None
    return None


def procesar_sql(texto):
    """Recorre el texto del .sql y devuelve el indice de todas sus tablas (sin filtrar)."""
    tablas = []
    for match in RE_CREATE_TABLE.finditer(texto):
        nombre_tabla = extraer_nombre_tabla(match.group(1))
        inicio_parentesis = texto.find("(", match.end())
        if inicio_parentesis == -1:
            continue
        cuerpo = extraer_cuerpo_tabla(texto, inicio_parentesis)
        tablas.append(analizar_tabla(nombre_tabla, cuerpo))
    return tablas


def es_null_excel(valor):
    """True si el valor de 'audit_fecha' se considera null (celda vacia o texto 'NULL')."""
    if valor is None:
        return True
    if isinstance(valor, str) and valor.strip().upper() == "NULL":
        return True
    return False


def leer_tablas_del_excel(ruta_excel):
    """Lee la hoja 'Integrado' y devuelve [(nombreTabla, auditFechaEsNull), ...]."""
    wb = openpyxl.load_workbook(ruta_excel, read_only=True, data_only=True)
    if HOJA_EXCEL not in wb.sheetnames:
        raise ValueError("El Excel no contiene la hoja '{}'".format(HOJA_EXCEL))
    ws = wb[HOJA_EXCEL]

    encabezados = next(ws.iter_rows(min_row=FILA_ENCABEZADOS, max_row=FILA_ENCABEZADOS, values_only=True))
    try:
        idx_tabla = encabezados.index(COL_NOMBRE_TABLA)
        idx_fecha = encabezados.index(COL_AUDIT_FECHA)
    except ValueError:
        raise ValueError(
            "La hoja '{}' no contiene las columnas '{}' y/o '{}'".format(
                HOJA_EXCEL, COL_NOMBRE_TABLA, COL_AUDIT_FECHA
            )
        )

    filas = []
    for fila in ws.iter_rows(min_row=FILA_ENCABEZADOS + 1, values_only=True):
        nombre_tabla = fila[idx_tabla] if idx_tabla < len(fila) else None
        if not nombre_tabla:
            continue
        valor_fecha = fila[idx_fecha] if idx_fecha < len(fila) else None
        filas.append((str(nombre_tabla).strip(), es_null_excel(valor_fecha)))
    return filas


def armar_pendientes(filas_excel):
    """Deduplica por nombre de tabla (case-insensitive) y separa validas directas de pendientes.

    Devuelve (validas, pendientes): sets de nombres de tabla en mayusculas.
    """
    validas = set()
    pendientes = set()
    for nombre_tabla, es_null in filas_excel:
        clave = nombre_tabla.upper()
        if clave in validas:
            continue
        if not es_null:
            validas.add(clave)
            pendientes.discard(clave)
        elif clave not in validas:
            pendientes.add(clave)
    return validas, pendientes


def listar_cbl_por_fecha(carpeta_fuentes):
    """Lista los .CBL/.cbl de la carpeta, del mas nuevo al mas viejo (mtime)."""
    archivos = [
        os.path.join(carpeta_fuentes, nombre)
        for nombre in os.listdir(carpeta_fuentes)
        if nombre.lower().endswith(".cbl")
    ]
    archivos.sort(key=os.path.getmtime, reverse=True)
    return archivos


def listar_xfd_por_fecha(carpeta_xfd):
    """Lista los .xfd de la carpeta, del mas nuevo al mas viejo (mtime)."""
    archivos = [
        os.path.join(carpeta_xfd, nombre)
        for nombre in os.listdir(carpeta_xfd)
        if nombre.lower().endswith(".xfd")
    ]
    archivos.sort(key=os.path.getmtime, reverse=True)
    return archivos


def validar_pendientes_contra_fuentes(pendientes, carpeta_fuentes):
    """Busca cada tabla pendiente en los .CBL (mas nuevo a mas viejo); devuelve las validadas."""
    if not pendientes:
        return set()

    archivos = listar_cbl_por_fecha(carpeta_fuentes)
    if not archivos:
        raise ValueError("La carpeta de fuentes '{}' no contiene archivos .CBL".format(carpeta_fuentes))

    validadas = set()
    restantes = set(pendientes)
    for ruta_cbl in archivos:
        if not restantes:
            break
        texto = quitar_lineas_comentadas(leer_cbl(ruta_cbl))
        identificadores = {m.group(1).upper() for m in RE_TABLA_TRAS_PALABRA_CLAVE.finditer(texto)}
        encontradas = identificadores & restantes
        if encontradas:
            validadas |= encontradas
            restantes -= encontradas
    return validadas


def validar_pendientes_contra_xfd(pendientes, carpeta_xfd):
    """Busca cada tabla pendiente en los .xfd (mas nuevo a mas viejo); devuelve las validadas."""
    if not pendientes:
        return set()

    archivos = listar_xfd_por_fecha(carpeta_xfd)
    if not archivos:
        raise ValueError("La carpeta XFD '{}' no contiene archivos .xfd".format(carpeta_xfd))

    validadas = set()
    restantes = set(pendientes)
    for ruta_xfd in archivos:
        if not restantes:
            break
        tabla_sql = extraer_tabla_sql_xfd(leer_xfd(ruta_xfd))
        if tabla_sql and tabla_sql.upper() in restantes:
            validadas.add(tabla_sql.upper())
            restantes.discard(tabla_sql.upper())
    return validadas


def resolver_tablas_validas(ruta_excel, carpeta_fuentes, carpeta_xfd):
    """Combina Excel + CBL + XFD y devuelve el set final de tablas validas (mayusculas)."""
    filas_excel = leer_tablas_del_excel(ruta_excel)
    validas, pendientes = armar_pendientes(filas_excel)

    encontradas_cbl = validar_pendientes_contra_fuentes(pendientes, carpeta_fuentes)
    validas |= encontradas_cbl
    pendientes -= encontradas_cbl

    validas |= validar_pendientes_contra_xfd(pendientes, carpeta_xfd)
    return validas


def main():
    carpeta_proyecto = os.environ.get("CARPETA_PROYECTO", PROJECT_ROOT_FALLBACK)
    variables_env = cargar_env(carpeta_proyecto)
    carpeta_proyecto = variables_env.get("CARPETA_PROYECTO", carpeta_proyecto)
    carpeta_datos = variables_env.get("CARPETA_DATOS")
    carpeta_inputs = variables_env.get("CARPETA_INPUTS")

    if not carpeta_datos:
        print("Error: no esta definida la variable CARPETA_DATOS en el .env", file=sys.stderr)
        sys.exit(1)
    if not carpeta_inputs:
        print("Error: no esta definida la variable CARPETA_INPUTS en el .env", file=sys.stderr)
        sys.exit(1)

    ruta_excel = os.path.join(carpeta_datos, ARCHIVO_EXCEL_REL)
    ruta_sql = os.path.join(carpeta_datos, ARCHIVO_SQL_REL)
    carpeta_fuentes = os.path.join(carpeta_datos, CARPETA_FUENTES_REL)
    carpeta_xfd = os.path.join(carpeta_datos, CARPETA_XFD_REL)

    if not os.path.isfile(ruta_excel):
        print("Error: el archivo '{}' no existe".format(ruta_excel), file=sys.stderr)
        sys.exit(1)
    if not os.path.isfile(ruta_sql):
        print("Error: el archivo '{}' no existe".format(ruta_sql), file=sys.stderr)
        sys.exit(1)

    texto_sql = leer_sql(ruta_sql)
    tablas_sql = procesar_sql(texto_sql)
    if not tablas_sql:
        print("Error: el archivo '{}' no contiene sentencias CREATE TABLE".format(ruta_sql), file=sys.stderr)
        sys.exit(1)

    try:
        tablas_validas = resolver_tablas_validas(ruta_excel, carpeta_fuentes, carpeta_xfd)
    except ValueError as e:
        print("Error: {}".format(e), file=sys.stderr)
        sys.exit(1)

    tablas_filtradas = [t for t in tablas_sql if t["tabla"].upper() in tablas_validas]

    fecha_archivo_sql = datetime.datetime.fromtimestamp(os.path.getmtime(ruta_sql))
    ahora = datetime.datetime.now()

    salida = {
        "configuracion": {
            "archivoExcel": ruta_excel,
            "archivoSQL": ruta_sql,
            "fechaArchivoSQL": fecha_archivo_sql.strftime("%Y-%m-%dT%H:%M:%S"),
            "BaseDatos": extraer_base_datos(texto_sql),
            "FechaGeneracion": ahora.strftime("%Y-%m-%dT%H:%M:%S"),
        },
        "tablasSQL": tablas_filtradas,
    }

    ruta_salida = os.path.join(carpeta_inputs, "IndiceSQL.json")
    with open(ruta_salida, "w", encoding="utf-8") as f:
        json.dump(salida, f, indent=2, ensure_ascii=False)

    print("Archivo generado: {} ({} tablas)".format(ruta_salida, len(tablas_filtradas)))


if __name__ == "__main__":
    main()
