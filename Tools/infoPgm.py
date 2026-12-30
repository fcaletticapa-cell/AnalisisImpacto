"""infoPgm.py
Dados uno o varios programas COBOL (o todos los de una carpeta de fuentes .CBL),
informa que tablas SQL usa cada uno, distinguiendo acceso nativo COBOL y SQL
embebido directo o dinamico armado con STRING. Mismo analisis que infoTabla.py,
pero la salida se agrupa por programa en lugar de por tabla.

Uso:
    python infoPgm.py -c "c:\\desa\\fuentes"
    python infoPgm.py -c "c:\\desa\\fuentes" -t "ETAPA"
    python infoPgm.py -c "c:\\desa\\fuentes" -l "tablas.txt"
    python infoPgm.py -c "c:\\desa\\fuentes" -p "PL-203"
    python infoPgm.py -c "c:\\desa\\fuentes" -pl "programas.txt"
    python infoPgm.py -c "c:\\desa\\fuentes" -a
    python infoPgm.py -c "c:\\desa\\fuentes" -u
    python infoPgm.py -c "c:\\desa\\fuentes" -i
"""
import json
import os
import re
import sys
from datetime import datetime

ENV_FILENAME = ".env"
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT_FALLBACK = os.path.dirname(SCRIPT_DIR)
NOMBRE_INDICE_XFD = "indiceXFD.json"
NOMBRE_INDICE_SQL = "indiceSQL.json"

TEXTO_OBS_NO_APTO = (
    "El proceso se ejecuto leyendo todos los programas desde la carpeta de fuentes. "
    "Es correcto pero no eficiente: generar el indice con 'python infoPgm.py -c ... -i' "
    "permitiria agilizar las proximas consultas."
)
TEXTO_OBS_NO_VIGENTE = (
    "Los datos surgen del indice existente (Inputs/cacheInfCBL.json), que podria estar "
    "desactualizado o incompleto respecto a los fuentes actuales. Se recomienda "
    "regenerarlo con 'python infoPgm.py -c ... -i'."
)

