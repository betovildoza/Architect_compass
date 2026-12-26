# compass.local.json: la config de este proyecto

Esta ayuda la escribe Compass, y la vuelve a escribir cuando cambia la de su versión: lo que se le edite a mano se pierde en la corrida siguiente. Lo propio del proyecto va en `compass.local.json`, al lado, que Compass crea la primera vez y nunca pisa.

`compass.local.json` se crea con los campos más usados, vacíos: `basal_rules`, `dynamic_deps`, `definitions`, `stack_markers` y `external_services`. Los ejemplos de cada campo están en esta ayuda. Todos los campos son opcionales, y uno que falta o que queda vacío no saca nada de la base.

**Cuándo editarlo:**

- Cuando Compass deja suelto (`ambiguous`) un archivo que sí se carga, por un autoloader, un hook o una ruta armada en tiempo de ejecución.
- Cuando querés sacar ruido del análisis: carpetas generadas, bundles, minificados.
- Cuando el proyecto usa un framework propio, con sus propias formas de cargar archivos.
- Cuando querés ver como nodo un servicio externo que la base no conoce.

---

## Cómo se combina con la base

La config del proyecto se suma a la de base, `mapper_config.json` en la carpeta de Compass, y no la reemplaza: declarar algo propio no hace perder lo que trae la base.

- En `definitions`, una entrada con el mismo `name` que una de base la reemplaza entera, y una con `name` nuevo se agrega al final.
- En los demás campos, una lista se suma a la de base sin repetir, un diccionario se combina clave por clave y un valor suelto pisa al de base.
- Dentro de un campo pasa lo mismo, en un nivel: una lista se suma sin repetir, un diccionario se combina (sus claves del proyecto pisan las mismas de la base) y un valor suelto se pisa.
- Un valor con otro tipo que el que corresponde se ignora, queda el de base, y Compass lo avisa al final de la corrida. En el primer nivel, el tipo es el del campo; dentro de un campo, el de la misma clave en la base. Una clave que la base no tiene entra como viene.
- En `basal_rules`, las claves que terminan en `_remove` restan de la lista de base (ver `basal_rules`, abajo). Un `_remove` que no es una lista se ignora y Compass lo avisa.
- Una clave que empieza con `_` se ignora, en el primer nivel y dentro de un campo.

---

## Los campos

| Campo | Qué es | Cómo se combina con la base |
|---|---|---|
| `basal_rules` | Qué se lee y qué se ignora: `ignore_folders`, `ignore_files`, `ignore_patterns`, `text_extensions` y `asset_extensions`, y los `_remove` que restan de la base. | se combina clave por clave |
| `dynamic_deps` | Archivos que cargan otros de una forma que el análisis estático no ve; el que carga y los que carga pasan al tier `dynamic`. | se combina clave por clave |
| `definitions` | Patrones propios: `inbound` para reconocer un archivo, `outbound` para sacar aristas. | por `name`: el mismo `name` reemplaza la entrada entera, uno nuevo se agrega |
| `external_services` | Servicios externos propios: el nombre del nodo y lo que lo delata en un import o en una URL. | se combina clave por clave |
| `stack_markers` | Lo que delata un stack: lock files, archivos del framework, contenido y extensiones. | se combina clave por clave |
| `language_grammars` | El lector de tree-sitter de cada lenguaje; `"regex"` o `null` lo apagan. | se combina clave por clave |
| `graph` | El dibujo del grafo: colores, formas, dirección, el estilo de los entry points, el tipo de arista por defecto, externos unificados, wrappers, aristas que no se dibujan y la URL de la librería de `graph.html`. | se combina clave por clave |
| `scoring_weights` | Los pesos del Health Score, en `health_weights`. Los que el proyecto no nombra salen de la base; si después de combinarlos falta una dimensión o no suman 1, se usan los pesos por defecto y se avisa. | se combina clave por clave |
| `http_loaders` | Por lenguaje, las funciones que piden una URL, como `fetch` o `requests.get`. | se combina clave por clave |
| `loader_calls` | Funciones que cargan un archivo por ruta, como `wp_enqueue_script`: qué argumento lleva la ruta y cómo se resuelve. | se combina clave por clave |
| `path_functions` | Funciones que devuelven una carpeta conocida, como `get_template_directory_uri`, para resolver las rutas que las usan. | se combina clave por clave |
| `orphan_patterns` | Extensiones, sufijos de nombre y carpetas que marcan un archivo como descartado, sumados a los de Compass. | se combina clave por clave |
| `html_bearing_extensions` | Extensiones de plantilla que además se leen como HTML, sumadas a las de Compass. | se suma sin repetir |
| `external_include_stdlib` | `true` para dibujar la librería estándar de Python como externos `stdlib`. | el del proyecto pisa al de base |

