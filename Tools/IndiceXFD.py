"""IndiceXFD.py
Recorre una carpeta de archivos .XFD (formato ACUCOBOL-GT) y genera por
consola un indice JSON con registro, tabla SQL, clave primaria y campos
de cada archivo.

Uso:
    python IndiceXFD.py -d "<carpeta>"
"""
import datetime
import json
import os
import sys

ENV_FILENAME = ".env"
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT_FALLBACK = os.path.dirname(SCRIPT_DIR)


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
    carpeta = None
    vistos = set()
    i = 0
    while i < len(argv):
        token = argv[i]
        if token == "-d":
            if "-d" in vistos:
                raise ValueError("La opcion -d esta repetida")
            vistos.add("-d")
            i += 1
            if i >= len(argv):
                raise ValueError("Falta el argumento de la opcion -d")
            carpeta = argv[i]
        else:
            raise ValueError("Flag no valido: {}".format(token))
        i += 1

    if carpeta is None:
        raise ValueError("Falta la opcion obligatoria -d")

    return carpeta


def resolver_carpeta(carpeta, carpeta_datos):
    """Resuelve el path de la carpeta -d si no vino en forma absoluta.

    1ra instancia: contra CARPETA_DATOS del .env (si esta definida).
    2da instancia: contra la carpeta desde donde se ejecuta el script.
    """
    if os.path.isabs(carpeta):
        return carpeta
    if carpeta_datos:
        return os.path.join(carpeta_datos, carpeta)
    return os.path.join(os.getcwd(), carpeta)


def detectar_seccion(linea):
    """Devuelve el nombre corto de seccion si la linea es un marcador."""
    if not linea.startswith("#") or "[" not in linea or "]" not in linea:
        return None
    contenido = linea[linea.find("[") + 1:linea.find("]")].strip().lower()
    if "identification" in contenido:
        return "identification"
    if "key" in contenido:
        return "key"
    if "condition" in contenido:
        return "condition"
    if "field" in contenido:
        return "field"
    return None


def agrupar_secciones(lineas):
    """Agrupa las lineas no comentadas por seccion del archivo XFD."""
    secciones = {"identification": [], "key": [], "condition": [], "field": []}
    seccion_actual = None
    for linea in lineas:
        linea = linea.rstrip("\n").rstrip("\r")
        nueva_seccion = detectar_seccion(linea)
        if nueva_seccion:
            seccion_actual = nueva_seccion
            continue
        if linea.startswith("#"):
            continue
        if not linea.strip():
            continue
        if seccion_actual:
            secciones[seccion_actual].append(linea)
    return secciones


def extraer_identificacion(lineas_identification):
    """Extrae archivo nativo y tabla SQL de la primera linea de datos."""
    if not lineas_identification:
        raise ValueError("Identification Section vacia o ausente")
    partes = lineas_identification[0].split(",")
    if len(partes) < 4:
        raise ValueError("Identification Section con formato invalido")
    archivo = partes[2].strip()
    tabla_sql = partes[3].strip()
    if not archivo or not tabla_sql:
        raise ValueError("Identification Section sin archivo o tabla SQL")
    return archivo, tabla_sql


def extraer_clave(lineas_key):
    """Extrae los campos del indice 1 (primario) de la Key Section."""
    if not lineas_key:
        return []  # Key Section vacia: el archivo no define indice primario
    if len(lineas_key) < 2:
        raise ValueError("Key Section con formato invalido")
    try:
        cantidad = int(lineas_key[1].strip())
    except ValueError:
        raise ValueError("Key Section: cantidad de campos de clave invalida")
    campos_clave = lineas_key[2:2 + cantidad]
    if len(campos_clave) != cantidad:
        raise ValueError("Key Section: faltan campos de la clave primaria")
    return [c.strip() for c in campos_clave]


