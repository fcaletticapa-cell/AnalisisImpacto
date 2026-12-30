"""BuscaCampoSQL.py
Analiza un archivo .sql con sentencias CREATE TABLE y genera por consola
un indice JSON con nombre de tabla, clave primaria y deteccion de campos
"empresa"/"planta" dentro o fuera de la clave.

Uso:
    python BuscaCampoSQL.py -s "<archivo.sql>"
"""
import datetime
import json
import os
import re
import sys

ENV_FILENAME = ".env"
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT_FALLBACK = os.path.dirname(SCRIPT_DIR)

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
    return variables


def parsear_argumentos(argv):
    """Interpreta argumentos de linea de comandos (case-sensitive)."""
    archivo = None
    vistos = set()
    i = 0
    while i < len(argv):
        token = argv[i]
        if token == "-s":
            if "-s" in vistos:
                raise ValueError("La opcion -s esta repetida")
            vistos.add("-s")
            i += 1
            if i >= len(argv):
                raise ValueError("Falta el argumento de la opcion -s")
            archivo = argv[i]
        else:
            raise ValueError("Flag no valido: {}".format(token))
        i += 1

    if archivo is None:
        raise ValueError("Falta la opcion obligatoria -s")

    return archivo


def resolver_archivo(archivo, carpeta_datos):
    """Resuelve el path del archivo -s si no vino en forma absoluta.

    1ra instancia: contra CARPETA_DATOS del .env (si esta definida).
    2da instancia: contra la carpeta desde donde se ejecuta el script.
    """
    if os.path.isabs(archivo):
        return archivo
    if carpeta_datos:
        return os.path.join(carpeta_datos, archivo)
    return os.path.join(os.getcwd(), archivo)


def leer_sql(ruta_archivo):
    """Lee el archivo .sql detectando BOM UTF-16 (tipico export de SSMS)."""
    with open(ruta_archivo, "rb") as f:
        datos = f.read()
    if datos.startswith(b"\xff\xfe") or datos.startswith(b"\xfe\xff"):
        return datos.decode("utf-16")
    if datos.startswith(b"\xef\xbb\xbf"):
        return datos.decode("utf-8-sig")
    return datos.decode("utf-8", errors="replace")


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
    """Recorre el texto del .sql y devuelve el indice de todas sus tablas."""
    tablas = []
    for match in RE_CREATE_TABLE.finditer(texto):
        nombre_tabla = extraer_nombre_tabla(match.group(1))
        inicio_parentesis = texto.find("(", match.end())
        if inicio_parentesis == -1:
            continue
        cuerpo = extraer_cuerpo_tabla(texto, inicio_parentesis)
        tablas.append(analizar_tabla(nombre_tabla, cuerpo))
    return tablas


def main():
    carpeta_proyecto = os.environ.get("CARPETA_PROYECTO", PROJECT_ROOT_FALLBACK)
    variables_env = cargar_env(carpeta_proyecto)
    carpeta_proyecto = variables_env.get("CARPETA_PROYECTO", carpeta_proyecto)

    try:
        archivo_arg = parsear_argumentos(sys.argv[1:])
    except ValueError as e:
        print("Error: {}".format(e), file=sys.stderr)
        sys.exit(1)

    carpeta_datos = variables_env.get("CARPETA_DATOS")
    ruta_archivo = resolver_archivo(archivo_arg, carpeta_datos)

    if not os.path.isfile(ruta_archivo):
        print("Error: el archivo '{}' no existe".format(ruta_archivo), file=sys.stderr)
        sys.exit(1)

    texto = leer_sql(ruta_archivo)
    tablas = procesar_sql(texto)
    if not tablas:
        print("Error: el archivo '{}' no contiene sentencias CREATE TABLE".format(ruta_archivo), file=sys.stderr)
        sys.exit(1)

    fecha_archivo = datetime.datetime.fromtimestamp(os.path.getmtime(ruta_archivo))

    salida = {
        "configuracion": {
            "archivo": ruta_archivo,
            "fechaArchivo": fecha_archivo.strftime("%Y-%m-%dT%H:%M:%S"),
            "BaseDatos": extraer_base_datos(texto),
        },
        "tablasSQL": tablas,
    }
    print(json.dumps(salida, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
