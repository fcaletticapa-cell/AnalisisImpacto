"""infoTabla.py
Dada una tabla SQL (o una lista de tablas), busca su registro COBOL equivalente
en indiceXFD.json y recorre una carpeta de fuentes .CBL informando en que
programas se usa esa tabla (acceso nativo COBOL, SQL embebido directo o SQL
dinamico armado con STRING).

Uso:
    python infoTabla.py -t "ETAPA" -c "c:\\desa\\fuentes"
    python infoTabla.py -l "tablas.txt" -c "c:\\desa\\fuentes"
    python infoTabla.py -t "ETAPA" -c "c:\\desa\\fuentes" -p "PL-203"
    python infoTabla.py -t "ETAPA" -c "c:\\desa\\fuentes" -pl "programas.txt"
    python infoTabla.py -l "tablas.txt" -c "c:\\desa\\fuentes" -a
    python infoTabla.py -l "tablas.txt" -c "c:\\desa\\fuentes" -u
"""
import json
import os
import re
import sys

ENV_FILENAME = ".env"
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT_FALLBACK = os.path.dirname(SCRIPT_DIR)
INDICE_XFD_REL = os.path.join("Outputs", "indiceXFD.json")

RE_VERBO = re.compile(r"\b(WITH|SELECT|UPDATE|INSERT|DELETE|MERGE)\b", re.IGNORECASE)
RE_EXEC_SQL = re.compile(r"EXEC\s+SQL(.*?)END-EXEC", re.IGNORECASE | re.DOTALL)
RE_DECLARE_CURSOR_FOR = re.compile(r"^\s*DECLARE\s+[\w-]+\s+CURSOR\s+FOR\s+", re.IGNORECASE)
RE_CONTROL_BLOQUE = re.compile(
    r"^\s*(OPEN|FETCH|CLOSE|COMMIT|ROLLBACK|WHENEVER|INCLUDE|"
    r"BEGIN\s+DECLARE\s+SECTION|END\s+DECLARE\s+SECTION)\b",
    re.IGNORECASE,
)
RE_STRING_BLOQUE = re.compile(r"\bSTRING\b(.*?)END-STRING", re.IGNORECASE | re.DOTALL)
RE_STRING_INTO = re.compile(r"\bINTO\s+([\w-]+)", re.IGNORECASE)
RE_LITERAL_U_VAR = re.compile(r'"([^"]*)"|([\w-]+)')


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
    tabla = None
    lista = None
    carpeta = None
    programa = None
    lista_programas = None
    todas = False
    sin_programas = False
    vistos = set()
    i = 0
    while i < len(argv):
        token = argv[i]
        if token == "-t":
            if "-t" in vistos:
                raise ValueError("La opcion -t esta repetida")
            vistos.add("-t")
            i += 1
            if i >= len(argv):
                raise ValueError("Falta el argumento de la opcion -t")
            tabla = argv[i]
        elif token == "-l":
            if "-l" in vistos:
                raise ValueError("La opcion -l esta repetida")
            vistos.add("-l")
            i += 1
            if i >= len(argv):
                raise ValueError("Falta el argumento de la opcion -l")
            lista = argv[i]
        elif token == "-c":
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
        elif token == "-pl":
            if "-pl" in vistos:
                raise ValueError("La opcion -pl esta repetida")
            vistos.add("-pl")
            i += 1
            if i >= len(argv):
                raise ValueError("Falta el argumento de la opcion -pl")
            lista_programas = argv[i]
        elif token == "-a":
            if "-a" in vistos:
                raise ValueError("La opcion -a esta repetida")
            vistos.add("-a")
            todas = True
        elif token == "-u":
            if "-u" in vistos:
                raise ValueError("La opcion -u esta repetida")
            vistos.add("-u")
            sin_programas = True
        else:
            raise ValueError("Flag no valido: {}".format(token))
        i += 1

    if tabla is None and lista is None:
        raise ValueError("Falta la opcion -t o -l")
    if tabla is not None and lista is not None:
        raise ValueError("Las opciones -t y -l no pueden usarse juntas")
    if carpeta is None:
        raise ValueError("Falta la opcion obligatoria -c")
    if programa is not None and lista_programas is not None:
        raise ValueError("Las opciones -p y -pl no pueden usarse juntas")
    if todas and sin_programas:
        raise ValueError("Las opciones -a y -u no pueden usarse juntas")

    return tabla, lista, carpeta, programa, lista_programas, todas, sin_programas