Una clave de primer nivel que no está en la tabla no la lee Compass, y recibe el aviso `campo desconocido`.

### `basal_rules`

Qué archivos se leen y cuáles se ignoran.

```json
"basal_rules": {
  "ignore_folders": ["dist", "brandbook-legacy"],
  "ignore_files": ["scripts/Search-Replace-DB/index.php"],
  "ignore_patterns": ["*.min.js", "*.bundle.js", "*.backup.php"],
  "ignore_folders_remove": ["tests"]
}
```

- `ignore_folders`: nombres exactos de carpeta, a cualquier profundidad. No es una ruta: `vendor`, no `src/vendor`.
- `ignore_files`: rutas relativas exactas desde la raíz del proyecto, con `/`.
- `ignore_patterns`: patrones con comodines (`*.min.js`), que se prueban contra el nombre del archivo y contra su ruta relativa.
- `text_extensions`: las extensiones que se leen.
- `asset_extensions`: las extensiones de binarios, como imágenes y fuentes. No dan aristas: quedan en `metadata.assets` del archivo que las nombra.
- `asset_extensions_remove`, `ignore_folders_remove`, `ignore_patterns_remove` e `ignore_files_remove` restan de la lista combinada. En el ejemplo, `ignore_folders_remove` hace que se lean las carpetas `tests`, que la base ignora.

### `dynamic_deps`

Archivos que cargan otros de una forma que el análisis estático no ve: un autoloader, un hook, un `require` con una variable. La clave es el archivo que carga, con su ruta relativa desde la raíz, y el valor tiene una de tres formas:

```json
"dynamic_deps": {
  "includes/autoload.php": "carga src/modules/*.php con spl_autoload_register",
  "src/hooks.php": [
    "src/handlers/save-post.php",
    "src/handlers/delete-post.php"
  ],
  "src/plugin-loader.php": {
    "description": "hace require de cada archivo de plugins/ por su nombre",
    "targets": ["plugins/export.php", "plugins/import.php"]
  }
}
```

- **Un texto:** una nota; declara el archivo que carga, sin decir qué carga.
- **Una lista:** los archivos que carga.
- **Un diccionario:** la nota en `description` y los archivos en `targets`.

El archivo que carga y los que carga pasan al tier `dynamic`, con `reason: "declared_in_dynamic_deps"` en `atlas.json` § `files`, y el que carga lleva además `dynamic_targets`, con sus archivos. Compass avisa si un archivo de la lista no existe, y también el que carga, si su clave tiene forma de ruta.

### `definitions`

Patrones propios, con expresiones regulares, por lenguaje.

```json
"definitions": [
  {
    "name": "MiFramework-PHP",
    "language": "php",
    "stack": "MiFramework",
    "patterns": {
      "inbound": ["register_endpoint\\s*\\("],
      "outbound": [
        "include_template\\s*\\(\\s*['\"]([^'\"]+)['\"]",
        { "regex": "call_service\\s*\\(\\s*['\"]([^'\"]+)['\"]", "edge_type": "include" }
      ]
    }
  }
]
```

- `name`: único. Si coincide con uno de base, lo reemplaza entero; para sumar patrones a un lenguaje, usá un `name` nuevo.
- `language` (o `languages`, una lista): los patrones corren solo sobre archivos de ese lenguaje. Sin ninguno de los dos, corren sobre todos.
- `stack` (o `stacks`, una lista), opcional: limita los patrones `inbound` a los archivos de ese stack. Tiene que existir en `stack_markers`, de base o del proyecto: si no, Compass lo avisa.
- `tier`, opcional: si está, tiene que ser `regex_fallback`; con otro valor, sus patrones `outbound` no se usan.
- `patterns.inbound`: una coincidencia va a `connectivity.inbound`, cuenta para `identities` y marca el archivo como relevante. No distingue mayúsculas.
- `patterns.outbound`: de cada coincidencia sale la ruta del destino, del primer grupo que captura algo; tiene que tener al menos un grupo de captura. Se escribe como texto o como `{"regex": ..., "edge_type": ...}`; sin `edge_type`, la arista es `use`.

