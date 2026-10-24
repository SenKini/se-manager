"""按约定创建后端与前端 feature 骨架。"""

from __future__ import annotations

import argparse
import re
import shutil
import sys
from pathlib import Path

NAME_PATTERN = re.compile(r"^[a-z][a-z0-9_]*$")
REPO_ROOT = Path(__file__).resolve().parents[1]
API_TEMPLATE = REPO_ROOT / "apps" / "api" / "templates" / "feature"
WEB_TEMPLATE = REPO_ROOT / "apps" / "web" / "templates" / "feature"


def render(source: Path, target: Path, name: str) -> None:
    text = source.read_text(encoding="utf-8").replace("{{name}}", name)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(text, encoding="utf-8", newline="\n")


def scaffold_backend(name: str) -> Path:
    target = REPO_ROOT / "apps" / "api" / "src" / "se_manager" / "features" / name
    if target.exists():
        raise SystemExit(f"后端 feature 已存在: {target}")
    shutil.copytree(API_TEMPLATE, target)
    for file in target.rglob("*.py"):
        file.write_text(
            file.read_text(encoding="utf-8").replace("{{name}}", name),
            encoding="utf-8",
            newline="\n",
        )
    return target


def scaffold_web(name: str) -> Path:
    target = REPO_ROOT / "apps" / "web" / "src" / "features" / name
    if target.exists():
        raise SystemExit(f"前端 feature 已存在: {target}")
    for source in WEB_TEMPLATE.iterdir():
        render(source, target / source.name, name)
    return target


def parse_args(argv: list[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="创建 feature 骨架")
    parser.add_argument("name", help="feature 名称，小写字母开头，可含数字与下划线")
    parser.add_argument(
        "--only",
        choices=("api", "web", "both"),
        default="both",
        help="只生成后端、只生成前端或两端都生成（默认）",
    )
    return parser.parse_args(argv)


def main(argv: list[str]) -> int:
    args = parse_args(argv)
    if not NAME_PATTERN.match(args.name):
        print("feature 名称不合法: " + args.name, file=sys.stderr)
        return 1

    created: list[Path] = []
    if args.only in ("api", "both"):
        created.append(scaffold_backend(args.name))
    if args.only in ("web", "both"):
        created.append(scaffold_web(args.name))

    for path in created:
        print("已创建 " + str(path.relative_to(REPO_ROOT)))

    if args.only in ("api", "both"):
        print("下一步：在 apps/api/src/se_manager/api/router.py 注册该 feature 的 router")
    if args.only in ("web", "both"):
        print("下一步：在 apps/web/src/router/index.ts 合并该 feature 的 routes")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