def leer_lista_tablas(ruta_archivo):
    """Lee el archivo -l y devuelve las tablas distintas (dedupe case-insensitive)."""
    with open(ruta_archivo, "r", encoding="utf-8", errors="replace") as f:
        lineas = f.readlines()

    tablas = []
    vistas = set()
    for linea in lineas:
        nombre = linea.strip()
        if not nombre:
            continue
        clave = nombre.upper()
        if clave in vistas:
            continue
        vistas.add(clave)
        tablas.append(nombre)
    return tablas


def resolver_nombre_programa(nombre):
    """Agrega la extension .CBL si el nombre no tiene ninguna extension .CBL/.cbl."""
    if not nombre.lower().endswith(".cbl"):
        return nombre + ".CBL"
    return nombre


def leer_lista_programas(ruta_archivo):
    """Lee el archivo -pl y devuelve los programas distintos (dedupe case-insensitive)."""
    with open(ruta_archivo, "r", encoding="utf-8", errors="replace") as f:
        lineas = f.readlines()

    programas = []
    vistos = set()
    for linea in lineas:
        nombre = linea.strip()
        if not nombre:
            continue
        nombre = resolver_nombre_programa(nombre)
        clave = nombre.upper()
        if clave in vistos:
            continue
        vistos.add(clave)
        programas.append(nombre)
    return programas


def filtrar_archivos_por_programas(archivos, nombres_pedidos):
    """Devuelve el subconjunto de archivos cuyo nombre (case-insensitive) esta en nombres_pedidos."""
    pedidos = {n.upper() for n in nombres_pedidos}
    return [nombre for nombre in archivos if nombre.upper() in pedidos]


def resolver_path(path, carpeta_datos):
    """Resuelve un path relativo (de -c, -l o -pl) si no vino en forma absoluta.

    1ra instancia: contra CARPETA_DATOS del .env (si esta definida).
    2da instancia: contra la carpeta desde donde se ejecuta el script.
    """
    if os.path.isabs(path):
        return path
    if carpeta_datos:
        return os.path.join(carpeta_datos, path)
    return os.path.join(os.getcwd(), path)


def cargar_json_tolerante(ruta_archivo):
    """Carga un JSON detectando su encoding (UTF-8, UTF-8 con BOM o UTF-16).

    Redirecciones de PowerShell (`>`) suelen generar UTF-16LE con BOM en vez
    de UTF-8, por lo que no alcanza con asumir un unico encoding fijo.
    """
    with open(ruta_archivo, "rb") as f:
        datos = f.read()
    if datos.startswith(b"\xff\xfe") or datos.startswith(b"\xfe\xff"):
        texto = datos.decode("utf-16")
    else:
        texto = datos.decode("utf-8-sig")
    return json.loads(texto)


def construir_diccionario_indice(carpeta_proyecto):
    """Lee indiceXFD.json una sola vez y arma un diccionario por tablaSQL en mayusculas.

    Si una tabla aparece mas de una vez en el indice, se conserva la primera.
    """
    ruta_indice = os.path.join(carpeta_proyecto, INDICE_XFD_REL)
    if not os.path.isfile(ruta_indice):
        return {}
    try:
        indice = cargar_json_tolerante(ruta_indice)
    except (OSError, ValueError, UnicodeDecodeError):
        return {}

    diccionario = {}
    for entrada in indice.get("archivosXFD", []):
        clave = str(entrada.get("tablaSQL", "")).upper()
        if clave and clave not in diccionario:
            diccionario[clave] = entrada
    return diccionario


def listar_archivos_cbl(carpeta):
    """Lista los archivos .cbl/.CBL (no recursivo) de la carpeta indicada."""
    return sorted(
        nombre for nombre in os.listdir(carpeta)
        if os.path.isfile(os.path.join(carpeta, nombre))
        and nombre.lower().endswith(".cbl")
    )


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


def blanquear_bloques_exec_sql(texto):
    """Reemplaza los bloques EXEC SQL...END-EXEC por espacios (para uso nativo)."""
    def reemplazo(match):
        return " " * len(match.group(0))
    return RE_EXEC_SQL.sub(reemplazo, texto)


