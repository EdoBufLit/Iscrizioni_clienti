"""Deterministically compare source size at a Git revision and the worktree."""
from __future__ import annotations

import argparse
import ast
import json
import pathlib
import subprocess

EXTENSIONS = {".py", ".ts", ".tsx", ".js", ".jsx"}
ROOTS = ("app/", "frontend/src/")
TEST_SUFFIXES = (".test.ts", ".test.tsx", ".spec.ts", ".spec.tsx")


def is_source(path: str) -> bool:
    return path.startswith(ROOTS) and pathlib.PurePosixPath(path).suffix in EXTENSIONS and not (
        path.endswith(TEST_SUFFIXES) or "/tests/" in path or "/__tests__/" in path
    ) and not any(part in {"node_modules", "dist", "generated", "__pycache__"} for part in path.split("/"))


def git_files(revision: str) -> list[str]:
    names = subprocess.check_output(["git", "ls-tree", "-r", "--name-only", revision], text=True).splitlines()
    return [name for name in names if is_source(name)]


def line_count(data: bytes) -> int:
    return len(data.decode("utf-8", errors="replace").splitlines())


def complexity_snapshot(files: dict[str, bytes]) -> list[tuple[str, str, int, int]]:
    branch_nodes = (ast.If, ast.For, ast.AsyncFor, ast.While, ast.ExceptHandler, ast.IfExp, ast.Match)
    results = []
    for path, data in files.items():
        if not path.startswith("app/") or not path.endswith(".py"):
            continue
        try:
            tree = ast.parse(data.decode("utf-8", errors="replace"))
        except SyntaxError:
            continue
        for node in ast.walk(tree):
            if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                continue
            score = 1 + sum(1 for child in ast.walk(node) if isinstance(child, branch_nodes))
            results.append((path, node.name, score, node.end_lineno - node.lineno + 1))
    return sorted(results, key=lambda item: (-item[2], -item[3], item[0], item[1]))[:20]


def import_cycles(files: dict[str, bytes]) -> dict:
    modules = {}
    for path, data in files.items():
        if not path.startswith("app/") or not path.endswith(".py"):
            continue
        stem = pathlib.PurePosixPath(path).with_suffix("")
        module = ".".join(stem.parts[:-1]) if stem.name == "__init__" else ".".join(stem.parts)
        modules[module] = (path, data)

    graph = {module: set() for module in modules}
    for module, (_path, data) in modules.items():
        try:
            tree = ast.parse(data.decode("utf-8", errors="replace"))
        except SyntaxError:
            continue
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                graph[module].update(alias.name for alias in node.names if alias.name in modules)
            elif isinstance(node, ast.ImportFrom):
                if node.level:
                    base = ".".join(module.split(".")[:-node.level] + ([node.module] if node.module else []))
                else:
                    base = node.module or ""
                if base in modules:
                    graph[module].add(base)
                for alias in node.names:
                    candidate = f"{base}.{alias.name}".strip(".")
                    if candidate in modules:
                        graph[module].add(candidate)

    indices: dict[str, int] = {}
    lowlink: dict[str, int] = {}
    stack: list[str] = []
    active: set[str] = set()
    cycles = []

    def visit(module: str) -> None:
        indices[module] = lowlink[module] = len(indices)
        stack.append(module)
        active.add(module)
        for dependency in graph[module]:
            if dependency not in indices:
                visit(dependency)
                lowlink[module] = min(lowlink[module], lowlink[dependency])
            elif dependency in active:
                lowlink[module] = min(lowlink[module], indices[dependency])
        if indices[module] == lowlink[module]:
            component = set()
            while True:
                dependency = stack.pop()
                active.remove(dependency)
                component.add(dependency)
                if dependency == module:
                    break
            if len(component) > 1 or module in graph[module]:
                cycles.append(sorted(component))

    for module in sorted(graph):
        if module not in indices:
            visit(module)
    return {
        "modules": len(graph),
        "edges": sum(len(dependencies) for dependencies in graph.values()),
        "strongly_connected_components": sorted(cycles, key=lambda component: (len(component), component)),
    }


def snapshot(label: str, revision: str | None) -> dict:
    if revision:
        paths = git_files(revision)
        files = {path: subprocess.run(["git", "show", f"{revision}:{path}"], capture_output=True, check=True).stdout for path in paths}
    else:
        paths = [p.as_posix() for root in ("app", "frontend/src") for p in pathlib.Path(root).rglob("*") if p.is_file() and is_source(p.as_posix())]
        files = {path: pathlib.Path(path).read_bytes() for path in paths}
    sizes = {path: line_count(data) for path, data in files.items()}
    groups = {}
    for prefix in ROOTS:
        values = {path: count for path, count in sizes.items() if path.startswith(prefix)}
        groups[prefix] = {
            "files": len(values), "lines": sum(values.values()),
            "over_500": sum(n > 500 for n in values.values()),
            "over_1000": sum(n > 1000 for n in values.values()),
            "over_2000": sum(n > 2000 for n in values.values()),
            "top_20": sorted(values.items(), key=lambda item: (-item[1], item[0]))[:20],
        }
    return {
        "label": label,
        "revision": revision or "worktree",
        "groups": groups,
        "backend_complexity_top_20": complexity_snapshot(files),
        "backend_import_graph": import_cycles(files),
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--baseline", default="85cabf57cd32c50868c0175d4e20687d7eb2ef2c")
    args = parser.parse_args()
    print(json.dumps([snapshot("before", args.baseline), snapshot("after", None)], indent=2))


if __name__ == "__main__":
    main()
