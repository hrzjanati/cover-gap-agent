import json
import shutil
import subprocess
from datetime import UTC, datetime
from pathlib import Path

import pytest

from covergap.app import REAL_RUN
from covergap.models.case import Case
from covergap.models.schemas import Decision
from covergap.views.report import render

DEMO = Path(__file__).parents[1] / "demo" / "demo.js"
SCRIPT = """
const {profile, render} = require(process.argv[1]);
const c = JSON.parse(require('fs').readFileSync(0, 'utf8'));
console.log(JSON.stringify({risk: profile(c.analysis.findings), report: render(c)}));
"""


@pytest.mark.skipif(not shutil.which("node"), reason="needs Node.js")
def test_online_demo_matches_the_app():
    case = Case.model_validate_json(REAL_RUN.read_text())
    for i, finding in enumerate(case.analysis.findings):
        finding.decision = Decision.REJECTED if i % 5 == 0 else Decision.ACCEPTED
    case.approved_at = datetime(2026, 12, 5, tzinfo=UTC)
    body = case.model_dump_json()
    done = subprocess.run(
        ["node", "-e", SCRIPT, str(DEMO)], input=body, capture_output=True, text=True, check=True
    )
    demo = json.loads(done.stdout)
    assert demo["risk"] == case.risk.model_dump()
    assert demo["report"] == render(Case.model_validate_json(body))
