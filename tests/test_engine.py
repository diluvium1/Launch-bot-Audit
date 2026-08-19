from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from engine.scan import scan_tree


def test_fixture_hits_expected_checks():
    result = scan_tree(ROOT / "fixtures" / "shipped-fast", target="fixture/shipped-fast")
    assert len(result.checks) == 20
    by = {c.number: c for c in result.checks}
    # planted
    for n in (1, 2, 5, 6, 7, 8, 9, 10, 11, 12, 14, 15, 16, 17, 18, 19, 20):
        assert by[n].status == "proposed", f"check {n} should hit, got {by[n].status} ({by[n].note})"
    # no giant functions/components in the fixture
    assert by[3].status == "none-found"
    assert by[4].status == "none-found"
    assert result.related, "page-level token mint should be related to 17"


def test_never_skips():
    result = scan_tree(ROOT / "fixtures" / "shipped-fast")
    assert [c.number for c in result.checks] == list(range(1, 21))


def test_allow_narrows_tree():
    result = scan_tree(ROOT / "fixtures" / "shipped-fast", allow=["prisma"])
    by = {c.number: c for c in result.checks}
    assert by[18].status == "proposed"
    assert by[6].status == "none-found"


def test_waiver_drops_finding():
    result = scan_tree(
        ROOT / "fixtures" / "shipped-fast",
        waivers=[{"check": 6, "path": "app/api/items/route.ts"}],
    )
    by = {c.number: c for c in result.checks}
    assert by[6].status == "none-found"
