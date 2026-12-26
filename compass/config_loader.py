"""Carga la config de base y la del proyecto escaneado, las combina y calcula su huella para la caché."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

from compass.config_schema import FIELDS, REMOVAL_KEYS, json_kind, kind_of, matches_kind
from compass.template_io import (
    LEGACY_LOCAL_CONFIG_NAME,
    LOCAL_CONFIG_NAME,
)


_EMPTY_BY_KIND = {
    "dict": dict,
    "list": list,
    "definitions": list,
}


def _fill_missing_fields(config: dict) -> dict:
    for field in FIELDS:
        empty = _EMPTY_BY_KIND.get(field.kind)
        if empty is not None and field.name not in config:
            config[field.name] = empty()
    return config


def _combine(base_value: Any, value: Any) -> Any:
    if isinstance(value, list) and isinstance(base_value, list):
        return base_value + [v for v in value if v not in base_value]
    if isinstance(value, dict) and isinstance(base_value, dict):
        merged = dict(base_value)
        merged.update(value)
        return merged
    return value


class ConfigLoaderMixin:
    global_config_path: Path
    local_config_path: Path
    legacy_local_config_path: Path
    config: dict

    _REMOVAL_KEYS = REMOVAL_KEYS

    def load_config_hierarchy(self) -> dict:
        config = self._load_global_config()
        local_config, local_path_used = self._load_local_config()
        self._raw_local_config = local_config or {}
        self._raw_local_config_path = local_path_used
        if local_config and local_path_used is not None:
            self._merge_local_into(config, local_config)
            self._apply_removal_directives(config, local_config)
            print(f"✅ Config local cargada: {local_path_used.name}")
        return config

    @classmethod
    def _apply_removal_directives(cls, config: dict, local_config: dict) -> None:
        local_basal = (local_config or {}).get("basal_rules") or {}
        if not isinstance(local_basal, dict):
            return
        merged_basal = config.setdefault("basal_rules", {})
        for base_key in cls._REMOVAL_KEYS:
            remove_key = f"{base_key}_remove"
            removals = local_basal.get(remove_key)
            if not isinstance(removals, list) or not removals:
                continue
            current = merged_basal.get(base_key) or []
            if not isinstance(current, list):
                continue
            removal_set = {str(r) for r in removals if r}
            merged_basal[base_key] = [x for x in current if x not in removal_set]

    def _load_global_config(self) -> dict:
        if not self.global_config_path.exists():
            return _fill_missing_fields({})
        try:
            with open(self.global_config_path, "r", encoding="utf-8") as f:
                loaded = json.load(f)
            return _fill_missing_fields(loaded)
        except Exception as e:
            print(f"⚠️ Error crítico cargando config global: {e}")
            return _fill_missing_fields({})

    def _load_local_config(self) -> tuple[dict | None, Path | None]:
        path = self._resolve_local_config_path()
        if not path:
            return None, None
        try:
            with open(path, "r", encoding="utf-8") as f:
                return json.load(f), path
        except Exception as e:
            print(f"⚠️ Error leyendo {path.name}: {e}")
            return None, None

    def _resolve_local_config_path(self) -> Path | None:
        if self.local_config_path.exists():
            return self.local_config_path
        if self.legacy_local_config_path.exists():
            print(
                f"⚠️ `{LEGACY_LOCAL_CONFIG_NAME}` en `.map/` es legacy; "
                f"renombralo a `{LOCAL_CONFIG_NAME}`."
            )
            return self.legacy_local_config_path
        return None

    def _merge_local_into(self, config: dict, local_config: dict) -> None:
        for section, value in local_config.items():
            if section.startswith("_"):
                continue
            kind = kind_of(section)
            if kind is not None and not matches_kind(kind, value):
                continue
            if kind == "definitions":
                self._merge_definitions(config, value)
            elif isinstance(value, dict):
                self._merge_section_dict(config, section, value)
            else:
                config[section] = _combine(config.get(section), value)

    @staticmethod
    def _merge_definitions(config: dict, local_defs: list) -> None:
        existing = config.setdefault("definitions", [])
        index = {d.get("name"): i for i, d in enumerate(existing) if "name" in d}
        for local_def in local_defs:
            name = local_def.get("name")
            if name and name in index:
                existing[index[name]] = local_def
            else:
                existing.append(local_def)

    @staticmethod
    def _merge_section_dict(config: dict, section: str, local_section: dict) -> None:
        base_section = config.setdefault(section, {})
        if not isinstance(base_section, dict):
            config[section] = local_section
            return
        for key, val in local_section.items():
            if key.startswith("_") or key.endswith("_remove"):
                continue
            base_val = base_section.get(key)
            if key in base_section and json_kind(val) != json_kind(base_val):
                continue
            base_section[key] = _combine(base_val, val)

    def _config_fingerprint(self) -> str | None:
        try:
            blob = json.dumps(self.config, sort_keys=True, ensure_ascii=False)
        except (TypeError, ValueError):
            return None
        return hashlib.sha256(blob.encode("utf-8")).hexdigest()
