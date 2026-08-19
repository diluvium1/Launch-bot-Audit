from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from engine.jobs import save, validate


def test_validate_ok():
    errs = validate(
        {
            "email": "a@b.co",
            "target_repo": "acme/app",
            "branch": "main",
            "delivery_mode": "diff",
            "audience": "private",
        }
    )
    assert errs == []


def test_validate_bad_repo():
    errs = validate({"email": "a@b.co", "target_repo": "nope", "branch": "main"})
    assert any("target_repo" in e for e in errs)


def test_save_job(tmp_path: Path):
    path = tmp_path / "jobs.jsonl"
    row = save(path, {"email": "a@b.co", "target_repo": "acme/app", "branch": "main"})
    assert row["id"].startswith("LA-")
    assert row["amount_usd"] == 790
    assert path.read_text().strip()