def compilar_patrones_nativo(archivo, registro):
    """Compila los patrones de acceso nativo para un archivo/registro COBOL dados."""
    return [
        ("OPEN", re.compile(r"\bOPEN\s+(?:INPUT|OUTPUT|I-O|EXTEND)\s+" + re.escape(archivo) + r"\b", re.IGNORECASE)),
        ("READ", re.compile(r"\bREAD\s+" + re.escape(archivo) + r"\b", re.IGNORECASE)),
        ("START", re.compile(r"\bSTART\s+" + re.escape(archivo) + r"\b", re.IGNORECASE)),
        ("DELETE", re.compile(r"\bDELETE\s+" + re.escape(archivo) + r"\b", re.IGNORECASE)),
        ("WRITE", re.compile(r"\bWRITE\s+" + re.escape(registro) + r"\b", re.IGNORECASE)),
        ("REWRITE", re.compile(r"\bREWRITE\s+" + re.escape(registro) + r"\b", re.IGNORECASE)),
    ]


def detectar_acceso_nativo(texto_sin_sql, patrones_nativo):
    """Devuelve la lista de operaciones nativas detectadas (sin duplicados)."""
    operaciones = []
    for nombre_op, patron in patrones_nativo:
        if patron.search(texto_sin_sql):
            operaciones.append(nombre_op)
    return operaciones


def compilar_patron_tabla(tabla):
    """Compila el patron que busca la tabla como palabra completa en texto SQL."""
    return re.compile(
        r"(?:\bFROM\b|\bJOIN\b|\bUPDATE\b|\bINTO\b|\bMERGE\b(?:\s+INTO)?)"
        r"\s+(?:\w+\.)?" + re.escape(tabla) + r"\b",
        re.IGNORECASE,
    )


def determinar_verbo(texto):
    """Devuelve el verbo SQL principal (SELECT/UPDATE/INSERT/DELETE/MERGE) o None."""
    match = RE_VERBO.search(texto)
    if not match:
        return None, None
    verbo = match.group(1).upper()
    if verbo == "WITH":
        verbo = "SELECT"
    return verbo, match.start()


def extraer_bloques_sql_datos(texto_activo):
    """Aisla los bloques EXEC SQL...END-EXEC de datos (descarta control y sin verbo).

    Devuelve una lista de (verbo, texto_desde_el_verbo), independiente de la tabla.
    """
    bloques = []
    for match in RE_EXEC_SQL.finditer(texto_activo):
        bloque = match.group(1)

        match_cursor = RE_DECLARE_CURSOR_FOR.match(bloque)
        cuerpo = bloque[match_cursor.end():] if match_cursor else bloque

        if RE_CONTROL_BLOQUE.match(cuerpo):
            continue

        verbo, pos = determinar_verbo(cuerpo)
        if verbo is None:
            continue

        bloques.append((verbo, cuerpo[pos:]))
    return bloques


def extraer_literales_y_variables(cuerpo_string):
    """Devuelve lista ordenada de operandos del STRING: ('lit', texto) o ('var', nombre)."""
    operandos = []
    for match in RE_LITERAL_U_VAR.finditer(cuerpo_string):
        literal, variable = match.group(1), match.group(2)
        if literal is not None:
            operandos.append(("lit", literal))
        elif variable:
            palabra = variable.upper()
            if palabra in ("STRING", "DELIMITED", "BY", "SIZE", "INTO", "END-STRING"):
                continue
            operandos.append(("var", variable))
    return operandos


def concatenar_variantes(operandos):
    """Arma las dos variantes de texto (con y sin frontera en lugar de variables)."""
    con_frontera = []
    sin_frontera = []
    for tipo, valor in operandos:
        if tipo == "lit":
            con_frontera.append(valor)
            sin_frontera.append(valor)
        else:
            con_frontera.append("\x00")
    return "".join(con_frontera), "".join(sin_frontera)


