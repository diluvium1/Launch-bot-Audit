"""Shared loader for Launch bot Audit workflow variables."""

from __future__ import annotations

import json
import os
import re
from pathlib import Path
from typing import Any

try:
    import yaml
except ImportError as exc:  # pragma: no cover
    raise SystemExit("PyYAML is required. pip install -r scripts/requirements.txt") from exc

ROOT = Path(__file__).resolve().parents[1]
WORKFLOW = ROOT / "workflows" / "hardening-audit.yaml"
SCHEMA = ROOT / "schema" / "workflow-variables.schema.json"
RESOLVED_PATH = ROOT / ".lba" / "resolved.json"

BOOLS = {"true": True, "false": False, "1": True, "0": False, "yes": True, "no": False}
SPEC_KEYS = {
    "type",
    "required",
    "default",
    "description",
    "enum",
    "pattern",
    "example",
    "items",
    "minimum",
}


def _parse_scalar(raw: str) -> Any:
    s = raw.strip()
    if s.lower() in BOOLS:
        return BOOLS[s.lower()]
    if re.fullmatch(r"-?\d+", s):
        return int(s)
    if re.fullmatch(r"-?\d+\.\d+", s):
        return float(s)
    if (s.startswith("[") and s.endswith("]")) or (s.startswith("{") and s.endswith("}")):
        try:
            return json.loads(s)
        except json.JSONDecodeError:
            loaded = yaml.safe_load(s)
            return loaded
    return s


def load_workflow() -> dict[str, Any]:
    data = yaml.safe_load(WORKFLOW.read_text())
    if not isinstance(data, dict):
        raise SystemExit(f"workflow is not a mapping: {WORKFLOW}")
    return data


def defaults_from_workflow() -> dict[str, Any]:
    specs = load_workflow().get("variables") or {}
    out: dict[str, Any] = {}
    for name, spec in specs.items():
        if isinstance(spec, dict) and "default" in spec:
            out[name] = spec["default"]
    return out


def load_overlay(path: Path) -> dict[str, Any]:
    raw = yaml.safe_load(path.read_text()) or {}
    if not isinstance(raw, dict):
        raise SystemExit(f"overlay is not a mapping: {path}")
    if "variables" in raw and isinstance(raw["variables"], dict):
        first = next(iter(raw["variables"].values()), None)
        if isinstance(first, dict) and "type" in first and "default" in first:
            pass
        else:
            return dict(raw["variables"])
    skip = {"name", "version", "description", "steps", "variables"}
    return {k: v for k, v in raw.items() if k not in skip}


def env_overrides() -> dict[str, Any]:
    out: dict[str, Any] = {}
    for key, val in os.environ.items():
        if not key.startswith("LBA_"):
            continue
        name = key[4:].lower()
        out[name] = _parse_scalar(val)
    return out


def coerce(name: str, value: Any, spec: dict[str, Any]) -> Any:
    typ = spec.get("type", "string")
    if value is None:
        return value
    if typ == "boolean":
        if isinstance(value, bool):
            return value
        if isinstance(value, str) and value.lower() in BOOLS:
            return BOOLS[value.lower()]
        raise ValueError(f"{name}: expected boolean, got {value!r}")
    if typ == "number":
        return float(value)
    if typ == "integer":
        return int(value)
    if typ == "array":
        if isinstance(value, list):
            return value
        if isinstance(value, str):
            loaded = yaml.safe_load(value)
            if not isinstance(loaded, list):
                raise ValueError(f"{name}: expected array, got {value!r}")
            return loaded
        raise ValueError(f"{name}: expected array, got {value!r}")
    if typ == "string" and isinstance(value, bool):
        # YAML 1.1 treats off/on/yes/no as booleans.
        if name == "cadence":
            return "off" if value is False else "on-demand"
        return "true" if value else "false"
    return str(value)


def validate(values: dict[str, Any], specs: dict[str, Any]) -> list[str]:
    errors: list[str] = []
    known = set(specs)
    for key in values:
        if key not in known:
            errors.append(f"unknown variable: {key}")
    for name, spec in specs.items():
        if not isinstance(spec, dict):
            continue
        required = bool(spec.get("required"))
        missing = name not in values or values[name] in (None, "")
        if required and missing and "default" not in spec:
            errors.append(f"missing required variable: {name}")
            continue
        if name not in values:
            continue
        val = values[name]
        try:
            val = coerce(name, val, spec)
            values[name] = val
        except Exception as exc:  # noqa: BLE001
            errors.append(str(exc))
            continue
        if "enum" in spec and val not in spec["enum"]:
            errors.append(f"{name}: {val!r} not in {spec['enum']}")
        if "pattern" in spec and isinstance(val, str) and not re.fullmatch(str(spec["pattern"]), val):
            errors.append(f"{name}: {val!r} does not match {spec['pattern']}")
        if "minimum" in spec and isinstance(val, (int, float)) and val < spec["minimum"]:
            errors.append(f"{name}: {val} < minimum {spec['minimum']}")
    if values.get("open_pr") and values.get("delivery_mode") != "pr":
        errors.append("open_pr=true requires delivery_mode=pr")
    if values.get("apply_slice") == "custom" and not values.get("custom_slice"):
        errors.append("apply_slice=custom requires custom_slice to be a non-empty list")
    return errors


def resolve(file: Path | None = None, sets: dict[str, Any] | None = None) -> dict[str, Any]:
    wf = load_workflow()
    specs = wf.get("variables") or {}
    merged = defaults_from_workflow()
    if file:
        merged.update(load_overlay(file))
    merged.update(env_overrides())
    if sets:
        coerced_sets = {}
        for k, v in sets.items():
            if k in specs and isinstance(specs[k], dict):
                coerced_sets[k] = _parse_scalar(str(v)) if not isinstance(v, (list, dict, bool, int, float)) else v
            else:
                coerced_sets[k] = v
        merged.update(coerced_sets)
    errors = validate(merged, specs)
    if errors:
        raise SystemExit("variable errors:\n- " + "\n- ".join(errors))
    owner, repo = str(merged["target_repo"]).split("/", 1)
    merged["target_owner"] = owner
    merged["target_repo_name"] = repo
    merged["target_repo_slug"] = f"{owner}-{repo}"
    return merged


def write_resolved(values: dict[str, Any]) -> Path:
    RESOLVED_PATH.parent.mkdir(parents=True, exist_ok=True)
    RESOLVED_PATH.write_text(json.dumps(values, indent=2) + "\n")
    return RESOLVED_PATH


def export_env(values: dict[str, Any]) -> dict[str, str]:
    env: dict[str, str] = {}
    for k, v in values.items():
        if isinstance(v, (dict, list)):
            env[f"LBA_{k.upper()}"] = json.dumps(v)
        elif isinstance(v, bool):
            env[f"LBA_{k.upper()}"] = "true" if v else "false"
        else:
            env[f"LBA_{k.upper()}"] = str(v)
    return env
