"""Persistence of trained model artefacts (the "model registry").

Artefacts written to ``<repo>/models``:

* ``propintel_lr_v{N}.joblib`` - the fitted scikit-learn Pipeline
  (imputation + one-hot encoding + LinearRegression), i.e. the full
  preprocessing *and* prediction pipeline required at inference time.
* ``registry.json``            - JSON metadata: the *current* production
  version, its metrics, coefficients and dataset provenance.

The production model is only switched when :func:`promote` is called with a
run that passed validation (see ``app.services.training_service``).
"""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import joblib

from app.core.config import settings

ARTIFACT_PREFIX = "propintel_lr_v"
REGISTRY_FILENAME = "registry.json"


class ModelNotFoundError(RuntimeError):
    """Raised when no trained model artefact is available."""


def _artifact_name(version: int) -> str:
    return f"{ARTIFACT_PREFIX}{version}.joblib"


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


# --------------------------------------------------------------------------
# Registry file
# --------------------------------------------------------------------------

def registry_path() -> Path:
    return settings.models_path / REGISTRY_FILENAME


def read_registry() -> dict[str, Any]:
    path = registry_path()
    if not path.exists():
        return {"current_version": None, "versions": []}
    with path.open("r", encoding="utf-8") as fh:
        return json.load(fh)


def _write_registry(registry: dict[str, Any]) -> None:
    with registry_path().open("w", encoding="utf-8") as fh:
        json.dump(registry, fh, indent=2, default=str)


def next_version() -> int:
    registry = read_registry()
    versions = [int(v.get("version", 0)) for v in registry.get("versions", [])]
    return (max(versions) if versions else 0) + 1


def list_versions() -> list[dict[str, Any]]:
    return read_registry().get("versions", [])


def get_version(version: int) -> dict[str, Any] | None:
    for entry in list_versions():
        if int(entry.get("version", -1)) == int(version):
            return entry
    return None


# --------------------------------------------------------------------------
# Save / promote
# --------------------------------------------------------------------------

def save_artifact(
    pipeline,
    *,
    version: int,
    metadata: dict[str, Any],
) -> dict[str, Any]:
    """Persist the fitted pipeline and register it (without promoting it)."""
    artifact = settings.models_path / _artifact_name(version)
    joblib.dump(pipeline, artifact)

    registry = read_registry()
    entry = {
        "version": version,
        "artifact": artifact.name,
        "created_at": _now_iso(),
        "promoted": False,
        **metadata,
    }
    registry.setdefault("versions", []).append(entry)
    _write_registry(registry)
    return entry


def promote(version: int) -> dict[str, Any]:
    """Mark ``version`` as the current production model."""
    registry = read_registry()
    found = None
    for entry in registry.get("versions", []):
        entry["promoted"] = int(entry.get("version", -1)) == int(version)
        if entry["promoted"]:
            found = entry
    if found is None:
        raise ModelNotFoundError(f"Model version {version} is not registered.")
    registry["current_version"] = version
    registry["promoted_at"] = _now_iso()
    _write_registry(registry)
    return found


def current_metadata() -> dict[str, Any] | None:
    registry = read_registry()
    version = registry.get("current_version")
    if version is None:
        return None
    return get_version(int(version))


def load_pipeline(version: int | None = None):
    """Load the production pipeline (or a specific version) from disk."""
    if version is None:
        meta = current_metadata()
        if meta is None:
            raise ModelNotFoundError(
                "No production model is registered. Run `python ml/train.py` to train one."
            )
        version = int(meta["version"])
        artifact_name = meta["artifact"]
    else:
        meta = get_version(version)
        if meta is None:
            raise ModelNotFoundError(f"Model version {version} is not registered.")
        artifact_name = meta["artifact"]

    path = settings.models_path / artifact_name
    if not path.exists():
        raise ModelNotFoundError(
            f"Model artefact '{artifact_name}' is missing from {settings.models_path}. "
            "Retrain with `python ml/train.py`."
        )
    return joblib.load(path)


def model_is_available() -> bool:
    try:
        meta = current_metadata()
        if meta is None:
            return False
        return (settings.models_path / meta["artifact"]).exists()
    except Exception:  # pragma: no cover - defensive
        return False
