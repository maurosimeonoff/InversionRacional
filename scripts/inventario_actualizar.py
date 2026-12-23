#!/usr/bin/env python3
"""Inventario estático y reproducible del monolito actualizar.py (solo stdlib)."""
from __future__ import annotations

import argparse
import ast
import hashlib
import json
import symtable
from collections import Counter
from pathlib import Path


DYNAMIC_CALLS = {"exec", "eval", "globals", "locals", "vars", "__import__"}


def _name_of_call(node: ast.Call) -> str:
    func = node.func
    if isinstance(func, ast.Name):
        return func.id
    if isinstance(func, ast.Attribute):
        parts = []
        current = func
        while isinstance(current, ast.Attribute):
            parts.append(current.attr)
            current = current.value
        if isinstance(current, ast.Name):
            parts.append(current.id)
        return ".".join(reversed(parts))
    return ast.dump(func, include_attributes=False)


def _top_level_names(tree: ast.Module):
    definitions = {}
    rows = []
    for node in tree.body:
        names = []
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            names.append((node.name, type(node).__name__))
        elif isinstance(node, (ast.Assign, ast.AnnAssign, ast.NamedExpr)):
            targets = node.targets if isinstance(node, ast.Assign) else [node.target]
            for target in targets:
                for child in ast.walk(target):
                    if isinstance(child, ast.Name) and isinstance(child.ctx, ast.Store):
                        names.append((child.id, "module_binding"))
        elif isinstance(node, (ast.Import, ast.ImportFrom)):
            for alias in node.names:
                if alias.name != "*":
                    names.append((alias.asname or alias.name.split(".")[0], "import_binding"))
        for name, kind in names:
            definitions.setdefault(name, node)
            rows.append({
                "name": name,
                "kind": kind,
                "line": getattr(node, "lineno", 1),
                "end_line": getattr(node, "end_lineno", getattr(node, "lineno", 1)),
            })
    return definitions, rows


def _scope_for(node: ast.AST, parent: symtable.SymbolTable):
    for child in parent.get_children():
        if child.get_name() == getattr(node, "name", "") and child.get_lineno() == getattr(node, "lineno", -1):
            return child
    return None


class _DependencyVisitor(ast.NodeVisitor):
    """Recorre un solo ámbito y omite cuerpos de ámbitos anidados."""

    def __init__(self, root: ast.AST, scope: symtable.SymbolTable, defined: set[str]):
        self.root = root
        self.scope = scope
        self.defined = defined
        self.dependencies = set()
        self.global_reads = set()
        self.global_writes = set()

    def _is_global(self, node: ast.AST) -> bool:
        if not isinstance(node, ast.Name):
            return False
        try:
            return self.scope.lookup(node.id).is_global()
        except KeyError:
            return False

    def visit_Name(self, node: ast.Name) -> None:
        if not self._is_global(node):
            return
        if isinstance(node.ctx, ast.Load):
            self.global_reads.add(node.id)
            if node.id in self.defined:
                self.dependencies.add(node.id)
        elif isinstance(node.ctx, (ast.Store, ast.Del)):
            self.global_writes.add(node.id)
            if node.id in self.defined:
                self.dependencies.add(node.id)

    def visit_AugAssign(self, node: ast.AugAssign) -> None:
        if self._is_global(node.target):
            self.global_reads.add(node.target.id)
            self.global_writes.add(node.target.id)
            if node.target.id in self.defined:
                self.dependencies.add(node.target.id)
        else:
            self.visit(node.target)
        self.visit(node.value)

    def visit_FunctionDef(self, node: ast.FunctionDef) -> None:
        if node is self.root:
            for item in node.body:
                self.visit(item)

    def visit_AsyncFunctionDef(self, node: ast.AsyncFunctionDef) -> None:
        if node is self.root:
            for item in node.body:
                self.visit(item)

    def visit_ClassDef(self, node: ast.ClassDef) -> None:
        if node is self.root:
            for item in node.body:
                self.visit(item)

    def visit_Lambda(self, node: ast.Lambda) -> None:
        return