RE_VERBO = re.compile(r"\b(WITH|SELECT|UPDATE|INSERT|DELETE|MERGE)\b", re.IGNORECASE)
RE_EXEC_SQL = re.compile(r"EXEC\s+SQL(.*?)END-EXEC", re.IGNORECASE | re.DOTALL)
RE_DECLARE_CURSOR_FOR = re.compile(r"^\s*DECLARE\s+[\w-]+\s+CURSOR\s+FOR\s+", re.IGNORECASE)
RE_CONTROL_BLOQUE = re.compile(
    r"^\s*(OPEN|FETCH|CLOSE|COMMIT|ROLLBACK|WHENEVER|INCLUDE|"
    r"BEGIN\s+DECLARE\s+SECTION|END\s+DECLARE\s+SECTION)\b",
    re.IGNORECASE,
)
RE_OPEN_BLOQUE = re.compile(r"\bOPEN\b(.*?)\.", re.IGNORECASE | re.DOTALL)
RE_CLOSE_BLOQUE = re.compile(r"\bCLOSE\b(.*?)\.", re.IGNORECASE | re.DOTALL)
RE_STRING_BLOQUE = re.compile(r"\bSTRING\b(.*?)END-STRING", re.IGNORECASE | re.DOTALL)
RE_STRING_INTO = re.compile(r"\bINTO\s+([\w-]+)", re.IGNORECASE)
RE_PREPARE_FROM = re.compile(r"PREPARE\s+[\w-]+\s+FROM\s*:\s*([\w-]+)\b", re.IGNORECASE)
RE_EXECUTE_IMMEDIATE = re.compile(r"EXECUTE\s+IMMEDIATE\s*:\s*([\w-]+)\b", re.IGNORECASE)
RE_LITERAL_U_VAR = re.compile(r'"([^"]*)"|([\w-]+)')
RE_COPY = re.compile(r'\bCOPY\s+"?([\w-]+)(?:\.[\w-]+)?"?', re.IGNORECASE)
RE_TABLA_GENERICA = re.compile(
    r"(?:\bFROM\b|\bJOIN\b|\bUPDATE\b|\bINTO\b|\bMERGE\b(?:\s+INTO)?)"
    r"\s+(?:\w+\.)?([A-Za-z_][\w-]*)",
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


def parsear_argumentos(argv):
    """Interpreta argumentos de linea de comandos (case-sensitive)."""
    tabla = None
    lista = None
    carpeta = None
    programa = None
    lista_programas = None
    todos = False
    sin_tablas = False
    indice = False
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
            todos = True
        elif token == "-u":
            if "-u" in vistos:
                raise ValueError("La opcion -u esta repetida")
            vistos.add("-u")
            sin_tablas = True
        elif token == "-i":
            if "-i" in vistos:
                raise ValueError("La opcion -i esta repetida")
            vistos.add("-i")
            indice = True
        else:
            raise ValueError("Flag no valido: {}".format(token))
        i += 1

    if carpeta is None:
        raise ValueError("Falta la opcion obligatoria -c")
    if tabla is not None and lista is not None:
        raise ValueError("Las opciones -t y -l no pueden usarse juntas")
    if programa is not None and lista_programas is not None:
        raise ValueError("Las opciones -p y -pl no pueden usarse juntas")
    if todos and sin_tablas:
        raise ValueError("Las opciones -a y -u no pueden usarse juntas")
    if indice and (tabla is not None or lista is not None or programa is not None
                   or lista_programas is not None or sin_tablas):
        raise ValueError("La opcion -i no puede usarse junto con -t, -l, -p, -pl ni -u")
    if indice and todos:
        # -a queda sin efecto junto a -i, sin error
        todos = False

    return tabla, lista, carpeta, programa, lista_programas, todos, sin_tablas, indice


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


def construir_diccionario_xfd(carpeta_inputs):
    """Lee indiceXFD.json (en CARPETA_INPUTS) una sola vez y arma un diccionario por tablaSQL en mayusculas.

    Si una tabla aparece mas de una vez en el indice, se conserva la primera.
    """
    ruta_indice = os.path.join(carpeta_inputs, NOMBRE_INDICE_XFD)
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


def construir_diccionario_sql(carpeta_inputs):
    """Lee indiceSQL.json (en CARPETA_INPUTS) una sola vez y arma un diccionario por tabla en mayusculas.

    Si una tabla aparece mas de una vez en el indice, se conserva la primera.
    """
    ruta_indice = os.path.join(carpeta_inputs, NOMBRE_INDICE_SQL)
    if not os.path.isfile(ruta_indice):
        return {}
    try:
        indice = cargar_json_tolerante(ruta_indice)
    except (OSError, ValueError, UnicodeDecodeError):
        return {}

    diccionario = {}
    for entrada in indice.get("tablasSQL", []):
        clave = str(entrada.get("tabla", "")).upper()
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


def construir_patrones_nativo_globales(info_tablas):
    """Arma, una sola vez por ejecucion, un patron combinado por verbo (alternativa de

    todos los archivo/registro conocidos) en lugar de uno por tabla. Evita recorrer el
    texto completo del programa una vez por cada tabla: se recorre una vez por verbo.

    OPEN y CLOSE admiten listar varios archivos (y, en el caso de OPEN, combinar varios
    modos INPUT/OUTPUT/I-O/EXTEND en una misma sentencia), por eso usan un patron de
    solo archivos (sin exigir que este pegado al modo), que se aplica dentro del bloque
    de la sentencia completa (ver RE_OPEN_BLOQUE / RE_CLOSE_BLOQUE y extraer_identificadores_nativo).
    """
    archivos = sorted({it["archivo"] for it in info_tablas if it["archivo"]})
    registros = sorted({it["registro"] for it in info_tablas if it["registro"]})

    patrones = {"OPEN": None, "CLOSE": None, "READ": None, "START": None, "DELETE": None, "WRITE": None, "REWRITE": None}
    if archivos:
        alternativa = "|".join(re.escape(a) for a in archivos)
        patron_archivo = re.compile(r"\b(" + alternativa + r")\b", re.IGNORECASE)
        patrones["OPEN"] = patron_archivo
        patrones["CLOSE"] = patron_archivo
        patrones["READ"] = re.compile(r"\bREAD\s+(" + alternativa + r")\b", re.IGNORECASE)
        patrones["START"] = re.compile(r"\bSTART\s+(" + alternativa + r")\b", re.IGNORECASE)
        patrones["DELETE"] = re.compile(r"\bDELETE\s+(" + alternativa + r")\b", re.IGNORECASE)
    if registros:
        alternativa_r = "|".join(re.escape(r) for r in registros)
        patrones["WRITE"] = re.compile(r"\bWRITE\s+(" + alternativa_r + r")\b", re.IGNORECASE)
        patrones["REWRITE"] = re.compile(r"\bREWRITE\s+(" + alternativa_r + r")\b", re.IGNORECASE)
    return patrones


def extraer_identificadores_nativo(texto_sin_sql, patrones_nativo_globales):
    """Extrae, una sola vez por programa, los identificadores usados con cada verbo nativo.

    OPEN y CLOSE se resuelven en dos pasos: primero se aisla cada sentencia completa
    (desde la palabra OPEN/CLOSE hasta el punto que la termina, pueda estar partida en
    varios renglones), y luego se buscan los archivos conocidos en cualquier posicion
    dentro de esa sentencia, sin importar cuantos modos o listas combine.
    """
    resultado = {}

    patron_archivo = patrones_nativo_globales.get("OPEN")
    abiertos = set()
    cerrados = set()
    if patron_archivo:
        for match in RE_OPEN_BLOQUE.finditer(texto_sin_sql):
            abiertos.update(m.group(1).upper() for m in patron_archivo.finditer(match.group(1)))
        for match in RE_CLOSE_BLOQUE.finditer(texto_sin_sql):
            cerrados.update(m.group(1).upper() for m in patron_archivo.finditer(match.group(1)))
    resultado["OPEN"] = abiertos
    resultado["CLOSE"] = cerrados

    for nombre_op in ("READ", "START", "DELETE", "WRITE", "REWRITE"):
        patron = patrones_nativo_globales.get(nombre_op)
        resultado[nombre_op] = {m.group(1).upper() for m in patron.finditer(texto_sin_sql)} if patron else set()
    return resultado


def detectar_acceso_nativo(archivo_upper, registro_upper, identificadores_nativo):
    """Devuelve la lista de operaciones nativas detectadas (sin duplicados), por simple

    pertenencia a los conjuntos ya extraidos del programa (ver extraer_identificadores_nativo).
    """
    operaciones = []
    if archivo_upper:
        if archivo_upper in identificadores_nativo["OPEN"]:
            operaciones.append("OPEN")
        if archivo_upper in identificadores_nativo["CLOSE"]:
            operaciones.append("CLOSE")
        if archivo_upper in identificadores_nativo["READ"]:
            operaciones.append("READ")
        if archivo_upper in identificadores_nativo["START"]:
            operaciones.append("START")
        if archivo_upper in identificadores_nativo["DELETE"]:
            operaciones.append("DELETE")
    if registro_upper:
        if registro_upper in identificadores_nativo["WRITE"]:
            operaciones.append("WRITE")
        if registro_upper in identificadores_nativo["REWRITE"]:
            operaciones.append("REWRITE")
    return operaciones


def construir_patron_tabla_global(info_tablas):
    """Arma, una sola vez por ejecucion, el patron combinado (alternativa) de todas las

    tablas conocidas, para detectar su uso EMBEBIDO/DINAMICO en un solo pase por bloque
    de texto SQL en lugar de un pase por tabla.
    """
    nombres = sorted({it["tablaSQL"] for it in info_tablas})
    if not nombres:
        return None
    alternativa = "|".join(re.escape(n) for n in nombres)
    return re.compile(
        r"(?:\bFROM\b|\bJOIN\b|\bUPDATE\b|\bINTO\b|\bMERGE\b(?:\s+INTO)?)"
        r"\s+(?:\w+\.)?(" + alternativa + r")\b",
        re.IGNORECASE,
    )


def extraer_accesos_sql_conocidas(bloques_directos, bloques_dinamicos, patron_tabla_global):
    """Detecta, en una sola pasada por bloque, el acceso EMBEBIDO/DINAMICO de las tablas

    conocidas (en lugar de un pase por bloque y por tabla). Devuelve un diccionario
    clave (tablaSQL en mayusculas) -> lista de Accesos.
    """
    if patron_tabla_global is None:
        return {}

    operaciones_embebido = {}
    for verbo, texto_tras_verbo in bloques_directos:
        for match in patron_tabla_global.finditer(texto_tras_verbo):
            clave = match.group(1).upper()
            operaciones_embebido.setdefault(clave, set()).add(verbo)

    operaciones_dinamico = {}
    for verbo, con_frontera, sin_frontera in bloques_dinamicos:
        claves_con = {m.group(1).upper() for m in patron_tabla_global.finditer(con_frontera)}
        claves_sin = {m.group(1).upper() for m in patron_tabla_global.finditer(sin_frontera)}

        for clave in claves_con:
            # Uso cierto: la tabla aparece sin riesgo de quedar partida por una variable
            if verbo is not None:
                operaciones_embebido.setdefault(clave, set()).add(verbo)
            else:
                operaciones_dinamico.setdefault(clave, set()).add("INDETERMINADO")

        for clave in claves_sin - claves_con:
            # Dudoso: la tabla solo aparece si una variable intercalada uniera literales
            if verbo is not None:
                operaciones_dinamico.setdefault(clave, set()).add(verbo)
            else:
                operaciones_dinamico.setdefault(clave, set()).add("INDETERMINADO")

    resultado = {}
    for clave in set(operaciones_embebido) | set(operaciones_dinamico):
        embebido = operaciones_embebido.get(clave, set())
        # Una operacion ya confirmada en EMBEBIDO no se repite como dudosa en DINAMICO
        dinamico = operaciones_dinamico.get(clave, set()) - embebido

        accesos = []
        if embebido:
            accesos.append({"tipoAcceso": "EMBEBIDO", "operaciones": sorted(embebido)})
        if dinamico:
            accesos.append({"tipoAcceso": "DINAMICO", "operaciones": sorted(dinamico)})
        resultado[clave] = accesos
    return resultado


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


def extraer_variables_dinamicas_usadas(texto_activo):
    """Extrae, una sola vez por programa, las variables usadas en PREPARE...FROM o

    EXECUTE IMMEDIATE, para saber (por simple pertenencia) si un bloque STRING arma
    una sentencia dinamica, en lugar de volver a recorrer el texto completo por cada
    bloque STRING encontrado.
    """
    variables = set()
    for match in RE_PREPARE_FROM.finditer(texto_activo):
        variables.add(match.group(1).upper())
    for match in RE_EXECUTE_IMMEDIATE.finditer(texto_activo):
        variables.add(match.group(1).upper())
    return variables


def extraer_bloques_dinamicos(texto_activo, variables_dinamicas):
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

        if variable.upper() not in variables_dinamicas:
            continue

        cuerpo_sin_into = cuerpo_string[:match_into.start()]
        operandos = extraer_literales_y_variables(cuerpo_sin_into)
        con_frontera, sin_frontera = concatenar_variantes(operandos)

        verbo, _ = determinar_verbo(con_frontera)
        if verbo is None:
            verbo, _ = determinar_verbo(sin_frontera)

        bloques.append((verbo, con_frontera, sin_frontera))
    return bloques


def evaluar_tabla_en_programa(archivo_upper, registro_upper, clave, identificadores_nativo, accesos_conocidas):
    """Arma la lista de 'Accesos' (NATIVO/EMBEBIDO/DINAMICO) para una tabla en un programa,

    a partir de lo ya extraido una sola vez por programa (ver extraer_identificadores_nativo
    y extraer_accesos_sql_conocidas): aqui solo se consulta por pertenencia, sin volver a
    recorrer el texto.
    """
    accesos = []

    operaciones_nativo = detectar_acceso_nativo(archivo_upper, registro_upper, identificadores_nativo)
    if operaciones_nativo:
        accesos.append({"tipoAcceso": "NATIVO", "operaciones": operaciones_nativo})

    accesos.extend(accesos_conocidas.get(clave, []))

    return accesos


def extraer_accesos_libres(bloques_directos, bloques_dinamicos):
    """Modo 'todas las tablas': detecta libremente cualquier nombre en posicion de

    tabla dentro de los bloques SQL (embebido y dinamico), sin limitarse a una
    lista conocida. Aplica la misma logica de clasificacion (EMBEBIDO/DINAMICO/
    INDETERMINADO) que evaluar_tabla_en_programa, pero por cada nombre hallado.
    Devuelve un diccionario clave (tablaSQL en mayusculas) -> (grafia original,
    lista de Accesos).
    """
    primera_grafia = {}

    def registrar_grafia(nombre):
        clave = nombre.upper()
        primera_grafia.setdefault(clave, nombre)
        return clave

    operaciones_embebido = {}
    for verbo, texto_tras_verbo in bloques_directos:
        for match in RE_TABLA_GENERICA.finditer(texto_tras_verbo):
            clave = registrar_grafia(match.group(1))
            operaciones_embebido.setdefault(clave, set()).add(verbo)

    operaciones_dinamico = {}
    for verbo, con_frontera, sin_frontera in bloques_dinamicos:
        claves_con = {registrar_grafia(m.group(1)) for m in RE_TABLA_GENERICA.finditer(con_frontera)}
        claves_sin = {registrar_grafia(m.group(1)) for m in RE_TABLA_GENERICA.finditer(sin_frontera)}

        for clave in claves_con:
            # Uso cierto: el nombre aparece sin riesgo de quedar partido por una variable
            if verbo is not None:
                operaciones_embebido.setdefault(clave, set()).add(verbo)
            else:
                operaciones_dinamico.setdefault(clave, set()).add("INDETERMINADO")

        for clave in claves_sin - claves_con:
            # Dudoso: el nombre solo aparece si una variable intercalada uniera literales
            if verbo is not None:
                operaciones_dinamico.setdefault(clave, set()).add(verbo)
            else:
                operaciones_dinamico.setdefault(clave, set()).add("INDETERMINADO")

    resultado = {}
    for clave in set(operaciones_embebido) | set(operaciones_dinamico):
        embebido = operaciones_embebido.get(clave, set())
        # Una operacion ya confirmada en EMBEBIDO no se repite como dudosa en DINAMICO
        dinamico = operaciones_dinamico.get(clave, set()) - embebido

        accesos = []
        if embebido:
            accesos.append({"tipoAcceso": "EMBEBIDO", "operaciones": sorted(embebido)})
        if dinamico:
            accesos.append({"tipoAcceso": "DINAMICO", "operaciones": sorted(dinamico)})

        resultado[clave] = (primera_grafia[clave], accesos)
    return resultado


def armar_entradas_explicitas(nombres, dic_xfd, dic_sql):
    """Resuelve cada tabla pedida (-t o -l) contra indiceXFD.json e indiceSQL.json.

    indiceSQL.json se consulta siempre (tambien aqui, a diferencia de versiones
    anteriores) solo para determinar "indiceReferencia"; no afecta tablaCobol
    ni archivoXFD ni la deteccion de accesos. Devuelve una lista de tuplas
    (tablaSQL, archivo, registro, archivoXFD, indiceReferencia).
    """
    entradas = []
    for nombre in nombres:
        clave = nombre.upper()
        entrada_xfd = dic_xfd.get(clave)
        archivo = entrada_xfd.get("archivo") if entrada_xfd else None
        registro = entrada_xfd.get("registro") if entrada_xfd else None
        archivo_xfd = entrada_xfd.get("archivoXFD") if entrada_xfd else None
        en_sql = clave in dic_sql

        if entrada_xfd and en_sql:
            indice_referencia = "XFD/SQL"
        elif entrada_xfd:
            indice_referencia = "XFD"
        elif en_sql:
            indice_referencia = "SQL"
        else:
            indice_referencia = "Desconocido"

        entradas.append((nombre, archivo, registro, archivo_xfd, indice_referencia))
    return entradas


def armar_entradas_todas(dic_xfd, dic_sql):
    """Combina indiceXFD.json e indiceSQL.json para el modo 'todas las tablas'.

    Prevalece indiceXFD.json ante coincidencia; el resultado queda ordenado
    alfabeticamente por tablaSQL (sin distinguir mayusculas/minusculas).
    """
    vistos = set()
    entradas = []
    for clave, entrada in dic_xfd.items():
        nombre = entrada.get("tablaSQL") or clave
        archivo = entrada.get("archivo")
        registro = entrada.get("registro")
        archivo_xfd = entrada.get("archivoXFD")
        indice_referencia = "XFD/SQL" if clave in dic_sql else "XFD"
        entradas.append((nombre, archivo, registro, archivo_xfd, indice_referencia))
        vistos.add(clave)

    for clave, entrada in dic_sql.items():
        if clave in vistos:
            continue
        nombre = entrada.get("tabla") or clave
        entradas.append((nombre, None, None, None, "SQL"))
        vistos.add(clave)

    entradas.sort(key=lambda e: e[0].upper())
    return entradas


def preparar_tablas(entradas):
    """Paso 1: arma, por cada tabla a analizar, los datos que hacen falta para evaluarla."""
    info_tablas = []
    for nombre, archivo, registro, archivo_xfd, indice_referencia in entradas:
        info_tablas.append({
            "tablaSQL": nombre,
            "clave": nombre.upper(),
            "archivo": archivo,
            "registro": registro,
            "archivoXFD": archivo_xfd,
            "indiceReferencia": indice_referencia,
            "archivo_upper": archivo.upper() if archivo else None,
            "registro_upper": registro.upper() if registro else None,
        })
    return info_tablas


def extraer_nombres_copy(texto_activo):
    """Extrae, en mayusculas, los nombres base (sin extension) de los miembros COPY del programa."""
    return {match.group(1).upper() for match in RE_COPY.finditer(texto_activo)}


def desambiguar_tablacobol_repetido(tablas_detectadas, nombres_copy):
    """Si dos o mas tablas detectadas comparten el mismo tablaCobol, se desambigua

    verificando cual de sus archivoXFD esta confirmado por un COPY del programa
    (nombre base de archivoXFD, sin extension .xfd, presente en nombres_copy).
    Si ninguna se confirma, se descartan todas las de ese grupo; si una se
    confirma, se descartan las demas del grupo.
    """
    grupos = {}
    for indice, tabla in enumerate(tablas_detectadas):
        clave = tabla["tablaCobol"]
        if clave:
            grupos.setdefault(clave, []).append(indice)

    a_eliminar = set()
    for indices in grupos.values():
        if len(indices) < 2:
            continue
        confirmados = []
        for indice in indices:
            archivo_xfd = tablas_detectadas[indice]["archivoXFD"]
            base = os.path.splitext(archivo_xfd)[0].upper() if archivo_xfd else None
            if base and base in nombres_copy:
                confirmados.append(indice)
        if confirmados:
            a_eliminar.update(set(indices) - set(confirmados))
        else:
            a_eliminar.update(indices)

    return [tabla for indice, tabla in enumerate(tablas_detectadas) if indice not in a_eliminar]


def formatear_fecha_modif(timestamp):
    """Formatea un mtime como DD/MM/AAAA HH:MM:SS, en hora local."""
    return datetime.fromtimestamp(timestamp).strftime("%d/%m/%Y %H:%M:%S")


def formatear_fecha_iso(momento):
    """Formatea un datetime como AAAA/MM/DDTHH:MM:SS (fechaCreacion, inicio, fin)."""
    return momento.strftime("%Y/%m/%dT%H:%M:%S")


def procesar_carpeta(archivos, carpeta, info_tablas, modo_libre):
    """Paso 2 y 3: recorre los programas (bucle externo) y evalua las tablas (bucle interno).

    Si modo_libre es True (sin -t ni -l), ademas de las tablas conocidas por los
    indices se detectan libremente otros nombres en posicion de tabla dentro del
    SQL del programa (ver extraer_accesos_libres), y el resultado final queda
    ordenado alfabeticamente por tablaSQL.
    """
    conocidos = {info_tabla["clave"] for info_tabla in info_tablas}
    patrones_nativo_globales = construir_patrones_nativo_globales(info_tablas)
    patron_tabla_global = construir_patron_tabla_global(info_tablas)

    programas_resultado = []
    for nombre_programa in archivos:
        ruta_archivo = os.path.join(carpeta, nombre_programa)

        ultima_modif = formatear_fecha_modif(os.path.getmtime(ruta_archivo))
        texto_crudo = leer_cbl(ruta_archivo)
        texto_activo = quitar_comentarios(texto_crudo)
        texto_sin_sql = blanquear_bloques_exec_sql(texto_activo)
        bloques_directos = extraer_bloques_sql_datos(texto_activo)
        variables_dinamicas = extraer_variables_dinamicas_usadas(texto_activo)
        bloques_dinamicos = extraer_bloques_dinamicos(texto_activo, variables_dinamicas)
        nombres_copy = extraer_nombres_copy(texto_activo)

        identificadores_nativo = extraer_identificadores_nativo(texto_sin_sql, patrones_nativo_globales)
        accesos_conocidas = extraer_accesos_sql_conocidas(bloques_directos, bloques_dinamicos, patron_tabla_global)

        tablas_detectadas = []
        for info_tabla in info_tablas:
            accesos = evaluar_tabla_en_programa(
                info_tabla["archivo_upper"],
                info_tabla["registro_upper"],
                info_tabla["clave"],
                identificadores_nativo,
                accesos_conocidas,
            )
            if accesos:
                tablas_detectadas.append({
                    "tablaSQL": info_tabla["tablaSQL"],
                    "indiceReferencia": info_tabla["indiceReferencia"],
                    "tablaCobol": info_tabla["archivo"],
                    "archivoXFD": info_tabla["archivoXFD"],
                    "Accesos": accesos,
                })

        if modo_libre:
            accesos_libres = extraer_accesos_libres(bloques_directos, bloques_dinamicos)
            for clave, (nombre, accesos) in accesos_libres.items():
                if clave in conocidos:
                    continue
                tablas_detectadas.append({
                    "tablaSQL": nombre,
                    "indiceReferencia": "Desconocido",
                    "tablaCobol": None,
                    "archivoXFD": None,
                    "Accesos": accesos,
                })
            tablas_detectadas.sort(key=lambda t: t["tablaSQL"].upper())

        tablas_detectadas = desambiguar_tablacobol_repetido(tablas_detectadas, nombres_copy)

        programas_resultado.append({
            "archivo": nombre_programa,
            "ultimaModif": ultima_modif,
            "tablas": tablas_detectadas,
        })
    return programas_resultado


def armar_indice_pgm(archivos, carpeta, carpeta_fuentes_resuelta, fecha_creacion):
    """Arma el objeto 'cacheIdxCBL.json': inventario (sin filtros) de los .CBL de -c."""
    programas = []
    for nombre_programa in archivos:
        ruta_archivo = os.path.join(carpeta, nombre_programa)
        programas.append({
            "archivo": nombre_programa,
            "ultimaModif": formatear_fecha_modif(os.path.getmtime(ruta_archivo)),
            "tamanio": os.path.getsize(ruta_archivo),
        })
    return {
        "configuracion": {
            "carpetaFuentes": carpeta_fuentes_resuelta,
            "fechaCreacion": fecha_creacion,
        },
        "cantidadPgm": len(programas),
        "programas": programas,
    }


def resolver_carpeta_inputs_lectura(carpeta_proyecto, variables_env):
    """Resuelve CARPETA_INPUTS del .env, sin crearla (para solo lectura/chequeo)."""
    carpeta_inputs = variables_env.get("CARPETA_INPUTS")
    if not carpeta_inputs:
        carpeta_inputs = os.path.join(carpeta_proyecto, "Inputs")
    return carpeta_inputs


def resolver_carpeta_inputs(carpeta_proyecto, variables_env):
    """Resuelve CARPETA_INPUTS del .env y crea la carpeta si no existe."""
    carpeta_inputs = resolver_carpeta_inputs_lectura(carpeta_proyecto, variables_env)
    os.makedirs(carpeta_inputs, exist_ok=True)
    return carpeta_inputs


def verificar_indice_apto(carpeta_inputs, carpeta):
    """Determina si cacheIdxCBL.json/cacheInfCBL.json son 'aptos' para esta carpeta -c.

    Devuelve (apto, indice_pgm, info_pgm). indice_pgm/info_pgm son None si no apto.
    """
    ruta_indice = os.path.join(carpeta_inputs, "cacheIdxCBL.json")
    ruta_info = os.path.join(carpeta_inputs, "cacheInfCBL.json")
    if not os.path.isfile(ruta_indice) or not os.path.isfile(ruta_info):
        return False, None, None
    try:
        indice_pgm = cargar_json_tolerante(ruta_indice)
        info_pgm = cargar_json_tolerante(ruta_info)
    except (OSError, ValueError, UnicodeDecodeError):
        return False, None, None

    carpeta_indice = indice_pgm.get("configuracion", {}).get("carpetaFuentes", "")
    if os.path.normcase(os.path.normpath(carpeta_indice)) != os.path.normcase(os.path.normpath(carpeta)):
        return False, None, None
    return True, indice_pgm, info_pgm


def verificar_vigente(archivos, carpeta, indice_pgm):
    """True si, para todos los 'archivos' de esta ejecucion, cacheIdxCBL.json tiene

    una entrada con igual 'ultimaModif' que el archivo real en disco.
    """
    dic_indice = {p.get("archivo", "").upper(): p for p in indice_pgm.get("programas", [])}
    for nombre in archivos:
        entrada = dic_indice.get(nombre.upper())
        if entrada is None:
            return False
        modif_actual = formatear_fecha_modif(os.path.getmtime(os.path.join(carpeta, nombre)))
        if entrada.get("ultimaModif") != modif_actual:
            return False
    return True


def filtrar_programas_desde_cache(info_pgm, archivos, carpeta, modo_libre, tablas_pedidas):
    """Arma 'programas' de salida a partir de cacheInfCBL.json en lugar de leer la carpeta.

    Filtra por la lista 'archivos' de esta ejecucion y, si corresponde (-t/-l),
    por las tablas pedidas, respetando el orden de 'tablas_pedidas'.
    """
    dic_cache = {p.get("archivo", "").upper(): p for p in info_pgm.get("programas", [])}

    programas_resultado = []
    for nombre in archivos:
        entrada = dic_cache.get(nombre.upper())
        if entrada is None:
            # No esta en el indice (ej. archivo nuevo, aun no indexado): sin datos de tablas
            ultima_modif = formatear_fecha_modif(os.path.getmtime(os.path.join(carpeta, nombre)))
            tablas = []
        else:
            ultima_modif = entrada.get("ultimaModif")
            tablas_cache = entrada.get("tablas", [])
            if modo_libre:
                tablas = tablas_cache
            else:
                dic_tablas = {t["tablaSQL"].upper(): t for t in tablas_cache}
                tablas = [dic_tablas[t.upper()] for t in tablas_pedidas if t.upper() in dic_tablas]

        programas_resultado.append({
            "archivo": nombre,
            "ultimaModif": ultima_modif,
            "tablas": tablas,
        })
    return programas_resultado


def main():
    momento_inicio = datetime.now()
    carpeta_proyecto = os.environ.get("CARPETA_PROYECTO", PROJECT_ROOT_FALLBACK)
    variables_env = cargar_env(carpeta_proyecto)
    carpeta_proyecto = variables_env.get("CARPETA_PROYECTO", carpeta_proyecto)

    try:
        (tabla, lista_arg, carpeta_arg, programa_arg, lista_programas_arg,
         todos, sin_tablas, indice) = parsear_argumentos(sys.argv[1:])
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

    if indice:
        carpeta_inputs = resolver_carpeta_inputs(carpeta_proyecto, variables_env)
        dic_xfd = construir_diccionario_xfd(carpeta_inputs)
        dic_sql = construir_diccionario_sql(carpeta_inputs)
        entradas = armar_entradas_todas(dic_xfd, dic_sql)
        info_tablas = preparar_tablas(entradas)

        programas_resultado = procesar_carpeta(archivos, carpeta, info_tablas, modo_libre=True)

        indice_pgm = armar_indice_pgm(archivos, carpeta, carpeta, formatear_fecha_iso(momento_inicio))
        info_pgm = {
            "configuracion": {
                "grupoTablas": "Todos",
                "grupoPgms": "Todos",
                "carpetaFuentes": carpeta,
                "modoRespuesta": "Todos",
            },
            "programas": programas_resultado,
        }

        ruta_indice_pgm = os.path.join(carpeta_inputs, "cacheIdxCBL.json")
        ruta_info_pgm = os.path.join(carpeta_inputs, "cacheInfCBL.json")

        with open(ruta_indice_pgm, "w", encoding="utf-8") as f:
            json.dump(indice_pgm, f, indent=2, ensure_ascii=False)
        with open(ruta_info_pgm, "w", encoding="utf-8") as f:
            json.dump(info_pgm, f, indent=2, ensure_ascii=False)

        momento_fin = datetime.now()
        resumen = {
            "archivosGenerados": [
                {"archivo": "cacheIdxCBL.json", "path": ruta_indice_pgm},
                {"archivo": "cacheInfCBL.json", "path": ruta_info_pgm},
            ],
            "inicio": formatear_fecha_iso(momento_inicio),
            "fin": formatear_fecha_iso(momento_fin),
        }
        print(json.dumps(resumen, indent=2, ensure_ascii=False))
        return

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

    # Seleccion de tablas pedidas (no requiere indiceXFD.json todavia: se resuelve
    # recien si hace falta leer la carpeta; si se usa el indice de programas, alcanza
    # con el nombre de las tablas pedidas para filtrar la cache)
    ruta_lista = None
    tablas_pedidas = None
    if tabla is not None:
        tablas_pedidas = [tabla]
        grupo_tablas = tabla
    elif lista_arg is not None:
        ruta_lista = resolver_path(lista_arg, carpeta_datos)
        if not os.path.isfile(ruta_lista):
            print("Error: el archivo '{}' no existe".format(ruta_lista), file=sys.stderr)
            sys.exit(1)
        tablas_pedidas = leer_lista_tablas(ruta_lista)
        grupo_tablas = ruta_lista
    else:
        grupo_tablas = "Todos"

    modo_libre = tabla is None and lista_arg is None

    carpeta_inputs_lectura = resolver_carpeta_inputs_lectura(carpeta_proyecto, variables_env)
    apto, indice_pgm_cache, info_pgm_cache = verificar_indice_apto(carpeta_inputs_lectura, carpeta)

    observaciones = None
    if apto:
        vigente = verificar_vigente(archivos, carpeta, indice_pgm_cache)
        programas_resultado = filtrar_programas_desde_cache(
            info_pgm_cache, archivos, carpeta, modo_libre, tablas_pedidas
        )
        if not vigente:
            observaciones = TEXTO_OBS_NO_VIGENTE
    else:
        dic_xfd = construir_diccionario_xfd(carpeta_inputs_lectura)
        dic_sql = construir_diccionario_sql(carpeta_inputs_lectura)
        if tabla is not None or lista_arg is not None:
            entradas = armar_entradas_explicitas(tablas_pedidas, dic_xfd, dic_sql)
        else:
            entradas = armar_entradas_todas(dic_xfd, dic_sql)
        info_tablas = preparar_tablas(entradas)
        programas_resultado = procesar_carpeta(archivos, carpeta, info_tablas, modo_libre)
        observaciones = TEXTO_OBS_NO_APTO

    if sin_tablas:
        programas_resultado = [p for p in programas_resultado if not p["tablas"]]
    elif not todos:
        programas_resultado = [p for p in programas_resultado if p["tablas"]]

    if programa_arg is not None:
        grupo_pgms = programa_arg
    elif lista_programas_arg is not None:
        grupo_pgms = ruta_lista_programas
    else:
        grupo_pgms = "Todos"

    if todos:
        modo_respuesta = "Todos"
    elif sin_tablas:
        modo_respuesta = "Solo programas sin tablas asociadas"
    else:
        modo_respuesta = "Solo programas con tablas asociadas"

    configuracion = {
        "grupoTablas": grupo_tablas,
        "grupoPgms": grupo_pgms,
        "carpetaFuentes": carpeta,
        "modoRespuesta": modo_respuesta,
    }
    if observaciones:
        configuracion["Observaciones"] = observaciones

    resultado = {
        "configuracion": configuracion,
        "programas": programas_resultado,
    }

    print(json.dumps(resultado, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
