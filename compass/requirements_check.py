"""Verifica que el Python que corre Compass tenga sus dependencias, baja las grammars de tree-sitter que falten y prueba que carguen."""

from __future__ import annotations

import importlib.util
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable, List, Optional, Set

from compass.defaults import DEFAULT_LANGUAGE_GRAMMARS

_REQUIRED_MODULES = (
    ("rich", "rich"),
    ("tree_sitter", "tree-sitter"),
    ("tree_sitter_language_pack", "tree-sitter-language-pack"),
)

_PACK_OUT_OF_RANGE = "tree-sitter-language-pack dentro de los topes de requirements.txt"

DownloadHook = Callable[[List[str], Callable[[str], None]], None]


@dataclass
class Missing:
    packages: List[str] = field(default_factory=list)
    grammars_not_downloaded: List[str] = field(default_factory=list)
    grammars_broken: List[str] = field(default_factory=list)
    download_error: Optional[str] = None
    load_error: Optional[str] = None

    def __bool__(self) -> bool:
        return bool(self.packages or self.grammars_not_downloaded or self.grammars_broken)


def missing_requirements(on_download: Optional[DownloadHook] = None) -> Missing:
    missing = Missing(packages=_missing_packages())
    if missing.packages:
        return missing
    from compass.scanners import treesitter

    pack = treesitter._get_language_pack()
    if pack is None:
        missing.packages.append(_PACK_OUT_OF_RANGE)
        return missing
    cached = _cached(pack)
    pending = [name for name in _pack_names() if name not in cached]
    if pending:
        (on_download or _download_silently)(pending, _fetcher(pack, missing))
    _check_grammars(treesitter, pack, _cached(pack), missing)
    return missing


def _fetcher(pack, missing: Missing) -> Callable[[str], None]:
    def fetch(name: str) -> None:
        try:
            pack.download([name])
        except Exception as exc:
            if missing.download_error is None:
                missing.download_error = _exc_text(exc)
            raise

    return fetch


def _exc_text(exc: BaseException) -> str:
    return f"{type(exc).__name__}: {' '.join(str(exc).split())}"


def _missing_packages() -> List[str]:
    return [
        pip_name
        for module_name, pip_name in _REQUIRED_MODULES
        if importlib.util.find_spec(module_name) is None
    ]


def _pack_names() -> List[str]:
    from compass.scanners import treesitter

    names: List[str] = []
    for language in DEFAULT_LANGUAGE_GRAMMARS:
        _append_once(names, treesitter._PACK_LANG_ALIAS.get(language, language))
    return names


def _cached(pack) -> Set[str]:
    try:
        return set(pack.downloaded_languages())
    except Exception:
        return set()


def _download_silently(names: List[str], fetch: Callable[[str], None]) -> None:
    for name in names:
        try:
            fetch(name)
        except Exception:
            return


def _check_grammars(treesitter, pack, cached: Set[str], missing: Missing) -> None:
    for language, grammar in DEFAULT_LANGUAGE_GRAMMARS.items():
        name = treesitter._PACK_LANG_ALIAS.get(language, language)
        if name not in cached:
            _append_once(missing.grammars_not_downloaded, name)
            continue
        try:
            treesitter._load_parser(grammar, language)
        except ImportError as error:
            _append_once(missing.grammars_broken, name)
            if missing.load_error is None:
                missing.load_error = _load_cause(pack, name, error)


def _load_cause(pack, name: str, error: ImportError) -> str:
    try:
        pack.get_language(name)
    except Exception as exc:
        return _exc_text(exc)
    return _exc_text(error)


def _append_once(names: List[str], name: str) -> None:
    if name not in names:
        names.append(name)


def describe_missing(missing: Missing, compass_root: Path) -> List[str]:
    exe = sys.executable
    lines: List[str] = []
    if missing.packages:
        lines.append(
            f"faltan dependencias ({', '.join(missing.packages)}) en el Python que corre Compass. "
            f'Instalalas con: "{exe}" -m pip install -r "{compass_root / "requirements.txt"}"'
        )
    if missing.grammars_not_downloaded:
        cause = f" ({missing.download_error})" if missing.download_error else ""
        lines.append(
            f"faltan grammars de tree-sitter-language-pack ({', '.join(missing.grammars_not_downloaded)}): "
            f"se bajan de GitHub la primera vez que se usan, y no se pudieron bajar{cause}. "
            f'Cuando se puedan bajar, volvé a correr Compass o bajalas con: "{exe}" -c '
            f'"import tree_sitter_language_pack as p; p.download([{_quoted(missing.grammars_not_downloaded)}])"'
        )
    if missing.grammars_broken:
        load_cause = f" ({missing.load_error})" if missing.load_error else ""
        lines.append(
            f"las grammars de tree-sitter-language-pack ({', '.join(missing.grammars_broken)}) "
            f"están en la caché y no cargan{load_cause}. Borrá la caché y bajalas de nuevo, con red, con: "
            f'"{exe}" -c "import tree_sitter_language_pack as p; p.clean_cache(); '
            f'p.download([{_quoted(_pack_names())}])"'
        )
    return lines


def _quoted(names: List[str]) -> str:
    return ", ".join(f"'{name}'" for name in names)
