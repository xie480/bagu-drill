"""仅复制运行时所需文件，不覆盖既有 Skill。"""

import os
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def install(home):
    """向指定 Codex 主目录安装，返回目标目录；已存在则报错。"""
    target = home / "skills" / "bagu-drill"
    target.mkdir(parents=True, exist_ok=False)
    shutil.copy2(ROOT / "SKILL.md", target)
    for name, pattern in (
        ("scripts", "*.py"),
        ("resources", "*.json"),
        ("references", "*.md"),
        ("agents", "openai.yaml"),
    ):
        folder = target / name
        folder.mkdir()
        for file in (ROOT / name).glob(pattern):
            shutil.copy2(file, folder)
    return target


if __name__ == "__main__":
    home = Path(os.environ.get("CODEX_HOME", Path.home() / ".codex"))
    if not home.is_absolute():
        raise SystemExit("请指定绝对 CODEX_HOME")
    print(install(home))
