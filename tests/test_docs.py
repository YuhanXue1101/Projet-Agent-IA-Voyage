import re
from pathlib import Path

from evaluation.replay import cases
from travelagent.__main__ import REFERENCE
from travelagent.models import Budget, Request


def test_examples():
    doc = Path("DATA_CONTRACTS.md").read_text(encoding="utf-8")
    blocks = re.findall(r"```json\n(.*?)```", doc, re.DOTALL)
    for model, block in zip([Request, Request, Budget], blocks, strict=True):
        model.model_validate_json(block)
    assert (
        Request.model_validate_json(blocks[0])
        == Request(**REFERENCE)
        == Request(**cases()[0]["request"])
    )
    Request.model_validate_json(Path("examples/stay.json").read_bytes())


def test_local_links():
    for path in Path(".").glob("*.md"):
        for link in re.findall(r"\[[^\]\n]+\]\(([^)]+\.md)\)", path.read_text(encoding="utf-8")):
            assert Path(link).is_file(), link
