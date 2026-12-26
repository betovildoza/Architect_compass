# Architect's Compass

[![Python](https://img.shields.io/badge/Python-3.11%20%7C%203.13-3776AB?style=flat-square&logo=python&logoColor=white)](https://python.org)
[![Platform](https://img.shields.io/badge/Platform-Windows-lightgrey?style=flat-square&logo=github&logoColor=white)](https://github.com/betovildoza/Architect_Compass)
[![License](https://img.shields.io/badge/License-MIT-green?style=flat-square)](LICENSE)
[![Stack-Agnostic](https://img.shields.io/badge/Stack-Agnostic-orange?style=flat-square&logo=atom&logoColor=white)](https://github.com/betovildoza/Architect_Compass)
[![Requisitos](https://img.shields.io/badge/Requisitos-requirements.txt-2ecc71?style=flat-square&logo=python&logoColor=white)](#requisitos-e-instalación)
[![Análisis 100% local](https://img.shields.io/badge/An%C3%A1lisis-100%25%20local-2F5D50?style=flat-square)](#límites-conocidos)
[![Nube: no usa](https://img.shields.io/badge/Nube-no%20usa-2F5D50?style=flat-square)](#límites-conocidos)
[![Tu código no sale de tu PC](https://img.shields.io/badge/Tu%20c%C3%B3digo-no%20sale%20de%20tu%20PC-2F5D50?style=flat-square)](#límites-conocidos)

**Escanea un repo y mapea las relaciones entre sus archivos y los símbolos que define cada uno, para que un architect se oriente en el código sin leer cada línea.** La salud estructural del repo, con sus huérfanos y su puntaje, sale como consecuencia de ese mapa.

Compass corre en local, lee el código y no lo modifica: el análisis no usa servicios en la nube, y todo lo que genera va a una carpeta `.map/` dentro del proyecto escaneado. Lo que sale a internet es la primera bajada de las grammars de tree-sitter, desde GitHub, una sola vez por versión (ver [Requisitos e instalación](#requisitos-e-instalación)), y el visor `graph.html`, que baja la librería con la que dibuja (ver [Límites conocidos](#límites-conocidos)). Ninguna de las dos manda tu código.

---

## Para qué sirve

> Todos tenemos esa carpeta v2_final_ahora_si_esta_es.php que nos da miedo borrar. La brújula te dice si realmente alguien la está llamando o si es solo nostalgia.

Entrar a un repo que no escribiste, o que escribiste hace un año, empieza siempre igual: abrir archivos para ver quién llama a quién. Compass hace ese recorrido por vos y deja el resultado en un grafo: qué archivo importa, incluye o carga a cuál, qué servicios externos toca, por dónde entra la ejecución y qué quedó sin conexión visible.

Con ese mapa se responden las preguntas de orientación: por dónde empiezo a leer, qué archivos dependen de este, qué partes usan esta librería. Y también la de la frase de arriba, con un matiz: si Compass no encuentra quién usa un archivo, lo marca como `ambiguous`, no como muerto. El análisis es estático, y hay usos que no dejan rastro en el código (ver [Límites conocidos](#límites-conocidos)).

---

## Cómo lo ve Compass

- **Nodo:** un archivo del proyecto, o un nodo externo `[EXTERNAL:<nombre>]` para un paquete, un servicio o un host.
- **Arista:** una referencia de un archivo a otro que Compass encontró en el código, con su tipo: `import`, `require`, `include`, `src`, `href`, `fetch`, `load`, entre otros.
- **Entry point:** un archivo por donde entra la ejecución, aunque nadie lo importe: un script con `if __name__ == "__main__":`, el `index.php` de la raíz, una plantilla de WordPress.
- **Tier de un archivo:** `connected`, `ambiguous`, `orphan` o `dynamic` (ver [Los tiers de un archivo](#los-tiers-de-un-archivo)).
- **Lector:** cada lenguaje se lee con su lector. Python, con el módulo `ast` de la librería estándar. PHP, JavaScript, TypeScript, HTML y CSS, con tree-sitter, y con expresiones regulares solo si la config lo apaga en ese lenguaje con `language_grammars` (ver [Apagar tree-sitter en un lenguaje](#apagar-tree-sitter-en-un-lenguaje)). Ruby, Go, Rust y Java, con los patrones regex que sume la config (ver [Qué conecta Compass](#qué-conecta-compass)).

---

## Requisitos e instalación

- **Python 3.11 o 3.13.** Son las versiones con las que se usa Compass; otras no están probadas (ver [Límites conocidos](#límites-conocidos) para 3.14).
- **`rich` y tree-sitter, obligatorios.** `rich` dibuja la barra de progreso y la tabla del resumen final. tree-sitter, con `tree-sitter-language-pack`, es el lector de PHP, JavaScript, TypeScript, HTML y CSS: lee lo que un lector regex pierde, como los imports en varias líneas, `export … from` y el `import()` dinámico, y en `symbols.json` suma `kind`, `range` y `signature`. Los dos, con sus topes de versión, están en `requirements.txt`.

Compass no se instala como paquete: se clona en una carpeta de herramientas y se corre desde ahí.

```bash
git clone https://github.com/betovildoza/Architect_Compass <carpeta-de-compass>
```

Las dependencias se instalan en el intérprete con el que corrés Compass, desde la carpeta de Compass:

```bash
python -m pip install -r requirements.txt
```

En Windows conviene un entorno virtual `.venv` dentro de la carpeta de Compass, que es el que usa `compass.bat` (ver [En Windows: `compass.bat`](#en-windows-compassbat)). Se crea y se llena así, desde la carpeta de Compass:

```powershell
python -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
```

Si al intérprete que corre Compass le falta una dependencia, Compass no corre: sale con `3`, dice qué falta y da el comando para instalarla en ese Python.

`tree-sitter-language-pack` no trae las grammars adentro: las baja de los releases de `github.com/xberg-io/tree-sitter-language-pack` la primera vez que se usan, y las guarda en la caché del usuario, en Windows en `%LOCALAPPDATA%\tree-sitter-language-pack\v<versión>\` y en Linux en `~/.cache/tree-sitter-language-pack/v<versión>/`. Por eso la primera corrida necesita red; mientras baja, Compass lo avisa y muestra una barra con la grammar en curso. Sin red, Compass sale con `3` y da el comando para bajarlas.

Trae `mapper_config.json`, la config de base, lista para usar. No hace falta configurar nada para la primera corrida.

---

## Cómo se corre

El punto de entrada es `compass.py`, en la raíz de Compass. Desde la raíz del proyecto que querés mapear:

```bash
python <carpeta-de-compass>/compass.py scan
```

O con la ruta del proyecto explícita, desde cualquier carpeta:

```bash
python <carpeta-de-compass>/compass.py scan <proyecto>
```

Corré `compass.py` con el intérprete en el que instalaste las dependencias: con otro `python` que no las tenga, Compass sale con `3` y da el comando para instalarlas en ese Python. En Windows, con el entorno en `.venv` dentro de la carpeta de Compass:

```powershell
<carpeta-de-compass>\.venv\Scripts\python.exe <carpeta-de-compass>\compass.py scan <proyecto>
```

### Subcomandos

| Subcomando | Qué hace |
|---|---|
| `compass scan [ruta]` | Escanea el proyecto y escribe todas las salidas en `.map/`. Es el subcomando por defecto: `compass` o `compass <ruta>` sin subcomando hacen lo mismo. |
| `compass symbols [ruta]` | Escribe `.map/symbols.json` con las funciones, clases y constantes de cada archivo. Es el único que lo genera. |
| `compass init [ruta]` | Crea `.map/compass.local.json` si falta, y nunca lo pisa. Escribe su ayuda, `.map/compass.local.md`, si falta o si difiere de la de esta versión de Compass. Lo que muestra de la ayuda dice "creado" o "ya existía", aunque la haya reescrito. `scan` hace lo mismo en cada corrida. |
| `compass graph [ruta]` | Vuelve a escribir `graph.html` desde el `atlas.json` y el `connectivity.dot` que ya están, sin escanear. Dibuja menos que `scan`: ver [Límites conocidos](#límites-conocidos). |
| `compass --version` | Muestra la versión. |

### Opciones

| Opción | Dónde | Qué hace |
|---|---|---|
| `-r`, `--root RUTA` | todos | El proyecto a escanear, en lugar de la ruta posicional. Sin ninguna de las dos, la carpeta actual. |
| `-o`, `--output RUTA` | `scan`, `init`, `graph` | La carpeta de salida en lugar de `<proyecto>/.map`. Con `scan` e `init` cambia también dónde se busca y se crea `compass.local.json`; `graph` lee de ahí `atlas.json` y `connectivity.dot`. |
| `-o`, `--output RUTA` | `symbols` | El archivo de salida, en lugar de `<proyecto>/.map/symbols.json`. |
| `-c`, `--config RUTA` | `scan` | Un `mapper_config.json` que reemplaza al de base. Los demás subcomandos aceptan la opción y no la usan (ver [Límites conocidos](#límites-conocidos)). |
| `--full` | `scan` | Ignora la caché y lee todos los archivos. Corrélo una vez después de actualizar Compass: la caché no ve los cambios en el código de Compass. |
| `--no-diff` | `scan` | No compara contra la corrida anterior. |
| `--no-graph` | `scan` | No escribe `graph.html`. |
| `--no-history` | `scan` | No guarda la corrida en `.map/history/`. |
| `--stdout` | `symbols` | Imprime el JSON en vez de escribirlo. Para que salga solo el JSON, sumale `-q` y no uses `-v`. |
| `-v`, `--verbose` | todos | Más detalle, y el stack trace si algo falla. |
| `-q`, `--quiet` | todos | Apaga los encabezados, las barras de progreso, el aviso de la bajada de grammars y lo que cada subcomando imprime al final. No apaga los errores, ni lo que `scan` imprime aparte: el aviso de la config local y el resumen de texto (ver [Límites conocidos](#límites-conocidos)). |

Códigos de salida: `0` si terminó bien; `1` si la ruta del proyecto no existe, si la de `-c` no existe (`scan`), o si `compass graph` no encuentra o no puede leer las salidas de un `scan`; `2` si la línea de comandos está mal escrita o el análisis falló; `3` si al Python que corre Compass le falta una dependencia o una grammar de tree-sitter, con cualquier subcomando y no con `--help` ni `--version`; `130` si se corta con Ctrl+C. Una línea de comandos mal escrita imprime también la ayuda.

`architect_compass.py` y `architect_symbols.py` se conservan para los scripts que ya los llaman: el primero equivale a `compass scan`, y el segundo, corrido suelto, hace lo de `compass symbols` con sus propias opciones (`--root`, `--output`, `--stdout`, `-v`) y sin `symbols_tier`. Corrido suelto, además, `architect_symbols.py` no verifica las dependencias: no sale con `3`, y sin tree-sitter lee JavaScript, TypeScript y PHP con expresiones regulares, sin avisar.

### En Windows: `compass.bat`

`compass.bat`, en la raíz de Compass, llama a `compass.py` desde su propia carpeta. Con esa carpeta en el `PATH`, desde la raíz de cualquier proyecto:

```bat
compass scan
compass symbols
```

`compass.bat` elige el intérprete en este orden: el `.venv` de la carpeta de Compass; si no está, `venv` en la misma carpeta; y si no hay ninguno, el primer `python` del `PATH` que no sea el alias de Windows Store (`WindowsApps`). Sin ningún Python, avisa y sale con `9009`. Git Bash lo muestra como `49`. Si el intérprete que eligió no tiene las dependencias, Compass sale con `3` y da el comando para instalarlas en él.

### En Linux, macOS o Git Bash

No hay lanzador: se llama a `compass.py` con el intérprete, como arriba, o con un alias propio. Con el repo de Compass en el `PATH` de Git Bash, la carpeta `compass/` (el paquete de Python) tapa a `compass.bat`.

`python -m compass` no funciona: el paquete no tiene `__main__.py`.

### Qué lector corrió

`atlas.json` § `audit.scanner_tiers` dice con qué lector se leyó cada lenguaje en la última corrida:

| Valor | Lector |
|---|---|
| `ast` | el módulo `ast` de Python. Python da siempre este valor. |
| `tree-sitter`, `tree-sitter-pack` | tree-sitter |
| `regex`, `html-regex` | expresiones regulares |
| `none` | ninguno: ese lenguaje no dio aristas, y `audit.warnings` lo avisa con `Sin scanner disponible` |

En PHP, JavaScript, TypeScript, HTML y CSS, `regex`, `html-regex` y `none` salen solo cuando la config apaga tree-sitter en ese lenguaje con `language_grammars`, y el resumen de la consola lo avisa (ver [El resumen de la consola](#el-resumen-de-la-consola)).

`compass symbols` lo dice en la consola y en `symbols.json` § `symbols_tier`.

---

## Qué genera: la carpeta `.map/`

`compass scan` escribe todo en `.map/` dentro del proyecto. Cada corrida pisa lo que escribió la anterior, salvo `feedback.log` y `history/`, que acumulan, y `compass.local.json`, que Compass crea si falta y nunca pisa: es la config del proyecto y se edita a mano. Su ayuda, `compass.local.md`, la escribe Compass, y la vuelve a escribir cuando difiere de la de su versión.

El `.map/` de este repo es la salida de Compass corrido sobre su propio código: sirve de ejemplo de cada archivo.

| Archivo | Qué es |
|---|---|
| `atlas.json` | El mapa completo: archivos, aristas, entry points, tiers, ciclos, puntaje y avisos. |
| `atlas.compact.json` | El mismo mapa para pasarle a un modelo: los textos repetidos van en listas al principio (`labels`, `stacks`, `tiers`, `edge_types`, `edge_kinds`) y los nodos y las aristas como índices a esas listas. Conserva el tipo de cada arista y deja afuera las marcas internas de Compass y las llamadas a la librería estándar de Python. |
| `connectivity.dot` | El grafo en formato Graphviz: los archivos agrupados por carpeta de primer nivel, las aristas con su tipo como etiqueta y color, y una leyenda. Se puede ver en cualquier visor de Graphviz. No incluye los `ambiguous` ni marca los entry points: eso está en `graph.html`. |
| `graph.html` | El grafo interactivo, para abrir en el navegador (ver [graph.html](#graphhtml)). |
| `feedback.log` | Una entrada por corrida, la última arriba: salud estructural, puntaje, archivos, ciclos y la diferencia con la corrida anterior. |
| `history/` | Una copia de `atlas.json` por corrida, `AAAAMMDD_HHMM_<proyecto>.json`. Se conservan las últimas (el tope es `compass/metrics.py::HISTORY_MAX_ENTRIES`); la comparación con la corrida anterior sale de acá. |
| `fingerprints.json` | La caché: el hash de cada archivo y lo que dio. Un archivo que no cambió no se vuelve a leer. Se descarta sola si cambia el archivo, la config combinada o el lector de su lenguaje; un cambio en el código de Compass no la descarta, y para eso está `--full`. |
| `compass.local.json`, `compass.local.md` | La config del proyecto, que se edita a mano, y su ayuda, que escribe Compass (ver [Configuración](#configuración)). |
| `symbols.json` | Las funciones, clases y constantes de cada archivo. Solo lo escribe `compass symbols`. |

Todo `.map/` se vuelve a generar corriendo Compass, salvo `compass.local.json` y lo que acumulan `feedback.log` y `history/`. Si versionás `.map/` en un repo público, mirá antes la fila de rutas absolutas en [Límites conocidos](#límites-conocidos).

### `atlas.json`

| Clave | Qué tiene |
|---|---|
| `generated_at`, `project_name` | La hora local de la corrida y el nombre de la carpeta escaneada. |
| `summary` | `total_files`, `relevant_files`, `scanned_files` (leídos en esta corrida) y `reused_from_cache` (tomados de la caché). |
| `files` | Un registro por archivo: `stack`, `tier`, `reason` cuando corresponde, y `metadata` con las referencias que no dieron arista: `calls` (lo que no se resolvió a un archivo ni a un externo), `assets` (imágenes, fuentes y otros binarios) y `filtered_refs` (archivos que la config ignora). |
| `connectivity.outbound` | Las aristas, como texto `origen -> destino`. Un destino externo es `[EXTERNAL:<nombre>]`. No lleva el tipo de arista: el tipo está en `connectivity.dot` y en `atlas.compact.json`. |
| `connectivity.inbound` | Los archivos que coinciden con un patrón `inbound` de la config, como `archivo <- patrón`. |
| `entry_points`, `orphans`, `ambiguous` | Listas de rutas. |
| `cycles` | Cada ciclo como una lista de rutas que empieza y termina en el mismo archivo. |
| `external_tiers` | El tier de cada nodo externo. |
| `stack_map`, `identities` | El stack detectado por carpeta, y los stacks y patrones que se reconocieron en el proyecto. |
| `health` | El puntaje de salud y su desglose (ver [El puntaje de salud](#el-puntaje-de-salud)). |
| `audit` | `structural_health`, `warnings` (los de la config llevan el prefijo `config:`) y `scanner_tiers`. |
| `anomalies` | Los archivos que fallaron al leerse, con su error. |
| `metadata_consolidated` | Lo mismo que `metadata`, al revés: cada destino con los archivos que lo nombran. |
| `graph_filters` | Cuántas referencias se filtraron y por qué, y cuántas aristas se dibujaron. |
| `delta` | Lo que cambió desde la corrida anterior: archivos, aristas, huérfanos, ciclos y puntaje. No está en la primera corrida ni con `--no-diff`. |

Todas las rutas son relativas a la raíz del proyecto, con `/` como separador.

### `symbols.json`

`compass symbols` analiza solo archivos Python, JavaScript/TypeScript y PHP, y escribe en `.map/symbols.json` las funciones, clases y constantes de cada uno. Los archivos de esos lenguajes que no definen ninguna quedan fuera de `files` sin aviso, y los que no se pudieron leer o parsear van a `warnings`. En `stats`, `files_scanned` cuenta los archivos analizados y `files_with_symbols` los que aparecen en `files`. HTML, CSS y JSON no se analizan ni se cuentan.

Cada archivo de `files` lleva `language`, `functions`, `classes` y `constants`. Con tree-sitter, los símbolos de JavaScript, TypeScript y PHP suman `kind`, `range` y `signature`; los de Python llevan `range` también sin tree-sitter. La versión del formato está en `version`.

Lo que viene: que `symbols.json` y el final de `compass symbols` nombren los archivos que se leyeron y no tienen símbolos (FEA004). Lo que hoy pierde `symbols.json` está en [Límites conocidos](#límites-conocidos).

---

## Cómo se lee el mapa

### `graph.html`

![graph.html de Compass corrido sobre su propio código](capturas/graph-html.jpg)

Se abre en el navegador. Se mueve con el mouse: la rueda acerca, arrastrar desplaza, y pasar por un nodo muestra su ruta completa, cuántas aristas le llegan y, si corresponde, su tier de externo o que es entry point. Los botones de arriba a la derecha encuadran el grafo (`Fit`), congelan o sueltan la simulación (`Toggle Physics`) y lo bajan como imagen (`PNG`).

![Acercamiento a graph.html: cada flecha lleva su tipo](capturas/graph-html-detalle.jpg)

La leyenda, arriba a la izquierda, explica los colores:

- **Conectado:** un archivo con aristas.
- **Hub:** un archivo al que le llegan muchas aristas (el umbral está en la leyenda). Suele ser el centro de algo.
- **Entry point:** borde dorado. Es un buen lugar para empezar a leer.
- **Ambiguo:** Compass no encontró quién lo usa. No quiere decir que esté muerto (ver abajo).
- **Huérfano:** coincide con un patrón de descarte, como `.bak` o `_old`.
- **En ciclo:** participa de un ciclo de dependencias.
- **Externos por tier:** `service`, `wrapper`, `package` o `stdlib`, cada uno con su color.

Cada flecha lleva su tipo como etiqueta y color, como `import` en el acercamiento de arriba. Una forma de orientarse: arrancar por los entry points, seguir sus flechas hasta los hubs, y mirar qué externos cuelgan de cada parte.

### Los tiers de un archivo

| Tier | Cuándo |
|---|---|
| `connected` | Es origen o destino de alguna arista, o es entry point. |
| `ambiguous` | No tiene aristas, no es entry point y no coincide con ningún patrón de descarte. Es "el análisis estático no alcanza", no "está muerto": puede ser un script que se corre a mano o un archivo que un framework carga por convención. |
| `orphan` | No tiene aristas, no es entry point, y coincide con un patrón de descarte: una extensión como `.bak` o `.old`, un sufijo como `_old` o `_backup`, o una carpeta como `archive/` o `deprecated/`. Los patrones de base están en `compass/defaults.py::DEFAULT_ORPHAN_PATTERNS`, y la config puede sumar otros con `orphan_patterns`. |
| `dynamic` | Está declarado en `dynamic_deps` de la config, como dueño o como destino. |

Por eso `Orphans: 0` no quiere decir que todo conecta: lo suelto está en `ambiguous`. Para entender por qué un archivo quedó `ambiguous`, buscá cómo se llega a él en el código y fijate si esa forma está en [Límites conocidos](#límites-conocidos): muchos sueltos son eso, y se resuelven declarándolos en `dynamic_deps`.

### Entry points

Compass marca como entry point:

- un `.py` con `if __name__ == "__main__":`;
- un `.py` que levanta un servidor con `waitress.serve`, `uvicorn.run` o `hypercorn.run`, con más de un argumento (gunicorn no se reconoce; ver [Límites conocidos](#límites-conocidos));
- un script que lanza un `.bat` o un `.sh` de la raíz del proyecto;
- lo que declara el `package.json` de la raíz en `main`, `bin` o `scripts.start`;
- `index.php`, `index.html` o `index.htm` de la raíz;
- un HTML que carga un JavaScript con `fetch` o `WebSocket` a rutas locales, como un dashboard;
- en un tema de WordPress, las plantillas de la jerarquía de plantillas y los archivos que WordPress carga por convención, como `style.css` o `functions.php`.

### Externos

Un nodo externo es `[EXTERNAL:<nombre>]`, y su tier dice qué es:

- **`service`:** una URL `http` o `https` literal en el código (el nodo es el host), o un import que coincide con un servicio de `external_services` en la config, como el SDK de un proveedor. Las URLs a `localhost` y a redes privadas no son externos: se descartan.
- **`package`:** un paquete. En Python y JavaScript/TypeScript, un import que no resuelve a un archivo del proyecto se convierte automáticamente en un nodo `[EXTERNAL:<paquete>]`, con el primer segmento del import como nombre. Los imports relativos quedan afuera, y en Python también la biblioteca estándar, salvo que se active `external_include_stdlib`. En PHP no hay auto-promoción: un `require`/`include` sin resolver solo pasa a ser externo si es una URL o si coincide con `external_services` o `unify_external_nodes`. Si no, queda registrado en los metadatos del archivo, sin arista. Las sentencias `use` de PHP no se analizan. Mostrar las dependencias externas de PHP es lo que viene (FEA003).
- **`stdlib`:** un módulo de la librería estándar de Python, cuando `external_include_stdlib` está activo.
- **`wrapper`:** un nombre declarado en `graph.external_wrappers`, como una función propia que envuelve las llamadas HTTP. **Sin testigo:** se probó con datos de prueba y nunca se vio un nodo `wrapper` en el grafo de un proyecto real (TST006).

### El puntaje de salud

Compass da dos números, y ninguno es el objetivo del mapa: describen su forma.

**Health Score** (`health.total`, de 0 a 100) es un promedio ponderado de cuatro dimensiones:

| Dimensión | Qué mide |
|---|---|
| `orphans` | La proporción de archivos que no son `orphan`. Un `ambiguous` no resta. |
| `connectivity` | Cuántas aristas recibe en promedio cada archivo; llega al máximo con una por archivo. Cuenta aristas, no archivos: dos imports del mismo archivo suman dos. |
| `dead_exports` | La proporción de archivos que no son "export muerto". Es una aproximación: Compass no lee qué exporta cada archivo. Cuenta los archivos que tienen aristas de salida y ninguna de entrada, y entre ellos caen también los entry points, como el script principal que nadie importa, y los declarados en `dynamic_deps`. |
| `external_deps` | La proporción de aristas que no van a un externo. |

Los pesos están en `mapper_config.json` § `scoring_weights.health_weights`. La config del proyecto los puede cambiar: los que no nombra salen de la base. Si después de combinarlos falta una dimensión o no suman 1, Compass usa los pesos por defecto y lo avisa en `audit.warnings`. Los ciclos se reportan en `cycles` y no restan puntaje: un ciclo es información de arquitectura, no un defecto en sí.

**Salud estructural** (`audit.structural_health`, en porcentaje) es la proporción de archivos "relevantes": los que tienen al menos una arista de salida o coinciden con un patrón `inbound` de la config. Los `.js` y `.css` cuentan siempre como relevantes. No mide si el archivo se usa: uno que otros importan y que no importa nada cuenta como no relevante. Que esta métrica se corrija, se reemplace o salga está en evaluación (ver [Límites conocidos](#límites-conocidos)).

### El resumen de la consola

![Salida de compass scan y compass symbols con rich: Health Score y las tablas de resumen](capturas/resumen-scan-rich.jpg)

Al terminar, `compass scan` imprime dos bloques:

1. **Un resumen de texto:** la salud estructural, el puntaje con su desglose, los ciclos, las referencias filtradas, la diferencia con la corrida anterior, los avisos de la config (`CONFIG WARNINGS`) y, si la salud estructural es baja, una sugerencia.
2. **Las cifras de la corrida:** una tabla con colores, con la barra de progreso arriba, que da el puntaje, la salud estructural, los archivos, los huérfanos (`Orphans`), los sueltos (`Ambiguous`), los ciclos, los externos y las aristas dibujadas, y abajo dónde quedaron las salidas. `Ambiguous` sale en amarillo si hay alguno y nunca en rojo, porque un `ambiguous` no es un huérfano (ver [Los tiers de un archivo](#los-tiers-de-un-archivo)). Si la config apaga tree-sitter en un lenguaje con `language_grammars`, debajo de la tabla sale un aviso en amarillo con los lenguajes que se leyeron con regex y los que quedaron sin lector.

---

## Qué conecta Compass

Lo marcado **sin testigo** está implementado y no se vio en el grafo de un proyecto real.

| Qué | Cómo |
|---|---|
| **Imports de Python** | `import x`, `from x import y` y los relativos. `from paquete import X` va al submódulo que define `X` si el `__init__.py` lo reexporta. |
| **Archivos que Python carga por ruta literal** | `open("x")`, `json.load(open("x"))`, `Path("x").read_text()` y `read_bytes()`, `send_file` y `send_from_directory` de Flask, y `VAR = base / "x.json"`: ahí Compass no evalúa `base`, y busca `x.json` por nombre cerca del archivo que lo carga. |
| **Imports de JavaScript y TypeScript** | `import`, `export … from`, `require()` e `import()` con una ruta literal. |
| **PHP** | `include` y `require` (también `_once`), con `__DIR__ .` y concatenación de literales, y con una variable asignada antes en el mismo archivo con `__DIR__` o `dirname(__DIR__)` (`$f = __DIR__ . '/x.php'; require $f;`). |
| **WordPress** | `wp_enqueue_script`, `wp_enqueue_style` y sus `register`, `get_template_part`, `locate_template`, `get_header`, `get_footer`, `get_sidebar` y `comments_template`, con `get_template_directory_uri()` y sus pares, y `"$var/ruta"` cuando `$var` se asignó con una de esas funciones en el mismo archivo. Las plantillas del tema son entry points. |
| **HTML** | `<script src>`, `<link href>`, `<img src>`, `<form action>`, `<iframe>`, `<video>`, `<audio>` y `<source>`, y `fetch()` con una ruta literal en un script en línea. No `<a href>` (ver [Límites conocidos](#límites-conocidos)). |
| **El HTML de una plantilla del servidor** | `<link>`, `<script>` e `<img>` escritos dentro de un `.php`. En `.twig`, `.blade.php`, `.erb`, `.jsp` y `.ejs`, **sin testigo**. |
| **CSS** | `@import` entre hojas, en sus cuatro formas: `"..."`, `'...'`, `url("...")` y `url(...)`. La cascada de `@import` en un proyecto real, **sin testigo**. |
| **URLs** | Una URL `http` o `https` literal da un externo por host, esté donde esté en el código: también en un docstring de Python o en un texto que no se usa para conectarse. Las llamadas HTTP que conoce la config (`requests`, `httpx`, `fetch`, `axios`, `wp_remote_get` y otras) con una URL literal dan aristas `fetch`. |
| **Rutas que sirve un framework** | `/static/...` de Flask y FastAPI se traduce a la carpeta en disco. |
| **Comentarios** | El código comentado no da aristas, en HTML, CSS, JavaScript, TypeScript, PHP y Python. |
| **Otros lenguajes** | Con un patrón propio en `definitions` (ver [Configuración](#configuración)). Compass reconoce por extensión Ruby, Go, Rust y Java, pero no trae patrones para ellos: hay que sumar su extensión a `text_extensions` y escribirlos. |

Las referencias a imágenes, fuentes y otros binarios no dan aristas: quedan en `metadata.assets` del archivo que las nombra.

---

## Configuración

### Dónde vive

- **`mapper_config.json`**, en la carpeta de Compass: la config de base, para todos los proyectos. Trae los patrones por lenguaje, los marcadores de stack, los servicios externos conocidos, las funciones de WordPress y lo que se ignora. Con `-c`, `scan` usa otra en su lugar.
- **`.map/compass.local.json`**, en cada proyecto: lo propio de ese proyecto. Se crea en la primera corrida con los campos más usados, vacíos. La ayuda de cada campo, con su sintaxis y sus ejemplos, está en `.map/compass.local.md`, al lado: la escribe Compass, y la actualiza cuando difiere de la de su versión. Un `compass.local.json` creado por una versión anterior trae bloques `_example_*`, que Compass no lee y se pueden borrar.

Lo que vale para todo proyecto de un lenguaje está además en el código, en `compass/defaults.py`: los cargadores de archivos de Python, el lector tree-sitter de cada lenguaje, los patrones de huérfano y las extensiones de plantilla que llevan HTML. La config los extiende y no los puede quitar, salvo el lector tree-sitter de un lenguaje, que se puede apagar.

Un `.map/mapper_config.json` en el proyecto es el formato viejo: Compass lo lee si no hay `compass.local.json`, y avisa que hay que renombrarlo.

### Cómo se combinan

La config del proyecto se suma a la de base, no la reemplaza, para no tener que copiar la base en cada proyecto:

- Una entrada de `definitions` con el mismo `name` que una de base la reemplaza entera; una con `name` nuevo se agrega.
- En los demás campos, las listas se suman sin repetir, los diccionarios se combinan clave por clave, y cada valor otra vez por su tipo: en una entrada de `loader_calls` con el mismo nombre que una de la base, la clave del proyecto pisa la misma clave de la base y las demás quedan. Los valores sueltos se pisan. Vale para todos los campos que lee Compass, también `loader_calls`, `path_functions`, `orphan_patterns` y `html_bearing_extensions`: declarar uno propio no hace perder los de base.
- `_remove` funciona hoy en `basal_rules`: `asset_extensions_remove`, `ignore_folders_remove`, `ignore_patterns_remove` e `ignore_files_remove` restan de la lista de base. Con `"ignore_folders_remove": ["tests"]`, por ejemplo, se escanean las carpetas `tests`, que la base excluye. Uno que no es una lista se ignora y se avisa.
- Un valor con otro tipo que el que espera Compass se ignora, queda el de base y Compass lo avisa. En el primer nivel se compara con el tipo del campo: una lista en `loader_calls`, que es un diccionario, no se usa. Dentro de un campo, con el tipo de la misma clave en la base: un texto en `basal_rules.ignore_folders`, que en la base es una lista, no se usa. Una clave que la base no tiene entra como viene.
- Una clave que empieza con `_` se ignora.

Al final de cada `scan`, Compass revisa `compass.local.json` y avisa en `CONFIG WARNINGS` y en `audit.warnings`, sin cortar la corrida: rutas de `dynamic_deps` que no existen, un `stack` de `definitions` que no está en `stack_markers`, claves desconocidas, un valor con otro tipo que el que espera Compass, en el primer nivel o dentro de un campo, archivos del formato viejo en `.map/`, y un bloque `_example_*` editado creyendo que era el campo activo.

### Lo que más se usa

| Clave | Para qué |
|---|---|
| `basal_rules.ignore_folders` | Carpetas que no se escanean, por nombre exacto a cualquier profundidad (`vendor`, no `src/vendor`). La base ya excluye, entre otras, `node_modules`, `vendor`, `dist`, `build`, `.venv` y `tests`. |
| `basal_rules.ignore_files` | Archivos puntuales, por ruta relativa exacta. |
| `basal_rules.ignore_patterns` | Patrones de nombre con comodines (`*.min.js`), contra el nombre y contra la ruta. |
| `basal_rules.text_extensions` | Las extensiones que se leen. |
| `basal_rules.asset_extensions` | Las extensiones de binarios, que no dan aristas. |
| `dynamic_deps` | Lo que el análisis estático no puede ver: un archivo que carga otros por autoloader, hook o ruta armada en tiempo de ejecución. La clave es el archivo que carga, y el valor, una nota, una lista de archivos que carga, o los dos (`{"description": ..., "targets": [...]}`). Los declarados pasan al tier `dynamic`. |
| `external_services` | Servicios externos propios: `label` es el nombre del nodo, `match` los nombres de import que lo delatan, y `match_urls` patrones contra el host de una URL. |
| `definitions` | Patrones propios por lenguaje (ver abajo). |
| `stack_markers` | Archivos y carpetas que delatan un stack propio. Pesan en este orden: lock files (`lock_files`), marcadores de framework (`framework_markers`), marcadores de contenido (`content_markers`) y, para desempatar, la extensión mayoritaria (`extensions`). |
| `graph.*` | El dibujo: colores, formas, la dirección del `.dot` (`rankdir`), los nombres de `external_wrappers`, las aristas que no se dibujan (`ignore_outbound_patterns`) y la URL de la librería de `graph.html` (`vis_network_cdn_url`). |
| `scoring_weights.health_weights` | Los pesos del puntaje. |
| `language_grammars` | Apagar tree-sitter en un lenguaje (ver abajo). |
| `external_include_stdlib` | `true` para dibujar la librería estándar de Python como externos `stdlib`. |
| `loader_calls` | Funciones propias que cargan un archivo por su ruta, como las de WordPress que trae la base: qué argumento lleva la ruta (`arg`), su extensión por defecto (`ext_default`), el lenguaje del archivo que llama (`language`, sin el cual la llamada no se busca) y el tipo de arista (`edge_type`). La sintaxis completa está en `.map/compass.local.md`. |
| `path_functions` | Funciones que devuelven una carpeta conocida, como `get_template_directory_uri`, para resolver las rutas que las usan: el valor es `{theme_root}`, `{plugins_root}` o `{source_dir}`. |
| `orphan_patterns` | Extensiones (`extensions`), finales de nombre (`name_suffixes`) y carpetas (`folder_segments`) que marcan un archivo como `orphan`, sumados a los de `compass/defaults.py`. |
| `html_bearing_extensions` | Extensiones de plantilla que además se leen como HTML, sumadas a las de `compass/defaults.py`. La extensión tiene que estar también en `basal_rules.text_extensions`. |

### Un patrón propio

Una entrada de `definitions` tiene:

- `name`: único. Si coincide con uno de base, lo reemplaza entero; para sumar patrones a un lenguaje, usá un `name` nuevo.
- `language` (o `languages`): los patrones solo corren sobre archivos de ese lenguaje. Sin ninguno de los dos, corren sobre todos.
- `patterns.outbound`: expresiones regulares con un grupo de captura; el grupo es la ruta del destino. Un patrón que no compila o que no tiene grupo se descarta sin aviso.
- `patterns.inbound`: expresiones regulares sin grupo; una coincidencia va a `connectivity.inbound`, cuenta para `identities` y marca el archivo como relevante.
- `stack` (opcional): limita los patrones `inbound` a los archivos de ese stack.
- `tier` (opcional): si está, tiene que ser `regex_fallback`; con otro valor, sus patrones `outbound` no se usan.

Los patrones `outbound` los usa solo el lector regex. Con tree-sitter activo para un lenguaje, los de ese lenguaje no corren, y los lectores de Python, HTML y CSS no los usan nunca. Para que un patrón propio de PHP, JavaScript o TypeScript cuente con tree-sitter instalado, hoy hay que apagar tree-sitter para ese lenguaje (ver [Límites conocidos](#límites-conocidos)).

### Apagar tree-sitter en un lenguaje

```json
"language_grammars": {"php": "regex"}
```

`"regex"` o `null` apagan tree-sitter para ese lenguaje en ese proyecto, y Compass lo lee con regex. Para CSS no sirve hoy: con el lector apagado, CSS queda sin lector y sus `@import` no dan aristas.

---

## Límites conocidos

Antes de tomar un nodo suelto o una arista que falta por un error, buscá su forma acá.

### Lo que el análisis estático no ve

| Qué pasa | Qué hacer hoy | Ticket |
|---|---|---|
| Una ruta armada en tiempo de ejecución no da arista: una variable, una concatenación con variables, un f-string, `__import__(nombre)`. Compass solo sigue rutas literales, y si no resuelve una referencia con certeza no dibuja nada antes que adivinar. | Declararla en `dynamic_deps`. | |
| La reflexión, la metaprogramación y los registros de frameworks entre archivos (`register_blueprint`, `include_router`, `urlpatterns`, `app.use(router)`) no dan aristas. | Declararlos en `dynamic_deps`. | REG-040 |
| Una URL armada en tiempo de ejecución, como `fetch(base + ruta)`, no se resuelve: solo las URLs literales. `graph.unify_external_nodes` es un respaldo parcial, por nombre de paquete. | | FEA002 |
| `"$var/ruta"` en PHP resuelve solo si `$var` se asignó con una función de `path_functions` en el mismo archivo. | Declararlo en `dynamic_deps`. | |
| Compass no lee `sys.path.insert`. Un import de Python que no resuelve desde la raíz se busca en una lista fija de carpetas: `src`, `lib`, `app`, `code`, `source` y `bin`. | Declararlo en `dynamic_deps`. | |
| Un `<a href>` no es una arista: tampoco la navegación interna ni las descargas. | | FILTER-037 |
| Las dependencias externas de PHP no se ven: no hay auto-promoción a externo, y las sentencias `use` no se analizan (ver [Externos](#externos)). | Declararlas en `external_services`. | FEA003 |
| Un `__init__.py` sin reexports queda suelto aunque se importen sus submódulos. | | INIT-054 |

### Lo que no se vio en un proyecto real

Está implementado, y nadie lo vio en el grafo de una corrida sobre un proyecto real.

| Qué | Ticket |
|---|---|
| El tier `wrapper` de los externos: se probó con datos de prueba. | TST006 |
| El HTML de las plantillas `.twig`, `.blade.php`, `.erb`, `.jsp` y `.ejs`; en `.php` sí está verificado. | MARKUP-062 |
| La cascada de `@import` entre hojas de CSS. | CSS-049 |

### El grafo y la clasificación

| Qué pasa | Qué hacer hoy | Ticket |
|---|---|---|
| `graph.html` no dibuja el grafo sin internet: la librería que lo dibuja, vis-network, se baja de un CDN en cada apertura, sin versión fija. | Leer el grafo en `connectivity.dot` o `atlas.json`. Apuntar `graph.vis_network_cdn_url` a una copia local debería andar, y está sin probar. | |
| Un archivo sin aristas de entrada que tiene aristas de salida queda `connected`, aunque nadie lo use: esconde huérfanos. | | TIER-062 |
| Los archivos que delatan el stack, como `next.config.js` o `tailwind.config.ts`, se dibujan como nodos sueltos, y el stack detectado puede no ser el del proyecto. | | FIX041 |
| Un comentario o un docstring que nombra un servidor, como `waitress.serve(`, marca el archivo como entry point. | | WEB-039 |
| gunicorn no se reconoce como servidor, así que el archivo que lo levanta no es entry point por eso. | Declararlo en `dynamic_deps` si queda suelto. | TST008 |
| Un servidor arrancado con un solo argumento, como `waitress.serve(app)` o `uvicorn.run(app)`, no marca su archivo como entry point. | Declararlo en `dynamic_deps` si queda suelto. | FIX054 |
| Una referencia a un archivo dentro de una carpeta ignorada dibuja un nodo que no existe en el mapa, como uno de `.next/`. | | GHOST-063 |
| Una ruta absoluta de Windows en un `require` de PHP puede dibujar una carpeta como nodo. | | FIX040 |
| `require_once __DIR__ . '/y.php'` no da arista con el lector regex en Python anterior a 3.13. | Leer PHP con tree-sitter. | FIX037 |
| `require_once dirname(__DIR__) . '/y.php'` no da arista con ningún lector. | Declararlo en `dynamic_deps`. | FIX038 |
| Un `import` de JavaScript o TypeScript escrito en varias líneas no da arista con el lector regex. | Leer con tree-sitter. | FIX039 |
| `.tsx` se lee con la grammar de TypeScript y no con la de `tsx`; si eso pierde aristas está sin medir. En `symbols.json` sí pierde símbolos sin avisar. | | FIX031, FIX033 |
| Las rutas `/static/` de Express no se traducen a disco, y si dos apps de Flask o FastAPI montan la misma URL, gana la última, aunque su carpeta no exista. | | WEB-039 |
| `::1` y las direcciones `127.x.x.x` distintas de `127.0.0.1` se dibujan como externos. | | FIX044 |
| `dead_exports` cuenta los entry points y los declarados en `dynamic_deps`, y baja el puntaje por el script principal que nadie importa. | | FIX050 |
| La salud estructural no mide si un archivo se usa (ver [El puntaje de salud](#el-puntaje-de-salud)). | Leer el Health Score y `ambiguous`. | TST007 |

### La configuración

| Qué pasa | Qué hacer hoy | Ticket |
|---|---|---|
| Los patrones `outbound` propios de `definitions` no corren con tree-sitter, y los lectores de Python, HTML y CSS no los usan nunca. | Apagar tree-sitter para ese lenguaje con `language_grammars`. | FIX049 |
| Un patrón `outbound` que no compila o que no tiene grupo de captura se descarta sin aviso. | Probar el patrón antes de sumarlo. | FIX042 |
| `"language_grammars": {"css": "regex"}` deja a CSS sin lector. | No apagar tree-sitter para CSS. | CSSFB-001 |

### La línea de comandos y las salidas

| Qué pasa | Qué hacer hoy | Ticket |
|---|---|---|
| `compass graph` redibuja `graph.html` desde `atlas.json`, que no guarda el tipo de cada arista: todas las flechas salen con la etiqueta `uses` y el mismo color gris. | Para el grafo completo, `compass scan`. | |
| `compass graph` tampoco dibuja los nodos `ambiguous`, y usa los valores por defecto del dibujo, no los de `graph.*` de la config. | Para el grafo completo, `compass scan`. | FIX047 |
| `-c` se acepta en `symbols`, `init` y `graph`, y no hace nada. | Para `symbols`, la config se lee de `.map/compass.local.json`. | FIX048 |
| `-q` no silencia el resumen de texto de `scan`. | | CLI-015b |
| Algunos avisos de error de la carga de la config y de los archivos de `.map/` salen por stdout. | Leerlos en la salida estándar. | CLI-015b |
| `compass symbols --stdout` mezcla el encabezado con el JSON, y la ayuda describe `-o` como carpeta cuando es el archivo. | `--stdout -q`. | FIX036 |
| `symbols.json` deja fuera, sin nombrarlos, los archivos que no definen símbolos. | Comparar `stats.files_scanned` con `stats.files_with_symbols`. | FEA004 |
| `symbols.json` no lista los ids, las clases ni los selectores de HTML y CSS. | | FEA001 |
| En `symbols.json`, las variables locales de las funciones aparecen como constantes, y en TypeScript los argumentos traen el tipo. | | FIX034, FIX035 |
| `symbols.json` escribe `generated_at` en UTC, y `atlas.json` en hora local sin zona. | | FIX051 |
| `feedback.log` crece sin tope: cada corrida suma una entrada y nada lo recorta. | Recortarlo a mano. | FIX052 |
| `atlas.json` puede mostrar marcas internas de Compass que empiezan con `@@LOADER@@`. | | SER-050 |
| `atlas.compact.json` deja pasar llamadas a la librería estándar escritas como `módulo:Nombre`, como `typing:Any`. | | FIX045 |
| Una ruta absoluta literal del código escaneado que no resuelve se copia tal cual a `atlas.json`, `atlas.compact.json`, `fingerprints.json` y `history/`. | Revisarlos antes de publicar `.map/`. | FIX043 |
| Una cadena de imports más profunda que el límite de recursión de Python corta la corrida con "Error en finalize()", y `.map/` queda con las salidas de la corrida anterior. | Confirmar la hora en `generated_at` de `atlas.json`; excluir con `ignore_folders` la carpeta del código generado. | |

### Del entorno

| Qué pasa | Qué hacer hoy | Ticket |
|---|---|---|
| Con el repo en el `PATH` de Linux, macOS o Git Bash, la carpeta `compass/` tapa al lanzador. | Llamar a `compass.py` con el intérprete. | PKG-053 |
| Con una `tree-sitter-language-pack` 2.x Compass no corre: sale con `3` y pide la versión dentro de los topes de `requirements.txt`. | Instalar la versión de los topes con `python -m pip install -r requirements.txt` (ver [Requisitos e instalación](#requisitos-e-instalación)). | TST004 |
| Con Python 3.14 el lector de Python puede fallar: usa `ast.Str`, que Python 3.14 quitó del módulo `ast`. No se probó. | Usar 3.11 o 3.13. | |

---

> **Dejá de adivinar qué archivos podés borrar. Dejá que la brújula te guíe.**

---

## Licencia

MIT. Ver [LICENSE](LICENSE).

*Mantenido por [Alberto Vildoza](https://github.com/betovildoza).*