def analyze_source(source: str, filename: str = "actualizar.py") -> dict:
    tree = ast.parse(source, filename=filename)
    module_table = symtable.symtable(source, filename, "exec")
    definitions, symbol_rows = _top_level_names(tree)
    defined_names = set(definitions)

    imports = []
    star_imports = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            imports.append({
                "line": node.lineno,
                "module": None,
                "names": [{"name": alias.name, "alias": alias.asname} for alias in node.names],
            })
        elif isinstance(node, ast.ImportFrom):
            row = {
                "line": node.lineno,
                "module": node.module,
                "level": node.level,
                "names": [{"name": alias.name, "alias": alias.asname} for alias in node.names],
            }
            imports.append(row)
            if any(alias.name == "*" for alias in node.names):
                star_imports.append(row)

    dynamic_accesses = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Call):
            name = _name_of_call(node)
            if name in DYNAMIC_CALLS or name == "importlib.import_module":
                dynamic_accesses.append({"line": node.lineno, "call": name})

    top_level_calls = []
    for statement in tree.body:
        if isinstance(statement, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef, ast.Import, ast.ImportFrom)):
            continue
        if (
            isinstance(statement, ast.If)
            and isinstance(statement.test, ast.Compare)
            and isinstance(statement.test.left, ast.Name)
            and statement.test.left.id == "__name__"
        ):
            continue
        for node in ast.walk(statement):
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef, ast.Lambda)):
                continue
            if isinstance(node, ast.Call):
                top_level_calls.append({
                    "line": node.lineno,
                    "call": _name_of_call(node),
                    "statement": type(statement).__name__,
                })

    duplicate_counts = Counter(
        row["name"] for row in symbol_rows
        if row["kind"] in {"FunctionDef", "AsyncFunctionDef", "ClassDef"}
    )
    duplicates = sorted(name for name, count in duplicate_counts.items() if count > 1)

    symbols = []
    dependency_graph = {}
    global_accesses = {}
    for row in symbol_rows:
        node = next(
            (
                candidate for candidate in tree.body
                if getattr(candidate, "lineno", None) == row["line"]
                and (
                    getattr(candidate, "name", None) == row["name"]
                    or row["kind"] not in {"FunctionDef", "AsyncFunctionDef", "ClassDef"}
                )
            ),
            definitions[row["name"]],
        )
        result = dict(row)
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            scope = _scope_for(node, module_table)
            if scope is not None:
                visitor = _DependencyVisitor(node, scope, defined_names)
                visitor.visit(node)
                dependency_graph[row["name"]] = sorted(visitor.dependencies - {row["name"]})
                global_accesses[row["name"]] = {
                    "reads": sorted(visitor.global_reads),
                    "writes": sorted(visitor.global_writes),
                }
                result["arguments"] = (
                    [arg.arg for arg in node.args.posonlyargs + node.args.args + node.args.kwonlyargs]
                    if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) else []
                )
            else:
                dependency_graph[row["name"]] = []
                global_accesses[row["name"]] = {"reads": [], "writes": []}
        symbols.append(result)

    module_globals = []
    for symbol in module_table.get_symbols():
        if symbol.is_global() and (symbol.is_referenced() or symbol.is_assigned()):
            module_globals.append({
                "name": symbol.get_name(),
                "reads": bool(symbol.is_referenced()),
                "writes": bool(symbol.is_assigned()),
            })

    return {
        "schema_version": 1,
        "source": filename,
        "sha256": hashlib.sha256(source.encode("utf-8")).hexdigest(),
        "line_count": len(source.splitlines()),
        "top_level_symbols": symbols,
        "imports": sorted(imports, key=lambda item: item["line"]),
        "star_imports": sorted(star_imports, key=lambda item: item["line"]),
        "duplicate_functions_classes": duplicates,
        "dynamic_accesses": sorted(dynamic_accesses, key=lambda item: item["line"]),
        "top_level_calls": sorted(top_level_calls, key=lambda item: item["line"]),
        "module_global_bindings": sorted(module_globals, key=lambda item: item["name"]),
        "global_accesses_by_scope": global_accesses,
        "dependency_graph": dependency_graph,
    }


def render_markdown(data: dict) -> str:
    def bullets(items):
        return "\n".join(f"- {item}" for item in items) if items else "- Ninguno detectado."

    imports = [
        f"L{row['line']}: {row.get('module') or ''} "
        f"{', '.join(item['name'] for item in row['names'])}"
        for row in data["imports"]
    ]
    dynamic = [f"L{row['line']}: {row['call']}" for row in data["dynamic_accesses"]]
    stars = [f"L{row['line']}: from {row['module']} import *" for row in data["star_imports"]]
    effects = [f"L{row['line']}: {row['call']} ({row['statement']})" for row in data["top_level_calls"]]
    symbols = [
        f"| {row['name']} | {row['kind']} | {row['line']}–{row['end_line']} |"
        for row in data["top_level_symbols"]
    ]
    return "\n".join([
        "# Inventario AST de actualizar.py",
        "",
        f"- Archivo: {data['source']}",
        f"- Líneas: **{data['line_count']:,}**",
        f"- SHA-256: {data['sha256']}",
        f"- Símbolos de nivel superior: **{len(data['top_level_symbols'])}**",
        f"- Imports: **{len(data['imports'])}**",
        f"- Accesos dinámicos: **{len(data['dynamic_accesses'])}**",
        f"- Llamadas de nivel superior: **{len(data['top_level_calls'])}**",
        "",
        "## Imports",
        bullets(imports),
        "",
        "## Imports comodín",
        bullets(stars),
        "",
        "## Accesos dinámicos",
        bullets(dynamic),
        "",
        "## Llamadas durante la importación",
        bullets(effects),
        "",
        "## Funciones y clases duplicadas",
        bullets(data["duplicate_functions_classes"]),
        "",
        "## Símbolos",
        "| Nombre | Tipo | Líneas |",
        "|---|---|---:|",
        *symbols,
        "",
    ])


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", default="actualizar.py")
    parser.add_argument("--json", dest="json_path", default="artifacts/arquitectura/actualizar_ast.json")
    parser.add_argument("--markdown", dest="markdown_path", default="artifacts/arquitectura/actualizar_ast.md")
    args = parser.parse_args()

    source = Path(args.source).read_text(encoding="utf-8")
    inventory = analyze_source(source, args.source)
    json_path = Path(args.json_path)
    markdown_path = Path(args.markdown_path)
    json_path.parent.mkdir(parents=True, exist_ok=True)
    markdown_path.parent.mkdir(parents=True, exist_ok=True)
    json_path.write_text(json.dumps(inventory, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    markdown_path.write_text(render_markdown(inventory), encoding="utf-8")
    print(json.dumps({
        "source": inventory["source"],
        "sha256": inventory["sha256"],
        "line_count": inventory["line_count"],
        "top_level_symbols": len(inventory["top_level_symbols"]),
        "dynamic_accesses": len(inventory["dynamic_accesses"]),
        "star_imports": len(inventory["star_imports"]),
    }, ensure_ascii=False))


if __name__ == "__main__":
    main()