def extraer_bloques_dinamicos(texto_activo):
    """Aisla los bloques STRING+PREPARE/EXECUTE IMMEDIATE con su verbo ya resuelto.

    Devuelve una lista de (verbo_o_None, texto_con_frontera, texto_sin_frontera),
    independiente de la tabla (la tabla se busca despues, por tabla, en Paso 3).
    """
    bloques = []
    for match in RE_STRING_BLOQUE.finditer(texto_activo):
        cuerpo_string = match.group(1)

        match_into = RE_STRING_INTO.search(cuerpo_string)
        if not match_into:
            continue
        variable = match_into.group(1)

        patron_uso = re.compile(
            r"(?:PREPARE\s+[\w-]+\s+FROM\s*:\s*" + re.escape(variable) + r"\b"
            r"|EXECUTE\s+IMMEDIATE\s*:\s*" + re.escape(variable) + r"\b)",
            re.IGNORECASE,
        )
        if not patron_uso.search(texto_activo):
            continue

        cuerpo_sin_into = cuerpo_string[:match_into.start()]
        operandos = extraer_literales_y_variables(cuerpo_sin_into)
        con_frontera, sin_frontera = concatenar_variantes(operandos)

        verbo, _ = determinar_verbo(con_frontera)
        if verbo is None:
            verbo, _ = determinar_verbo(sin_frontera)

        bloques.append((verbo, con_frontera, sin_frontera))
    return bloques


def evaluar_tabla_en_programa(patron_tabla, patrones_nativo, texto_sin_sql, bloques_directos, bloques_dinamicos):
    """Arma la lista de 'Accesos' (NATIVO/EMBEBIDO/DINAMICO) para una tabla en un programa."""
    accesos = []

    if patrones_nativo:
        operaciones_nativo = detectar_acceso_nativo(texto_sin_sql, patrones_nativo)
        if operaciones_nativo:
            accesos.append({"tipoAcceso": "NATIVO", "operaciones": operaciones_nativo})

    operaciones_embebido = set()
    for verbo, texto_tras_verbo in bloques_directos:
        if patron_tabla.search(texto_tras_verbo):
            operaciones_embebido.add(verbo)

    operaciones_dinamico = set()
    for verbo, con_frontera, sin_frontera in bloques_dinamicos:
        if patron_tabla.search(con_frontera):
            # Uso cierto: la tabla aparece sin riesgo de quedar partida por una variable
            if verbo is not None:
                operaciones_embebido.add(verbo)
            else:
                operaciones_dinamico.add("INDETERMINADO")
        elif patron_tabla.search(sin_frontera):
            # Dudoso: la tabla solo aparece si una variable intercalada uniera literales
            if verbo is not None:
                operaciones_dinamico.add(verbo)
            else:
                operaciones_dinamico.add("INDETERMINADO")
        # si no aparece en ninguna variante, se descarta: no hay evidencia de uso

    # Una operacion ya confirmada en EMBEBIDO no se repite como dudosa en DINAMICO
    operaciones_dinamico -= operaciones_embebido

    if operaciones_embebido:
        accesos.append({"tipoAcceso": "EMBEBIDO", "operaciones": sorted(operaciones_embebido)})
    if operaciones_dinamico:
        accesos.append({"tipoAcceso": "DINAMICO", "operaciones": sorted(operaciones_dinamico)})

    return accesos


def preparar_tablas(tablas, diccionario_indice):
    """Paso 1: resuelve cada tabla contra el indice y precompila sus expresiones regulares."""
    info_tablas = []
    for tabla in tablas:
        entrada = diccionario_indice.get(tabla.upper())
        archivo = entrada.get("archivo") if entrada else None
        archivo_xfd = entrada.get("archivoXFD") if entrada else None
        registro = entrada.get("registro") if entrada else None

        info_tablas.append({
            "tablaSQL": tabla,
            "archivo": archivo,
            "archivoXFD": archivo_xfd,
            "patrones_nativo": compilar_patrones_nativo(archivo, registro) if archivo else None,
            "patron_tabla": compilar_patron_tabla(tabla),
            "programas": [],
        })
    return info_tablas


