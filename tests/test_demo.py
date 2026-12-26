import json
import subprocess
from datetime import UTC, datetime

from build import build

from covergap.analysis.models.schemas import Decision
from covergap.app import EXAMPLES
from covergap.cases.models.case import Case
from covergap.cases.views.report import render

SCRIPT = """
import {readFileSync} from 'node:fs';
const {profile, render} = await import(process.argv[1]);
const c = JSON.parse(readFileSync(0, 'utf8'));
console.log(JSON.stringify({risk: profile(c.analysis.findings), report: render(c)}));
"""


def test_online_demo_matches_the_app(tmp_path):
    build(tmp_path)
    (tmp_path / "package.json").write_text('{"type": "module"}')
    case = EXAMPLES.saved_run()
    for i, finding in enumerate(case.analysis.findings):
        finding.decision = Decision.REJECTED if i % 5 == 0 else Decision.ACCEPTED
    case.approved_at = datetime(2026, 12, 5, tzinfo=UTC)
    body = case.model_dump_json()
    command = ["node", "--input-type=module", "-e", SCRIPT, str(tmp_path / "demo.js")]
    done = subprocess.run(command, input=body, capture_output=True, text=True, check=True)
    demo = json.loads(done.stdout)
    assert demo["risk"] == case.risk.model_dump()
    assert demo["report"] == render(Case.model_validate_json(body))
