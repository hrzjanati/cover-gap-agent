import re
import shutil
import subprocess
from pathlib import Path

from covergap.analysis.services.ports import MAX_FILE_BYTES
from covergap.cases.controllers.cases import MAX_FILES
from covergap.web.views.pages import STATIC


def test_javascript_helpers(tmp_path):
    for folder in ("helpers", "locale"):
        shutil.copytree(STATIC / folder, tmp_path / folder)
    shutil.copy(Path(__file__).with_name("helpers.test.mjs"), tmp_path)
    (tmp_path / "package.json").write_text('{"type": "module"}')
    command = ["node", "--test", "helpers.test.mjs"]
    done = subprocess.run(command, cwd=tmp_path, capture_output=True, text=True, check=False)
    assert done.returncode == 0, done.stdout


def test_the_page_and_the_server_agree_on_upload_limits():
    code = (STATIC / "helpers" / "files.js").read_text()
    limits = {k: int(v) for k, v in re.findall(r"export const (MAX_\w+) = (\d+)", code)}
    assert limits == {"MAX_FILES": MAX_FILES, "MAX_MB": MAX_FILE_BYTES // 1024 // 1024}