### `stack_markers`

Lo que delata un stack propio. La base ya trae los suyos, y los del proyecto se prueban después de ellos.

```json
"stack_markers": {
  "MiFramework": {
    "lock_files": ["mi-framework.lock"],
    "framework_markers": ["mfw.config.js"],
    "content_markers": ["mfw.boot("],
    "extensions": [".mfw"]
  }
}
```

Cada carpeta se prueba en este orden, y gana el primero que coincide:

1. `lock_files`: un archivo de la carpeta, por nombre, por ruta relativa a ella o con comodines.
2. `framework_markers`: igual que `lock_files`.
3. `content_markers`: un texto que aparece al principio de un archivo de la carpeta. Solo en la raíz del proyecto, y sin mirar los archivos de config ni de documentación.
4. `extensions`: la extensión más común del proyecto, para desempatar. Solo en la raíz.

El stack de cada carpeta queda en `atlas.json` § `stack_map`.

### `external_services`

Servicios externos propios. Lo que coincide se dibuja como un nodo `[EXTERNAL:<label>]`, de tier `service`, en vez de buscar un archivo del proyecto.

```json
"external_services": {
  "mi_api": {
    "label": "Mi-API-Interna",
    "match": ["my-internal-sdk", "@mycompany/api-client"],
    "match_urls": ["api\\.mycompany\\.com"]
  },
  "mercadopago": {
    "label": "MercadoPago",
    "match": ["mercadopago", "@mercadopago/sdk-js"],
    "match_urls": ["api\\.mercadopago\\.com"]
  }
}
```

- La clave es un identificador propio: no se muestra.
- `label`: el nombre del nodo.
- `match`: nombres de import que lo delatan, sin distinguir mayúsculas. Coincide el import igual al nombre, el que empieza con `<nombre>/` y el que tiene el nombre como primer segmento.
- `match_urls`: expresiones regulares contra el host de una URL literal del código. Tienen que coincidir con el host entero.

El color del nodo sale de su tier, en `graph.external_tier_colors`.

### `loader_calls` y `path_functions`

Funciones que cargan un archivo por su ruta, como `wp_enqueue_script` de WordPress, que la base ya trae. Las del proyecto se suman a las de base.

```json
"loader_calls": {
  "mi_cargar_script": { "arg": 2, "ext_default": ".js", "language": "php", "edge_type": "enqueue" },
  "mi_parcial": { "arg": 1, "ext_default": ".php", "language": "php", "edge_type": "include", "base": "{theme_root}" },
  "mi_cabecera": {
    "arg": 0, "language": "php", "edge_type": "include",
    "path_template": "{theme_root}/cabecera.php",
    "path_template_with_arg": "{theme_root}/cabecera-{arg}.php"
  }
},
"path_functions": {
  "mi_carpeta_de_tema": "{theme_root}"
}
```

En `loader_calls`, la clave es el nombre de la función, y su valor:

- `language`: el lenguaje del archivo donde está la llamada (`php`, `javascript`, `python`). Sin `language`, Compass no busca la llamada.
- `arg`: qué argumento lleva la ruta, contando desde 1. Con `0`, la función no recibe la ruta: la da `path_template`, y si se la llama con un texto, `path_template_with_arg`, con el texto en `{arg}`.
- `ext_default`: la extensión que se suma si la ruta no termina en una conocida.
- `base`: la carpeta desde la que se resuelve una ruta escrita sola, como `{theme_root}`.
- `edge_type`: el tipo de la arista; sin él, `use`.
- `accepts_array`: `true` si el argumento puede ser un array de PHP con varias rutas; da una arista por cada una.

