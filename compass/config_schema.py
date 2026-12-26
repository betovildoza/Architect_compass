"""El registro de los campos de primer nivel que Compass lee de su config, con su tipo y su línea de ayuda.

También tiene `REMOVAL_KEYS`, las claves de `basal_rules` que admiten un `_remove`,
y `json_kind`, que dice qué tipo de JSON tiene un valor.
"""

from __future__ import annotations

from typing import NamedTuple


class Field(NamedTuple):
    name: str
    kind: str
    help: str


FIELDS: tuple[Field, ...] = (
    Field(
        "basal_rules", "dict",
        "Qué se lee y qué se ignora: `ignore_folders`, `ignore_files`, `ignore_patterns`, "
        "`text_extensions` y `asset_extensions`, y los `_remove` que restan de la base.",
    ),
    Field(
        "dynamic_deps", "dict",
        "Archivos que cargan otros de una forma que el análisis estático no ve; "
        "el que carga y los que carga pasan al tier `dynamic`.",
    ),
    Field(
        "definitions", "definitions",
        "Patrones propios: `inbound` para reconocer un archivo, `outbound` para sacar aristas.",
    ),
    Field(
        "external_services", "dict",
        "Servicios externos propios: el nombre del nodo y lo que lo delata en un import o en una URL.",
    ),
    Field(
        "stack_markers", "dict",
        "Lo que delata un stack: lock files, archivos del framework, contenido y extensiones.",
    ),
    Field(
        "language_grammars", "dict",
        'El lector de tree-sitter de cada lenguaje; `"regex"` o `null` lo apagan.',
    ),
    Field(
        "graph", "dict",
        "El dibujo del grafo: colores, formas, dirección, el estilo de los entry points, "
        "el tipo de arista por defecto, externos unificados, wrappers, aristas que no se "
        "dibujan y la URL de la librería de `graph.html`.",
    ),
    Field(
        "scoring_weights", "dict",
        "Los pesos del Health Score, en `health_weights`. Los que el proyecto no nombra "
        "salen de la base; si después de combinarlos falta una dimensión o no suman 1, "
        "se usan los pesos por defecto y se avisa.",
    ),
    Field(
        "http_loaders", "dict",
        "Por lenguaje, las funciones que piden una URL, como `fetch` o `requests.get`.",
    ),
    Field(
        "loader_calls", "dict",
        "Funciones que cargan un archivo por ruta, como `wp_enqueue_script`: "
        "qué argumento lleva la ruta y cómo se resuelve.",
    ),
    Field(
        "path_functions", "dict",
        "Funciones que devuelven una carpeta conocida, como `get_template_directory_uri`, "
        "para resolver las rutas que las usan.",
    ),
    Field(
        "orphan_patterns", "dict",
        "Extensiones, sufijos de nombre y carpetas que marcan un archivo como descartado, "
        "sumados a los de Compass.",
    ),
    Field(
        "html_bearing_extensions", "list",
        "Extensiones de plantilla que además se leen como HTML, sumadas a las de Compass.",
    ),
    Field(
        "external_include_stdlib", "flag",
        "`true` para dibujar la librería estándar de Python como externos `stdlib`.",
    ),
)

REMOVAL_KEYS: tuple[str, ...] = (
    "asset_extensions",
    "ignore_folders",
    "ignore_patterns",
    "ignore_files",
)

JSON_KIND_OF_FIELD_KIND: dict[str, str] = {
    "dict": "dict",
    "list": "list",
    "definitions": "list",
    "flag": "bool",
}

_BY_NAME: dict[str, Field] = {field.name: field for field in FIELDS}


def field_names() -> tuple[str, ...]:
    return tuple(field.name for field in FIELDS)


def kind_of(name: str) -> str | None:
    field = _BY_NAME.get(name)
    return field.kind if field else None


def json_kind(value: object) -> str:
    if isinstance(value, bool):
        return "bool"
    if isinstance(value, (int, float)):
        return "number"
    if isinstance(value, str):
        return "str"
    if isinstance(value, list):
        return "list"
    if isinstance(value, dict):
        return "dict"
    if value is None:
        return "null"
    raise TypeError(f"{type(value).__name__} no es un valor de JSON")


def matches_kind(kind: str, value: object) -> bool:
    return json_kind(value) == JSON_KIND_OF_FIELD_KIND[kind]
