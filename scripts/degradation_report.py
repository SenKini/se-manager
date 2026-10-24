#!/usr/bin/env python3
# mypy: ignore-errors
# ruff: noqa
# 上游脚本（code-standards-bootstrap 技能），保持原样以便与上游对比。
"""退化看板 / 语言无关的体量兜底检查。

统计：文件数、总 SLOC、单文件 SLOC 的 p50/p90/max、最大函数行数、重复率。
用途是看趋势 + 给没有现成 lint 规则的语言兜底，不替代 lint 的精确规则。

用法：
    python degradation_report.py <repo>
    python degradation_report.py <repo> --check            # 超阈值退出码 1，可当 CI 步骤
    python degradation_report.py <repo> --check --json     # 机器可读

函数行数与重复率是启发式（Python 用 AST，其他语言用括号匹配），只用来发现斜率变化。
"""

from __future__ import annotations

import argparse
import ast
import json
import os
import sys
from collections import Counter
from datetime import datetime

CODE_EXT = {
    ".py": "python",
    ".ts": "brace", ".tsx": "brace", ".js": "brace", ".jsx": "brace",
    ".mjs": "brace", ".cjs": "brace", ".java": "brace", ".go": "brace",
    ".rs": "brace", ".kt": "brace", ".cs": "brace", ".php": "brace",
    ".swift": "brace", ".scala": "brace",
}
SKIP_DIRS = {
    ".git", "node_modules", "dist", "build", "out", "target", "vendor",
    ".venv", "venv", "env", "__pycache__", ".mypy_cache", ".ruff_cache",
    ".next", ".nuxt", "coverage", "generated", ".idea", ".vscode",
}
COMMENT_PREFIX = ("#", "//", "/*", "*", "*/", "--", ";;")
MAX_LINES_GUARD = 400_000


def is_comment(ln: str) -> bool:
    s = ln.lstrip()
    return s.startswith(COMMENT_PREFIX) if s else False


def read_sloc(path: str) -> tuple[list[str], int]:
    """返回 (原始行, SLOC 行号集合)。SLOC = 非空且非纯注释行。"""
    try:
        with open(path, encoding="utf-8", errors="replace") as f:
            raw = f.read().splitlines()
    except OSError:
        return [], 0
    sloc_lines: list[str] = []
    in_block = False
    for ln in raw:
        s = ln.strip()
        if not s:
            continue
        if in_block:
            if "*/" in s:
                in_block = False
            continue
        if s.startswith("/*"):
            if "*/" not in s:
                in_block = True
            continue
        if is_comment(ln):
            continue
        sloc_lines.append(s)
    return raw, len(sloc_lines)


def iter_funcs_py(path: str) -> list[tuple[int, int, str]]:
    """AST 精确取函数跨度（行数, 起始行, 名称）。"""
    try:
        with open(path, encoding="utf-8", errors="replace") as f:
            tree = ast.parse(f.read())
    except (OSError, SyntaxError):
        return []
    out = []
    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            end = getattr(node, "end_lineno", None) or node.lineno
            out.append((end - node.lineno + 1, node.lineno, node.name))
    return out


BRACE_SIG = (
    "function ", "=> {", "=>{", ") {", "){", "func ", "fn ", "public ", "private ",
    "protected ", "static ", "@", "init(", "constructor(",
)
CONTROL = (
    "if ", "if(", "for", "while", "switch", "catch", "else", "try", "do ", "with",
    "match ", "case ", "return", "foreach", "using ", "lock ", "synchronized",
)


def iter_funcs_brace(raw: list[str]) -> list[tuple[int, int, str]]:
    """括号匹配的近似实现：找到像签名的行，再数到配对的 }。控制语句不计入。"""
    out = []
    depth = 0
    start = -1
    start_name = ""
    for i, ln in enumerate(raw, start=1):
        s = ln.strip()
        if depth == 0:
            if not s or s.startswith(("//", "*", "/*", "#")):
                continue
            if s.startswith(CONTROL):
                continue
            if any(k in s for k in BRACE_SIG) and "{" in s + "{" and "(" in s:
                start = i
                head = s.split("(")[0]
                start_name = (head.split()[-1] if head.split() else s)[:40]
                depth = s.count("{") - s.count("}")
                if depth <= 0:
                    out.append((1, start, start_name))
                    start, depth = -1, 0
            continue
        depth += s.count("{") - s.count("}")
        if depth <= 0:
            out.append((i - start + 1, start, start_name))
            start, depth = -1, 0
    return out


def pct(values: list[int], p: float) -> int:
    if not values:
        return 0
    vs = sorted(values)
    idx = min(len(vs) - 1, max(0, int(round((len(vs) - 1) * p))))
    return vs[idx]


def dup_rate(all_lines: list[list[str]], window: int) -> tuple[int, int]:
    total = sum(len(x) for x in all_lines)
    if window < 2 or total == 0:
        return 0, total
    counts: Counter[tuple[str, ...]] = Counter()
    per_file: list[list[tuple[str, ...]]] = []
    for lines in all_lines:
        keys = [tuple(lines[i:i + window]) for i in range(len(lines) - window + 1)]
        per_file.append(keys)
        counts.update(keys)
    dup = 0
    for lines, keys in zip(all_lines, per_file):
        hit: set[int] = set()
        for i, k in enumerate(keys):
            if counts[k] > 1:
                hit.update(range(i, i + window))
        dup += min(len(hit), len(lines))
    return dup, total


