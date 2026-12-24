import json

import pytest

from evaluation.validate_annotations import ROOT, validate


def test_contributions(tmp_path):
    cases, missing = validate(partial=True)
    assert len(cases) == 20 - 5 * len(missing)
    (tmp_path / "dev.json").write_bytes((ROOT / "dev.json").read_bytes())
    folder = tmp_path / "test"
    folder.mkdir()
    raw = (ROOT / "test/p2.json").read_bytes()
    (folder / "p2.json").write_bytes(raw)
    with pytest.raises(ValueError, match="Missing files"):
        validate(tmp_path)
    (folder / "p3.json").write_bytes(raw)
    with pytest.raises(ValueError, match="duplicates"):
        validate(tmp_path, partial=True)
    data = json.loads(raw)
    data[0]["budget_ceiling_cents"] = 1
    (folder / "p3.json").write_text(json.dumps(data), encoding="utf-8")
    with pytest.raises(ValueError, match="Budget ceiling"):
        validate(tmp_path, partial=True)
