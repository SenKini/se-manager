"""检查 Python 源码体积预算：单文件与单函数行数。"""

from __future__ import annotations

import ast
import sys
from pathlib import Path

MAX_FILE_LINES = 300
MAX_FUNCTION_LINES = 50
DEFAULT_PATHS = ("apps/api/src", "scripts")


def iter_python_files(paths: list[Path]) -> list[Path]:
    files: list[Path] = []
    for path in paths:
        if path.is_file() and path.suffix == ".py":
            files.append(path)
        elif path.is_dir():
            files.extend(sorted(path.rglob("*.py")))
    return files


def check_file(path: Path) -> list[str]:
    source = path.read_text(encoding="utf-8")
    line_count = len(source.splitlines())
    problems: list[str] = []

    if line_count > MAX_FILE_LINES:
        problems.append(f"{path}:{line_count} 行，超过文件上限 {MAX_FILE_LINES}")

    tree = ast.parse(source, filename=str(path))
    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            span = node.end_lineno - node.lineno + 1 if node.end_lineno else 0
            if span > MAX_FUNCTION_LINES:
                problems.append(
                    f"{path}:{node.lineno} {node.name} {span} 行，超过函数上限 {MAX_FUNCTION_LINES}"
                )

    return problems


def main(argv: list[str]) -> int:
    paths = [Path(item) for item in argv] or [Path(item) for item in DEFAULT_PATHS]
    missing = [str(path) for path in paths if not path.exists()]
    if missing:
        print("路径不存在: " + ", ".join(missing), file=sys.stderr)
        return 1

    problems: list[str] = []
    for path in iter_python_files(paths):
        problems.extend(check_file(path))

    if problems:
        print("体积预算超限:", file=sys.stderr)
        for problem in problems:
            print("  " + problem, file=sys.stderr)
        return 1

    print("体积预算通过")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
