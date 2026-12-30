"""DependenciasFuentes.py
Recorre una carpeta de fuentes .CBL y, por cada archivo, detecta sus
dependencias declaradas mediante CALL (literal) y COPY (literal),
clasificando las de CALL en: funcion nativa COBOL, funcion Windows, otro
programa de la misma carpeta, u otro destino no identificado. Las de COPY
(copybooks) solo se listan, sin clasificar.

Uso:
    python DependenciasFuentes.py -c "c:\\desa\\fuentes"
    python DependenciasFuentes.py -c "c:\\desa\\fuentes" -p "PL-206"
    python DependenciasFuentes.py -c "c:\\desa\\fuentes" -t "CALL"
    python DependenciasFuentes.py -c "c:\\desa\\fuentes" -t "copy"
"""
import json
import os
import re
import sys

ENV_FILENAME = ".env"
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT_FALLBACK = os.path.dirname(SCRIPT_DIR)
FX_ACUCOBOL_REL = os.path.join("Inputs", "fx_AcuCobol.json")
FX_WINDOWS_REL = os.path.join("Inputs", "fx_Windows.json")
TIPOS_VALIDOS = ("CALL", "COPY")

RE_CALL_LITERAL = re.compile(r'\bCALL\s+(?:"([^"]+)"|\'([^\']+)\')', re.IGNORECASE)
RE_COPY_LITERAL = re.compile(r'\bCOPY\s+(?:"([^"]+)"|\'([^\']+)\')', re.IGNORECASE)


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
    """Interpreta argumentos de linea de comandos (case-sensitive en los flags)."""
    carpeta = None
    programa = None
    tipo = None
    vistos = set()
    i = 0
    while i < len(argv):
        token = argv[i]
        if token == "-c":
            if "-c" in vistos:
                raise ValueError("La opcion -c esta repetida")
            vistos.add("-c")
            i += 1
            if i >= len(argv):
                raise ValueError("Falta el argumento de la opcion -c")
            carpeta = argv[i]
        elif token == "-p":
            if "-p" in vistos:
                raise ValueError("La opcion -p esta repetida")
            vistos.add("-p")
            i += 1
            if i >= len(argv):
                raise ValueError("Falta el argumento de la opcion -p")
            programa = argv[i]
        elif token == "-t":
            if "-t" in vistos:
                raise ValueError("La opcion -t esta repetida")
            vistos.add("-t")
            i += 1
            if i >= len(argv):
                raise ValueError("Falta el argumento de la opcion -t")
            tipo = argv[i]
        else:
            raise ValueError("Flag no valido: {}".format(token))
        i += 1

    if carpeta is None:
        raise ValueError("Falta la opcion obligatoria -c")

    if tipo is not None and tipo.upper() not in TIPOS_VALIDOS:
        raise ValueError("La opcion -t debe ser \"CALL\" o \"COPY\"")

    tipo = tipo.upper() if tipo is not None else None
    return carpeta, programa, tipo


def resolver_path(path, carpeta_proyecto):
    """Resuelve un path relativo contra CARPETA_PROYECTO."""
    if os.path.isabs(path):
        return path
    return os.path.join(carpeta_proyecto, path)


def cargar_fx_cobol(carpeta_proyecto):
    """Lee el catalogo de rutinas nativas COBOL (Inputs/fx_AcuCobol.json)."""
    ruta = os.path.join(carpeta_proyecto, FX_ACUCOBOL_REL)
    if not os.path.isfile(ruta):
        return set()
    try:
        with open(ruta, "r", encoding="utf-8") as f:
            datos = json.load(f)
        return {str(item.get("routine", "")).upper() for item in datos.get("Routines", [])}
    except (OSError, ValueError, AttributeError):
        return set()


def cargar_fx_windows(carpeta_proyecto):
    """Lee el catalogo de funciones Windows (Inputs/fx_Windows.json), unificando
    las funciones de todas las DLL (win32_functions) junto con los nombres de
    las propias DLL (win32_libraries)."""
    ruta = os.path.join(carpeta_proyecto, FX_WINDOWS_REL)
    if not os.path.isfile(ruta):
        return set()
    try:
        with open(ruta, "r", encoding="utf-8") as f:
            datos = json.load(f)
        funciones = set()
        for lista_funciones in datos.get("win32_functions", {}).values():
            funciones.update(str(nombre).upper() for nombre in lista_funciones)
        funciones.update(str(nombre).upper() for nombre in datos.get("win32_libraries", []))
        return funciones
    except (OSError, ValueError, AttributeError):
        return set()


def listar_archivos_cbl(carpeta):
    """Lista los archivos .cbl/.CBL (no recursivo) de la carpeta indicada."""
    return sorted(
        nombre for nombre in os.listdir(carpeta)
        if os.path.isfile(os.path.join(carpeta, nombre))
        and nombre.lower().endswith(".cbl")
    )


def filtrar_por_programa(archivos, programa):
    """Filtra la lista de archivos .CBL/.cbl al que matchea -p (sin extension, case-insensitive)."""
    if programa is None:
        return archivos
    clave = programa.upper()
    return [
        nombre for nombre in archivos
        if os.path.splitext(nombre)[0].upper() == clave
    ]


