# Requerimiento 115651

## Planificación de tareas para elaborar un informe de situación actual

* Obtener lista y estructura de tablas SQL del sistema playa (se extrae desde SQL Managment generando un archivo .sql con los CREATEs de todas las tablas y vistas del servidor)
* Obtener indice de archivos XFD desde una carpeta contenedora
* Tomando las estructuras de las tablas SQL y el índice de archivos XFD, generar informe mostrando :
  - Nombre de tabla SQL y su correspondiente archivo COBOL en caso que exista como tal
  - Si en la clave de cada tabla aparece un campo que identifica la empresa
  - Si en la clave de cada tabla aparece un campo que identifica la planta
  - Si existe un campo que identifica la empresa y no forma parte de la clave
  - Si existe un campo que identifica la planta y no forma parte de la clave
  - Si el contenido del archivo XFD se corresponde con la estructura de la tabla SQL
* Tomando como base el informe generado en el punto anterior y los archivos .CBL encontrados en una carpeta específica, generar informes individuales por tabla con la siguiente información :
  - Programas que usan esa tabla
  - Si se accede en formato COBOL, en sql embebido o ambas opciones
  - El tipo de operación que se realiza en cada programa de esa tabla sabiendo :
    - Si es formato COBOL, indicar si se hace OPEN, READ, WRITE, REWRITE, DELETE, START
    - Si es SQL embebido, indicar si se hace : SELECT (FROM / JOIN), UPDATE, INSERT, DELETE, MERGE 

## Programas Python sugeridos
- IndiceXFD.py -> genera un indice de archivos XFD desde una carpeta contenedora
- BuscaCampoSQL.py -> busca campos en tabla SQL referenciados por el nombre o parte de él
- IndiceFuentes.py -> genera un indice de archivos fuentes COBOL desde una carpeta contenedora
- ListaTablas.py -> Arma informe desde los indices de las tablas
- infoTabla.py -> Arma reporte individual por tabla con información extraida de los fuentes COBOL

# Stack

Python 3 + sqlparse (parseo CREATE TABLE), pandas+openpyxl (reportes), re (XFD y COBOL), SDK anthropic solo para el caso difícil (SQL armado con STRING).

# Módulos (orden de desarrollo)  

* IndiceXFD.py — parser determinístico del formato ACUCOBOL-GT (secciones # [Key Section] / # [Field Section]). Extrae por archivo: nombre tabla, campos clave (orden de aparición en Key Section), todos los campos con offset/longitud. Salida: JSON/CSV.

* BuscaCampoSQL.py — parsea el .sql de CREATEs con sqlparse/regex, extrae tabla, columnas, PK. Función de búsqueda por patrón de nombre (empr*, pla*, etc.).

* IndiceFuentes.py — indexa .CBL: lista programas, SELECT/FD/COPY, bloques EXEC SQL...END-EXEC.

* ListaTablas.py — cruza XFD + SQL: matchea tabla↔COBOL por nombre, aplica la regla "contiene empr/pla" (clave vs no-clave, ambos lados), compara estructura XFD vs CREATE. Salida: Excel con el informe general pedido.

* infoTabla.py — por tabla, recorre .CBL:

  - COBOL nativo: detecta OPEN/READ/WRITE/REWRITE/DELETE/START por regex sobre el nombre de archivo asignado (SELECT ... ASSIGN).
  - SQL embebido directo: regex sobre EXEC SQL para SELECT/INSERT/UPDATE/DELETE/MERGE.
  - Caso STRING (SQL armado dinámicamente, luego EXECUTE IMMEDIATE/PREPARE): el regex identifica el patrón pero no siempre arma la query completa con certeza (fragmentos condicionales). Para este caso puntual, pasar el bloque de código (STRING + variable + EXEC SQL) a la API de Claude para que infiera tabla(s) y verbo SQL resultante. Único punto donde se usa IA.