En `path_functions`, la clave es una función que devuelve una carpeta conocida, y el valor, esa carpeta: `{theme_root}` (la carpeta del tema de WordPress, o la raíz del proyecto si no hay tema), `{plugins_root}` (`wp-content/plugins`, o la raíz) o `{source_dir}` (la carpeta del archivo que hace la llamada). Compass la evalúa cuando aparece en la ruta de una carga, como en `mi_cargar_script('main', mi_carpeta_de_tema() . '/js/main.js')`. En PHP, también dentro de una ruta entre comillas dobles, como `require "$dir/partes/aviso.php";` o `"{$dir}/partes/aviso.php"`, si `$dir` se asignó con esa función en el mismo archivo (`$dir = mi_carpeta_de_tema();`).

### `orphan_patterns` y `html_bearing_extensions`

```json
"orphan_patterns": { "extensions": [".viejo"], "name_suffixes": ["_copia"], "folder_segments": ["papelera"] },
"html_bearing_extensions": [".mustache"]
```

- `orphan_patterns`: extensiones, finales del nombre (sin la extensión) y nombres de carpeta que marcan un archivo como descartado. Un archivo sin aristas que no es entry point y coincide pasa de `ambiguous` a `orphan`. Se suman a los de Compass, en `compass/defaults.py`.
- `html_bearing_extensions`: extensiones de plantilla cuyos archivos, además de su propio lector, pasan por el de HTML, que saca sus `<link>`, `<script>` e `<img>`. Se suman a las de Compass, en `compass/defaults.py`. La extensión tiene que estar también en `basal_rules.text_extensions`, para que el archivo se lea.

### `graph`

El dibujo del grafo. Los colores y el estilo de abajo los usa el `graph.html` que escribe `compass scan`.

```json
"graph": {
  "external_wrappers": { "javascript": ["apiReq"], "any": [] },
  "external_tier_colors": { "wrapper": "#f59e0b" },
  "entry_point_border_color": "#fbbf24",
  "entry_point_border_width": 4,
  "entry_point_label_prefix": ""
}
```

- `external_wrappers`: nombres de funciones o paquetes propios que envuelven llamadas HTTP, por lenguaje (`python`, `javascript`, `typescript`, `php`) o en `any`, para todos. Un externo que se dibuja por su nombre de paquete y coincide con uno de la lista, sin distinguir mayúsculas, queda con tier `wrapper` en vez de `package`.
- `external_tier_colors`: el color de cada tier de externo: `stdlib` (la librería estándar de Python, con `external_include_stdlib`), `package` (un paquete), `service` (un servicio de `external_services` o el host de una URL) y `wrapper`.
- `entry_point_border_color` y `entry_point_border_width`: el color y el ancho del borde de un entry point.
- `entry_point_label_prefix`: un texto que se pone delante del nombre de un entry point; vacío, no pone nada.

---

## Bloques `_example_*`

Un `compass.local.json` creado por una versión anterior de Compass trae bloques `_example_*`, como `_example_basal_rules`, con ejemplos. Compass no los lee, como a toda clave que empieza con `_`, y se pueden borrar sin cambiar nada: los ejemplos vigentes están en esta ayuda.

Si alguien editó uno de esos bloques creyendo que era el campo activo, y el campo activo quedó vacío, Compass lo avisa al final de la corrida con `'_example_<campo>' editado`. Lo que se quería configurar va en el campo sin el prefijo `_example_`.

---

## Cómo se trabaja

1. **La primera corrida, sin tocar nada.** Mirá los archivos sueltos (`ambiguous`), el ruido y los stacks detectados.

   ```bash
   compass scan
   ```

2. **Si hay archivos sueltos que sí se cargan**, declaralos en `dynamic_deps`.
3. **Si hay ruido**, como minificados, bundles o carpetas generadas, sumalo a `basal_rules`.
4. **Si el proyecto tiene un framework propio**, sumá sus funciones de carga a `loader_calls`, o sus patrones a `definitions`, con un `name` que no sea de la base.
5. **Corré de nuevo y compará.** Al final de la corrida sale la diferencia con la anterior, y `.map/history/` guarda las últimas corridas (el tope es `compass/metrics.py::HISTORY_MAX_ENTRIES`).

Al final de cada corrida, `CONFIG WARNINGS` lista lo que Compass encontró mal en `compass.local.json`: rutas de `dynamic_deps` que no existen, un `stack` de `definitions` que no está en `stack_markers`, campos desconocidos, valores con otro tipo que el que corresponde, archivos del formato viejo en `.map/` y bloques `_example_*` editados.
