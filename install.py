"""仅复制运行时所需文件，不覆盖既有 Skill。"""

import os
import shutil
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def install(home):
    """向指定 Codex 主目录安装，返回目标目录；已存在则报错。"""
    target = home / "skills" / "bagu-drill"
    target.parent.mkdir(parents=True, exist_ok=True)
    if target.exists():
        raise FileExistsError(target)
    # 在目标卷完整复制后再发布，复制失败只清理自己的临时目录。
    with tempfile.TemporaryDirectory(dir=target.parent) as staging:
        package = Path(staging) / target.name
        package.mkdir()
        for name in ("SKILL.md", "LICENSE", "NOTICE.md"):
            shutil.copy2(ROOT / name, package)
        for name, pattern in (
            ("scripts", "*.py"),
            ("resources", "*.json"),
            ("references", "*.md"),
            ("agents", "openai.yaml"),
        ):
            files = list((ROOT / name).glob(pattern))
            if not files:
                raise FileNotFoundError(ROOT / name / pattern)
            folder = package / name
            folder.mkdir()
            for file in files:
                shutil.copy2(file, folder)
        package.rename(target)
    return target


if __name__ == "__main__":
    home = Path(os.environ.get("CODEX_HOME", Path.home() / ".codex"))
    if not home.is_absolute():
        raise SystemExit("请指定绝对 CODEX_HOME")
    print(install(home))
