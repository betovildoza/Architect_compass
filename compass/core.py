"""La fachada ArchitectCompass: hereda los mixins del pipeline y arma en su __init__ el estado que comparten."""

from datetime import datetime
from pathlib import Path

from compass.config_loader import ConfigLoaderMixin
from compass.entry_points import EntryPointsMixin
from compass.finalize import (
    FINGERPRINTS_NAME,
    FINGERPRINTS_VERSION,
    FinalizeMixin,
)
from compass.outbound_resolver import OutboundResolverMixin
from compass.path_resolver import PathResolver
from compass.pipeline import AnalyzePipelineMixin
from compass.scan_worker import ScanWorkerMixin
from compass.scanners.base import resolve_default_edge_type
from compass.stack_detector import StackDetector
from compass.template_io import (
    LEGACY_LOCAL_CONFIG_NAME,
    LOCAL_CONFIG_NAME,
    LOCAL_HELP_NAME,
    LOCAL_HELP_TEMPLATE,
    LOCAL_TEMPLATE_NAME,
    _LOCAL_TEMPLATE,
    ensure_local_template,
)


__all__ = [
    "ArchitectCompass",
    "LOCAL_CONFIG_NAME",
    "LEGACY_LOCAL_CONFIG_NAME",
    "LOCAL_TEMPLATE_NAME",
    "LOCAL_HELP_NAME",
    "LOCAL_HELP_TEMPLATE",
    "FINGERPRINTS_NAME",
    "FINGERPRINTS_VERSION",
    "_LOCAL_TEMPLATE",
]


class ArchitectCompass(
    ConfigLoaderMixin,
    OutboundResolverMixin,
    AnalyzePipelineMixin,
    ScanWorkerMixin,
    EntryPointsMixin,
    FinalizeMixin,
):
    def __init__(
        self,
        force_full=False,
        project_root=None,
        config_path=None,
        output_dir=None,
        progress_callback=None,
    ):
        """`config_path` reemplaza a `mapper_config.json`; `output_dir`, a `<project_root>/.map`; `progress_callback(rel_path, scanned, reused)` se llama por cada archivo del escaneo."""
        self.force_full = bool(force_full)
        self.script_dir = Path(__file__).parent.parent.absolute()
        if config_path is not None:
            self.global_config_path = Path(config_path).resolve()
        else:
            self.global_config_path = self.script_dir / "mapper_config.json"
        if project_root is not None:
            self.project_root = Path(project_root).resolve()
        else:
            self.project_root = Path.cwd()
        if output_dir is not None:
            self.map_dir = Path(output_dir).resolve()
        else:
            self.map_dir = self.project_root / ".map"
        self.local_config_path = self.map_dir / LOCAL_CONFIG_NAME
        self.legacy_local_config_path = self.map_dir / LEGACY_LOCAL_CONFIG_NAME
        self.fingerprints_path = self.map_dir / FINGERPRINTS_NAME
        self._progress_callback = progress_callback

        self.config = self.load_config_hierarchy()

        self.rules = self.config.get("basal_rules", {}) or {}
        self.graph_rules = self.config.get("graph", {}) or {}
        self.external_services = self.config.get("external_services", {}) or {}
        self._external_index = self._build_external_index(self.external_services)
        self._external_url_index = self._build_external_url_index(self.external_services)
        self.default_edge_type = resolve_default_edge_type(self.config)

        self.map_dir.mkdir(exist_ok=True)
        self.ensure_local_template()

        # --- Filtros del escaneo -----------------------------------------
        self.ignore_folders = set(self.rules.get("ignore_folders", []))
        self.ignore_files = set(self.rules.get("ignore_files", []))
        self.ignore_patterns = list(self.rules.get("ignore_patterns", []))
        self.text_extensions = set(
            self.rules.get("text_extensions", [".py", ".js", ".json", ".css"])
        )
        self.asset_extensions = set(
            ext.lower() for ext in
            (self.rules.get("asset_extensions") or []) if ext
        )
        self._filter_counts = {
            "asset": 0,
            "ignored": 0,
            "self_edge": 0,
            "ignore_outbound": 0,
        }

        self.file_registry = {}
        self._index_existing_files()

        # --- Stack de cada carpeta ---------------------------------------
        self.stack_detector = StackDetector(
            stack_markers=self.config.get("stack_markers", {}) or {},
            ignore_folders=self.ignore_folders,
            text_extensions=self.text_extensions,
        )
        self.stack_map = self.stack_detector.detect(self.project_root)

        # --- Resolución de rutas -----------------------------------------
        theme_root, plugins_root = self._detect_wp_roots()
        self.path_resolver = PathResolver(
            self.project_root,
            config=self.config,
            theme_root=theme_root,
            plugins_root=plugins_root,
        )

        # --- Caché de huellas --------------------------------------------
        self._cached_external_tiers = {}
        self.previous_cache = self._load_fingerprints()
        self.current_cache = {}

        self.atlas = {
            "generated_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "project_name": self.project_root.name,
            "identities": [],
            "stack_map": dict(self.stack_map),
            "summary": {"total_files": 0, "relevant_files": 0},
            "connectivity": {"inbound": [], "outbound": []},
            "audit": {"structural_health": 100.0, "warnings": []},
            "anomalies": [],
            "files": {},
            "orphans": [],
            "ambiguous": []
        }
        self._edges = []
        self._external_nodes = {}
        self._external_node_tiers = {}
        self._metadata_calls = {}
        self._metadata_assets = {}
        self._metadata_filtered_refs = {}
        self._all_scanned_files = []
        self._dynamic_deps = self._normalize_dynamic_deps(
            self.config.get("dynamic_deps", {}) or {}
        )

    # ------------------------------------------------------------------
    # La config del proyecto en .map/ (compass/template_io.py)
    # ------------------------------------------------------------------
    def ensure_local_template(self):
        ensure_local_template(self.map_dir, self.script_dir)

    def _ensure_local_json(self):
        from compass.template_io import _ensure_local_json
        _ensure_local_json(self.map_dir)

    def _ensure_local_help_md(self):
        from compass.template_io import _ensure_local_help_md
        _ensure_local_help_md(self.map_dir, self.script_dir)
