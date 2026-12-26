"""Crea en .map/ la config del proyecto, compass.local.json, si falta, y escribe su ayuda, compass.local.md, cuando falta o difiere."""

from __future__ import annotations

import json
from pathlib import Path

from compass.config_schema import FIELDS


LOCAL_CONFIG_NAME = "compass.local.json"
LEGACY_LOCAL_CONFIG_NAME = "mapper_config.json"
LOCAL_TEMPLATE_NAME = "compass.local.json"
LOCAL_HELP_NAME = "compass.local.md"
LOCAL_HELP_TEMPLATE = "compass.local.md.tpl"
HELP_FIELDS_MARKER = "{{CAMPOS}}"


_LOCAL_TEMPLATE = {
    "_ayuda": "Los campos, su sintaxis y ejemplos están en compass.local.md, al lado de este archivo.",
    "basal_rules": {
        "ignore_folders": [],
        "ignore_files": [],
        "ignore_patterns": []
    },
    "dynamic_deps": {},
    "definitions": [],
    "stack_markers": {},
    "external_services": {}
}


LEGACY_EXAMPLES = {
    "_example_basal_rules": {
        "ignore_folders": ["node_modules", "vendor", "dist", ".serena", "brandbook-legacy"],
        "ignore_files": [
            "scripts/Search-Replace-DB/index.php",
            "docs/third-party/legacy-admin.php",
            "assets/sede-fake.jpg"
        ],
        "ignore_patterns": ["*.min.js", "*.min.css", "*.bundle.js", "*.map", "*.backup.php"]
    },
    "_example_dynamic_deps": {
        "includes/autoload.php": "carga dinámicamente src/modules/*.php via spl_autoload_register",
        "src/hooks.php": [
            "src/handlers/save-post.php",
            "src/handlers/delete-post.php",
            "src/handlers/publish-post.php"
        ],
        "wp-content/themes/mytheme/functions.php": {
            "description": "enqueues vía wp_enqueue_script/style — el scanner WP no resuelve get_template_directory_uri() todavía (ver SEM-020)",
            "targets": [
                "wp-content/themes/mytheme/js/main.js",
                "wp-content/themes/mytheme/css/style.css",
                "wp-content/themes/mytheme/inc/custom-taxonomies.php"
            ]
        }
    },
    "_example_definitions": [
        {
            "name": "MyFramework-PHP-Endpoints",
            "stack": "MyFramework",
            "language": "php",
            "tier": "regex_fallback",
            "patterns": {
                "inbound": [
                    "@Route\\(",
                    "register_endpoint\\s*\\("
                ],
                "outbound": [
                    "call_service\\s*\\(\\s*['\"]([^'\"]+)['\"]",
                    "include_template\\s*\\(\\s*['\"]([^'\"]+)['\"]"
                ]
            }
        },
        {
            "name": "MyProject-JS-ApiWrapper",
            "stack": "MyProject",
            "language": "javascript",
            "tier": "regex_fallback",
            "patterns": {
                "inbound": [],
                "outbound": [
                    "apiReq\\s*\\(\\s*['\"][A-Z]+['\"]\\s*,\\s*['\"]([^'\"]+)['\"]"
                ]
            }
        }
    ],
    "_example_stack_markers": {
        "MiFramework-Custom": {
            "files": ["mi-framework.lock", "mfw.config.js"],
            "folders": ["mfw-core"],
            "extensions": [".mfw"]
        }
    },
    "_example_external_services": {
        "my_internal_api": {
            "label": "Mi-API-Interna",
            "match": ["my-internal-sdk", "@mycompany/api-client"]
        },
        "legacy_erp": {
            "label": "ERP-Legacy",
            "match": ["LegacyErp\\\\Client", "legacy_erp_connect"]
        },
        "mercadopago": {
            "label": "MercadoPago",
            "match": ["mercadopago", "@mercadopago/sdk-js", "MercadoPago\\\\SDK"]
        }
    }
}


_MERGE_BY_KIND = {
    "dict": "se combina clave por clave",
    "list": "se suma sin repetir",
    "flag": "el del proyecto pisa al de base",
    "definitions": "por `name`: el mismo `name` reemplaza la entrada entera, uno nuevo se agrega",
}


def ensure_local_template(map_dir: Path, script_dir: Path) -> None:
    _ensure_local_json(map_dir)
    _ensure_local_help_md(map_dir, script_dir)


def render_local_help(script_dir: Path) -> str | None:
    source = script_dir / "compass" / "templates" / LOCAL_HELP_TEMPLATE
    try:
        template = source.read_text(encoding="utf-8")
    except FileNotFoundError:
        print(
            f"⚠️ Template de ayuda no encontrado: {source} "
            "(se omite compass.local.md)"
        )
        return None
    except (OSError, UnicodeDecodeError) as e:
        print(
            f"⚠️ No se pudo leer la plantilla de la ayuda: {source}: {e} "
            "(se omite compass.local.md)"
        )
        return None
    if template.count(HELP_FIELDS_MARKER) != 1:
        print(
            f"⚠️ Template de ayuda sin el marcador {HELP_FIELDS_MARKER} una sola vez: {source} "
            "(se omite compass.local.md)"
        )
        return None
    return template.replace(HELP_FIELDS_MARKER, _fields_table())


def _fields_table() -> str:
    rows = [
        "| Campo | Qué es | Cómo se combina con la base |",
        "|---|---|---|",
    ]
    rows.extend(
        f"| `{field.name}` | {field.help} | {_MERGE_BY_KIND[field.kind]} |"
        for field in FIELDS
    )
    return "\n".join(rows)


def _ensure_local_json(map_dir: Path) -> None:
    template_path = map_dir / LOCAL_TEMPLATE_NAME
    if template_path.exists():
        return
    try:
        with open(template_path, "w", encoding="utf-8") as f:
            json.dump(_LOCAL_TEMPLATE, f, indent=2, ensure_ascii=False)
    except Exception as e:
        print(f"⚠️ No se pudo crear el template local: {e}")


def _ensure_local_help_md(map_dir: Path, script_dir: Path) -> None:
    expected = render_local_help(script_dir)
    if expected is None:
        return
    help_path = map_dir / LOCAL_HELP_NAME
    if help_path.exists() and _read_text_or_none(help_path) == expected:
        return
    try:
        help_path.write_text(expected, encoding="utf-8")
    except OSError as e:
        print(f"⚠️ No se pudo escribir compass.local.md: {e}")


def _read_text_or_none(path: Path) -> str | None:
    try:
        return path.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return None
