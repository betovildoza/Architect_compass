"""Valida el compass.local.json del proyecto: rutas de dynamic_deps, stacks de definitions, campos desconocidos y de otro tipo, archivos del formato viejo en .map/ y bloques _example_* editados."""

from __future__ import annotations

import json
from pathlib import Path

from compass.config_schema import (
    FIELDS,
    JSON_KIND_OF_FIELD_KIND,
    REMOVAL_KEYS,
    field_names,
    json_kind,
)
from compass.template_io import LEGACY_EXAMPLES


_IGNORED_PREFIXES = ("_",)

_JSON_KIND_WORDS = {
    "dict": "un diccionario",
    "list": "una lista",
    "str": "un texto",
    "number": "un número",
    "bool": "true o false",
    "null": "null",
}


# -----------------------------------------------------------------------------
# Utilidades
# -----------------------------------------------------------------------------

def _canonical(data: object) -> str | None:
    try:
        return json.dumps(data, sort_keys=True, ensure_ascii=False)
    except (TypeError, ValueError):
        return None


def _levenshtein_suggest(word: str, candidates: tuple[str, ...], max_distance: int = 3) -> str | None:
    best = None
    best_dist = max_distance + 1
    for cand in candidates:
        dist = _levenshtein(word, cand)
        if dist < best_dist:
            best_dist = dist
            best = cand
    return best if best_dist <= max_distance else None


def _levenshtein(a: str, b: str) -> int:
    if a == b:
        return 0
    if not a:
        return len(b)
    if not b:
        return len(a)
    prev = list(range(len(b) + 1))
    for i, ca in enumerate(a, 1):
        curr = [i]
        for j, cb in enumerate(b, 1):
            cost = 0 if ca == cb else 1
            curr.append(min(
                curr[-1] + 1,
                prev[j] + 1,
                prev[j - 1] + cost,
            ))
        prev = curr
    return prev[-1]


def _file_exists(project_root: Path, rel_posix: str) -> bool:
    try:
        p = project_root / rel_posix
        return p.exists()
    except (OSError, ValueError):
        return False


# -----------------------------------------------------------------------------
# Los chequeos
# -----------------------------------------------------------------------------

_OWNER_FILE_SUFFIXES = (".php", ".py", ".js", ".ts", ".html", ".htm", ".css")


def _dynamic_targets(value: object) -> list[str]:
    raw = value
    if isinstance(value, dict):
        raw = value.get("targets") or []
    if not isinstance(raw, list):
        return []
    return [str(t).replace("\\", "/").strip() for t in raw if t]


def _owner_path(owner: object) -> str | None:
    if not isinstance(owner, str) or owner.startswith("_"):
        return None
    return owner.replace("\\", "/").strip() or None


def _owner_is_missing_file(owner_posix: str, project_root: Path) -> bool:
    looks_like_file = "/" in owner_posix or owner_posix.endswith(_OWNER_FILE_SUFFIXES)
    return looks_like_file and not _file_exists(project_root, owner_posix)


def _check_dynamic_deps(local_config: dict, project_root: Path) -> list[str]:
    warnings = []
    dyn = (local_config or {}).get("dynamic_deps") or {}
    if not isinstance(dyn, dict):
        return warnings

    for owner, value in dyn.items():
        owner_posix = _owner_path(owner)
        if owner_posix is None:
            continue
        if _owner_is_missing_file(owner_posix, project_root):
            warnings.append(
                f"dynamic_deps: owner '{owner_posix}' no existe en el proyecto"
            )
        for t in _dynamic_targets(value):
            if t and not _file_exists(project_root, t):
                warnings.append(
                    f"dynamic_deps: target '{t}' no existe en el proyecto"
                )
    return warnings


def _check_definitions_stacks(local_config: dict, merged_config: dict) -> list[str]:
    warnings = []
    defs = (local_config or {}).get("definitions") or []
    if not isinstance(defs, list):
        return warnings
    known_stacks = set((merged_config or {}).get("stack_markers", {}).keys())
    for d in defs:
        if not isinstance(d, dict):
            continue
        declared = d.get("stack")
        declared_list = d.get("stacks") or []
        names = []
        if declared:
            names.append(str(declared))
        if isinstance(declared_list, list):
            names.extend(str(x) for x in declared_list)
        for name in names:
            if name and name not in known_stacks:
                def_name = d.get("name", "<anónima>")
                warnings.append(
                    f"definitions['{def_name}']: stack '{name}' sin definición en stack_markers"
                )
    return warnings


def _check_unknown_top_level(local_config: dict) -> list[str]:
    warnings = []
    if not isinstance(local_config, dict):
        return warnings
    known = field_names()
    for key in local_config.keys():
        if not isinstance(key, str):
            continue
        if key.startswith(_IGNORED_PREFIXES):
            continue
        if key in known:
            continue
        suggestion = _levenshtein_suggest(key, known)
        if suggestion:
            warnings.append(
                f"campo desconocido '{key}': ¿quisiste decir '{suggestion}'?"
            )
        else:
            warnings.append(f"campo desconocido '{key}'")
    return warnings