def indexar_campos(lineas_field):
    """Indexa nombre -> (offset, longitud) y extrae el nombre de registro.

    Cada linea de datos tiene el formato:
    offset,longitud,tipo,longitud2,signo,dec,redef,nivel,nombre_campo
    El registro es el nombre_campo de la primer linea con nivel = 01.
    """
    indice = {}
    registro = None
    for linea in lineas_field:
        partes = [p.strip() for p in linea.split(",")]
        if len(partes) < 9:
            continue  # linea de cabecera/conteo, no es un campo
        nivel = partes[7]
        nombre = partes[8]
        if nombre not in indice:
            indice[nombre] = (int(partes[0]), int(partes[1]))
        if registro is None and nivel == "01":
            registro = nombre
    if not indice:
        raise ValueError("Field Section sin campos validos")
    if registro is None:
        raise ValueError("Field Section sin linea de nivel 01 (registro)")
    return indice, registro


def construir_campos_clave(clave, indice_campos):
    """Arma el detalle offset/longitud de cada campo que integra la clave."""
    campos_clave = []
    for nombre in clave:
        if nombre not in indice_campos:
            raise ValueError("Campo de clave '{}' no encontrado en Field Section".format(nombre))
        offset, longitud = indice_campos[nombre]
        campos_clave.append({
            "nombre": nombre,
            "offset": offset,
            "longitud": longitud,
        })
    return campos_clave


def parsear_xfd(ruta_archivo):
    """Parsea un archivo .xfd y devuelve el objeto de indice correspondiente."""
    with open(ruta_archivo, "r", encoding="utf-8", errors="replace") as f:
        lineas = f.readlines()

    secciones = agrupar_secciones(lineas)
    archivo, tabla_sql = extraer_identificacion(secciones["identification"])
    clave = extraer_clave(secciones["key"])
    indice_campos, registro = indexar_campos(secciones["field"])
    campos_clave = construir_campos_clave(clave, indice_campos)

    fecha_archivo = datetime.datetime.fromtimestamp(os.path.getmtime(ruta_archivo))

    return {
        "archivoXFD": os.path.basename(ruta_archivo),
        "fechaArchivo": fecha_archivo.strftime("%Y-%m-%dT%H:%M:%S"),
        "archivo": archivo,
        "tablaSQL": tabla_sql,
        "registro": registro,
        "clave": clave,
        "camposClave": campos_clave,
    }


def listar_archivos_xfd(carpeta):
    """Lista los archivos .xfd (no recursivo) de la carpeta indicada."""
    return sorted(
        nombre for nombre in os.listdir(carpeta)
        if os.path.isfile(os.path.join(carpeta, nombre))
        and nombre.lower().endswith(".xfd")
    )


def main():
    carpeta_proyecto = os.environ.get("CARPETA_PROYECTO", PROJECT_ROOT_FALLBACK)
    variables_env = cargar_env(carpeta_proyecto)
    carpeta_proyecto = variables_env.get("CARPETA_PROYECTO", carpeta_proyecto)

    try:
        carpeta_arg = parsear_argumentos(sys.argv[1:])
    except ValueError as e:
        print("Error: {}".format(e), file=sys.stderr)
        sys.exit(1)

    carpeta_datos = variables_env.get("CARPETA_DATOS")
    carpeta = resolver_carpeta(carpeta_arg, carpeta_datos)

    if not os.path.isdir(carpeta):
        print("Error: la carpeta '{}' no existe".format(carpeta), file=sys.stderr)
        sys.exit(1)

    archivos = listar_archivos_xfd(carpeta)
    if not archivos:
        print("Error: la carpeta '{}' no contiene archivos .xfd".format(carpeta), file=sys.stderr)
        sys.exit(1)

    archivos_xfd = []
    for nombre in archivos:
        ruta_archivo = os.path.join(carpeta, nombre)
        try:
            archivos_xfd.append(parsear_xfd(ruta_archivo))
        except ValueError as e:
            print("Advertencia: archivo '{}' invalido: {}".format(nombre, e), file=sys.stderr)

    salida = {
        "configuracion": {
            "carpetaXFD": carpeta,
            "FechaGeneracion": datetime.datetime.now().strftime("%Y-%m-%dT%H:%M:%S"),
        },
        "archivosXFD": archivos_xfd,
    }

    print(json.dumps(salida, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