def leer_cbl(ruta_archivo):
    """Lee un fuente .CBL tolerando encodings legados (Windows-1252)."""
    with open(ruta_archivo, "rb") as f:
        datos = f.read()
    try:
        return datos.decode("utf-8")
    except UnicodeDecodeError:
        return datos.decode("cp1252", errors="replace")


def quitar_comentarios(texto):
    """Blanquea las lineas comentadas (columna 7 = '*', formato fijo COBOL)."""
    lineas = texto.splitlines()
    limpio = []
    for linea in lineas:
        if len(linea) > 6 and linea[6] == "*":
            limpio.append("")
        else:
            limpio.append(linea)
    return "\n".join(limpio)


def extraer_literales(texto_activo, patron):
    """Devuelve la lista (en orden de aparicion) de literales que matchean el patron dado."""
    literales = []
    for match in patron.finditer(texto_activo):
        literal = match.group(1) if match.group(1) is not None else match.group(2)
        literales.append(literal)
    return literales


def agregar_sin_duplicar(lista, vistos, valor):
    """Agrega valor a lista si no esta ya presente (comparacion sin distinguir mayus/minus)."""
    clave = valor.upper()
    if clave not in vistos:
        vistos.add(clave)
        lista.append(valor)


def clasificar_calls(literales, fx_cobol, fx_windows, nombres_programas):
    """Clasifica cada literal de CALL en su categoria, sin duplicados."""
    fx_cobol_enc, vistos_fx_cobol = [], set()
    fx_windows_enc, vistos_fx_windows = [], set()
    programas_enc, vistos_programas = [], set()
    no_identif_enc, vistos_no_identif = [], set()

    for literal in literales:
        clave = literal.upper()
        if clave in fx_cobol:
            agregar_sin_duplicar(fx_cobol_enc, vistos_fx_cobol, literal)
        elif clave in fx_windows:
            agregar_sin_duplicar(fx_windows_enc, vistos_fx_windows, literal)
        elif clave in nombres_programas:
            agregar_sin_duplicar(programas_enc, vistos_programas, literal)
        else:
            agregar_sin_duplicar(no_identif_enc, vistos_no_identif, literal)

    return {
        "fxCobol": sorted(fx_cobol_enc, key=str.upper),
        "fxWindows": sorted(fx_windows_enc, key=str.upper),
        "programas": sorted(programas_enc, key=str.upper),
        "noIdentificados": sorted(no_identif_enc, key=str.upper),
    }


def listar_copybooks(literales):
    """Arma la lista de copybooks detectados, sin duplicados."""
    copybooks, vistos = [], set()
    for literal in literales:
        agregar_sin_duplicar(copybooks, vistos, literal)
    return copybooks


def analizar_programa(ruta_archivo, fx_cobol, fx_windows, nombres_programas, tipo):
    """Analiza un archivo .CBL y arma su objeto de dependencias (recursos y/o copybooks)."""
    texto_crudo = leer_cbl(ruta_archivo)
    texto_activo = quitar_comentarios(texto_crudo)

    resultado = {"programa": os.path.basename(ruta_archivo)}

    if tipo is None or tipo == "CALL":
        literales_call = extraer_literales(texto_activo, RE_CALL_LITERAL)
        resultado["recursos"] = clasificar_calls(literales_call, fx_cobol, fx_windows, nombres_programas)

    if tipo is None or tipo == "COPY":
        literales_copy = extraer_literales(texto_activo, RE_COPY_LITERAL)
        resultado["copybooks"] = listar_copybooks(literales_copy)

    return resultado


def main():
    carpeta_proyecto = os.environ.get("CARPETA_PROYECTO", PROJECT_ROOT_FALLBACK)
    variables_env = cargar_env(carpeta_proyecto)
    carpeta_proyecto = variables_env.get("CARPETA_PROYECTO", carpeta_proyecto)

    try:
        carpeta_arg, programa_arg, tipo_arg = parsear_argumentos(sys.argv[1:])
    except ValueError as e:
        print("Error: {}".format(e), file=sys.stderr)
        sys.exit(1)

    carpeta = resolver_path(carpeta_arg, carpeta_proyecto)

    if not os.path.isdir(carpeta):
        print("Error: la carpeta '{}' no existe".format(carpeta), file=sys.stderr)
        sys.exit(1)

    archivos = listar_archivos_cbl(carpeta)
    if not archivos:
        print("Error: la carpeta '{}' no contiene archivos .CBL/.cbl".format(carpeta), file=sys.stderr)
        sys.exit(1)

    fx_cobol = cargar_fx_cobol(carpeta_proyecto)
    fx_windows = cargar_fx_windows(carpeta_proyecto)
    nombres_programas = {os.path.splitext(nombre)[0].upper() for nombre in archivos}

    archivos_a_procesar = filtrar_por_programa(archivos, programa_arg)
    if programa_arg is not None and not archivos_a_procesar:
        print(json.dumps({}, indent=2, ensure_ascii=False))
        return

    resultado = [
        analizar_programa(os.path.join(carpeta, nombre), fx_cobol, fx_windows, nombres_programas, tipo_arg)
        for nombre in archivos_a_procesar
    ]

    print(json.dumps(resultado, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