def scan(root: str) -> list[tuple[str, list[str], int]]:
    """返回 [(相对路径, 原始行, sloc)]。跳过构建产物与依赖目录。"""
    files: list[tuple[str, list[str], int]] = []
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = sorted(d for d in dirnames if d not in SKIP_DIRS and not d.startswith("."))
        for name in sorted(filenames):
            if os.path.splitext(name)[1].lower() not in CODE_EXT:
                continue
            full = os.path.join(dirpath, name)
            raw, sloc = read_sloc(full)
            if raw:
                files.append((os.path.relpath(full, root).replace("\\", "/"), raw, sloc))
    return files


def build(root: str, files: list[tuple[str, list[str], int]], args) -> dict:
    slocs = [f[2] for f in files]
    biggest = max(files, key=lambda f: f[2])
    funcs: list[tuple[int, int, str, str]] = []
    for rel, raw, _ in files:
        lang = CODE_EXT[os.path.splitext(rel)[1].lower()]
        found = iter_funcs_py(os.path.join(root, rel)) if lang == "python" else iter_funcs_brace(raw)
        funcs.extend((span, line, name, rel) for span, line, name in found)
    dup, tot = dup_rate([[l.strip() for l in f[1] if l.strip()] for f in files], args.dup_window)
    return {
        "files": len(files),
        "sloc": sum(slocs),
        "truncated": sum(slocs) > MAX_LINES_GUARD,
        "p50": pct(slocs, .5), "p90": pct(slocs, .9),
        "max_file": biggest[0], "max_file_sloc": biggest[2],
        "worst_func": max(funcs, default=(0, 0, "", ""), key=lambda x: x[0]),
        "dup_pct": round(100.0 * dup / tot, 1) if tot else 0.0,
        "file_v": [(f[0], f[2]) for f in files if f[2] > args.max_file_lines],
        "func_v": sorted((f for f in funcs if f[0] > args.max_func_lines), key=lambda x: -x[0])[:8],
    }


def render(rep: dict, args) -> str:
    wf = rep["worst_func"]
    head = [
        f"# 退化看板 · {datetime.now():%Y-%m-%d %H:%M}",
        f"\n扫描 {rep['files']} 个文件 / {rep['sloc']} SLOC"
        + ("（超过保护上限，重复率统计可能被截断）" if rep["truncated"] else ""),
        f"单文件 SLOC：p50={rep['p50']}  p90={rep['p90']}  max={rep['max_file_sloc']}（{rep['max_file']}）",
    ]
    if wf[0]:
        head.append(f"最长函数：{wf[0]} 行 · {wf[3]}:{wf[1]} `{wf[2]}`")
    head.append(f"重复率：{rep['dup_pct']}%（{args.dup_window} 行窗口）")

    if not (rep["file_v"] or rep["func_v"] or rep["dup_pct"] > args.max_dup_rate):
        return "\n".join(head) + "\n\n全部在阈值内。"
    out = head + ["\n## 超阈值"]
    out += [f"- 文件 {n} 行 > {args.max_file_lines}：{p}" for p, n in sorted(rep["file_v"], key=lambda x: -x[1])]
    out += [f"- 函数 {s} 行 > {args.max_func_lines}：{rel}:{ln} `{nm}`" for s, ln, nm, rel in rep["func_v"]]
    if rep["dup_pct"] > args.max_dup_rate:
        out.append(f"- 重复率 {rep['dup_pct']}% > {args.max_dup_rate}%")
    return "\n".join(out)


def main() -> int:
    ap = argparse.ArgumentParser(description="代码体量与重复率看板（跨语言）")
    ap.add_argument("repo")
    ap.add_argument("--check", action="store_true", help="超阈值时退出码 1")
    ap.add_argument("--max-file-lines", type=int, default=300)
    ap.add_argument("--max-func-lines", type=int, default=50)
    ap.add_argument("--max-dup-rate", type=float, default=5.0, help="重复率上限，百分比")
    ap.add_argument("--dup-window", type=int, default=6, help="重复检测窗口（归一化后的连续行数）")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()

    root = os.path.abspath(args.repo)
    if not os.path.isdir(root):
        print(f"不是目录: {root}", file=sys.stderr)
        return 2
    files = scan(root)
    if not files:
        print(f"未找到代码文件（支持: {', '.join(sorted(CODE_EXT))}）", file=sys.stderr)
        return 2

    rep = build(root, files, args)
    over = bool(rep["file_v"] or rep["func_v"] or rep["dup_pct"] > args.max_dup_rate)
    if args.json:
        print(json.dumps({"root": root, "generated_at": datetime.now().isoformat(timespec="seconds"),
                          "ok": not over, **rep}, ensure_ascii=False, indent=2, default=list))
    else:
        print(render(rep, args))
    return 1 if (args.check and over) else 0



if __name__ == "__main__":
    sys.exit(main())