def _type_warning(name: str, expected_kind: str, value: object) -> str:
    return (
        f"campo '{name}': se esperaba {_JSON_KIND_WORDS[expected_kind]} "
        f"y vino {_JSON_KIND_WORDS[json_kind(value)]}; se usa el de la base"
    )


def _section_type_warnings(name: str, local_section: dict, merged_section: object) -> list[str]:
    if not isinstance(merged_section, dict):
        return []
    warnings = []
    for key, local_value in local_section.items():
        if key.startswith(_IGNORED_PREFIXES) or key.endswith("_remove") or key not in merged_section:
            continue
        merged_kind = json_kind(merged_section[key])
        if json_kind(local_value) != merged_kind:
            warnings.append(_type_warning(f"{name}.{key}", merged_kind, local_value))
    return warnings


def _check_field_types(local_config: dict, merged_config: dict) -> list[str]:
    warnings = []
    if not isinstance(local_config, dict):
        return warnings
    merged = merged_config or {}
    for field in FIELDS:
        if field.name not in local_config:
            continue
        value = local_config[field.name]
        expected = JSON_KIND_OF_FIELD_KIND[field.kind]
        if json_kind(value) != expected:
            warnings.append(_type_warning(field.name, expected, value))
        elif field.kind == "dict":
            warnings.extend(_section_type_warnings(field.name, value, merged.get(field.name)))
    return warnings


def _removal_type_warnings(local_config: dict) -> list[str]:
    basal = (local_config or {}).get("basal_rules")
    if not isinstance(basal, dict):
        return []
    warnings = []
    for key in REMOVAL_KEYS:
        name = f"{key}_remove"
        if name in basal and not isinstance(basal[name], list):
            warnings.append(_type_warning(f"basal_rules.{name}", "list", basal[name]))
    return warnings


def _check_legacy_artifacts(map_dir: Path | None) -> list[str]:
    warnings = []
    if not map_dir or not map_dir.exists():
        return warnings
    for entry in sorted(map_dir.iterdir()):
        if not entry.is_file():
            continue
        name = entry.name
        if name.startswith("mapper_config") and name.endswith(".json"):
            warnings.append(
                f"legacy: '.map/{name}' es del formato v1: "
                f"borrar o reemplazar por compass.local.json"
            )
            continue
        if name == "compass.local.template.json":
            warnings.append(
                f"legacy: '.map/{name}' es de un formato anterior: "
                f"borrar o reemplazar por compass.local.json"
            )
    return warnings


def _strip_warning_markers(data: object) -> object:
    if isinstance(data, dict):
        return {
            k: _strip_warning_markers(v)
            for k, v in data.items()
            if k != "_WARNING"
        }
    if isinstance(data, list):
        out = []
        for item in data:
            stripped = _strip_warning_markers(item)
            if isinstance(stripped, dict) and not stripped:
                continue
            out.append(stripped)
        return out
    return data


def _check_example_drift(local_config: dict, default_template: dict) -> list[str]:
    warnings = []
    if not isinstance(local_config, dict) or not isinstance(default_template, dict):
        return warnings

    for key, legacy_example in LEGACY_EXAMPLES.items():
        if key not in local_config:
            continue
        local_example = _strip_warning_markers(local_config[key])
        if _canonical(local_example) == _canonical(legacy_example):
            continue
        active_field = key[len("_example_"):]
        active_value = local_config.get(active_field)
        default_active = default_template.get(active_field)
        if _canonical(active_value) != _canonical(default_active):
            continue
        warnings.append(
            f"'{key}' editado: Compass no lee los bloques _example_*. "
            f"Si querías configurar '{active_field}', pasalo a ese campo "
            f"(ver compass.local.md, sección 'Bloques _example_*')."
        )
    return warnings


# -----------------------------------------------------------------------------
# Punto de entrada
# -----------------------------------------------------------------------------

def validate_local_config(
    *,
    local_config: dict | None,
    merged_config: dict,
    project_root: Path,
    map_dir: Path | None,
    default_template: dict,
) -> list[str]:
    warnings = []
    lc = local_config or {}

    warnings.extend(_check_dynamic_deps(lc, project_root))
    warnings.extend(_check_definitions_stacks(lc, merged_config))
    warnings.extend(_check_unknown_top_level(lc))
    warnings.extend(_check_field_types(lc, merged_config))
    warnings.extend(_removal_type_warnings(lc))
    warnings.extend(_check_legacy_artifacts(map_dir))
    warnings.extend(_check_example_drift(lc, default_template))

    return warnings