def procesar_carpeta(archivos, carpeta, info_tablas):
    """Paso 2 y 3: recorre los programas (bucle externo) y evalua las tablas (bucle interno)."""
    for nombre_programa in archivos:
        ruta_archivo = os.path.join(carpeta, nombre_programa)

        texto_crudo = leer_cbl(ruta_archivo)
        texto_activo = quitar_comentarios(texto_crudo)
        texto_sin_sql = blanquear_bloques_exec_sql(texto_activo)
        bloques_directos = extraer_bloques_sql_datos(texto_activo)
        bloques_dinamicos = extraer_bloques_dinamicos(texto_activo)

        for info_tabla in info_tablas:
            accesos = evaluar_tabla_en_programa(
                info_tabla["patron_tabla"],
                info_tabla["patrones_nativo"],
                texto_sin_sql,
                bloques_directos,
                bloques_dinamicos,
            )
            if accesos:
                info_tabla["programas"].append({"programa": nombre_programa, "Accesos": accesos})


def main():
    carpeta_proyecto = os.environ.get("CARPETA_PROYECTO", PROJECT_ROOT_FALLBACK)
    variables_env = cargar_env(carpeta_proyecto)
    carpeta_proyecto = variables_env.get("CARPETA_PROYECTO", carpeta_proyecto)

    try:
        (tabla, lista_arg, carpeta_arg, programa_arg, lista_programas_arg,
         todas, sin_programas) = parsear_argumentos(sys.argv[1:])
    except ValueError as e:
        print("Error: {}".format(e), file=sys.stderr)
        sys.exit(1)

    carpeta_datos = variables_env.get("CARPETA_DATOS")
    carpeta = resolver_path(carpeta_arg, carpeta_datos)

    if not os.path.isdir(carpeta):
        print("Error: la carpeta '{}' no existe".format(carpeta), file=sys.stderr)
        sys.exit(1)

    archivos = listar_archivos_cbl(carpeta)
    if not archivos:
        print("Error: la carpeta '{}' no contiene archivos .CBL/.cbl".format(carpeta), file=sys.stderr)
        sys.exit(1)

    ruta_lista_programas = None
    if programa_arg is not None:
        archivos = filtrar_archivos_por_programas(archivos, [resolver_nombre_programa(programa_arg)])
    elif lista_programas_arg is not None:
        ruta_lista_programas = resolver_path(lista_programas_arg, carpeta_datos)
        if not os.path.isfile(ruta_lista_programas):
            print("Error: el archivo '{}' no existe".format(ruta_lista_programas), file=sys.stderr)
            sys.exit(1)
        programas_pedidos = leer_lista_programas(ruta_lista_programas)
        archivos = filtrar_archivos_por_programas(archivos, programas_pedidos)

    ruta_lista = None
    if lista_arg is not None:
        ruta_lista = resolver_path(lista_arg, carpeta_datos)
        if not os.path.isfile(ruta_lista):
            print("Error: el archivo '{}' no existe".format(ruta_lista), file=sys.stderr)
            sys.exit(1)
        tablas = leer_lista_tablas(ruta_lista)
    else:
        tablas = [tabla]

    diccionario_indice = construir_diccionario_indice(carpeta_proyecto)
    info_tablas = preparar_tablas(tablas, diccionario_indice)

    procesar_carpeta(archivos, carpeta, info_tablas)

    if sin_programas:
        info_tablas = [info for info in info_tablas if not info["programas"]]
    elif not todas:
        info_tablas = [info for info in info_tablas if info["programas"]]

    if lista_arg is not None:
        grupo_tablas = ruta_lista
    else:
        grupo_tablas = tabla

    if programa_arg is not None:
        grupo_pgms = programa_arg
    elif lista_programas_arg is not None:
        grupo_pgms = ruta_lista_programas
    else:
        grupo_pgms = "Todos"

    if todas:
        modo_respuesta = "Todos"
    elif sin_programas:
        modo_respuesta = "Solo tablas sin programas asociados"
    else:
        modo_respuesta = "Solo tablas con programas asociados"

    resultado = {
        "parametros": {
            "grupoTablas": grupo_tablas,
            "grupoPgms": grupo_pgms,
            "carpetaFuentes": carpeta,
            "modoRespuesta": modo_respuesta,
        },
        "tablas": [
            {
                "tablaSQL": info["tablaSQL"],
                "archivo": info["archivo"],
                "archivoXFD": info["archivoXFD"],
                "programas": info["programas"],
            }
            for info in info_tablas
        ]
    }

    print(json.dumps(resultado, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
