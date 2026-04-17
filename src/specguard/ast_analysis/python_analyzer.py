from __future__ import annotations
import ast
import zipfile
import io
from dataclasses import dataclass


@dataclass
class CodeEntity:
    entity_type: str   # "function" | "class" | "method"
    name: str
    docstring: str
    decorators: list[str]
    line_start: int
    line_end: int
    file: str


class PythonAnalyzer:
    """AST-based code entity extractor. Uses stdlib ast (no tree-sitter dep required)."""

    def extract_entities(self, source_code: str, filename: str = "") -> list[CodeEntity]:
        entities: list[CodeEntity] = []
        try:
            tree = ast.parse(source_code)
        except SyntaxError:
            return entities

        for node in ast.walk(tree):
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                decorators = [self._decorator_name(d) for d in node.decorator_list]
                entities.append(CodeEntity(
                    entity_type="function",
                    name=node.name,
                    docstring=ast.get_docstring(node) or "",
                    decorators=decorators,
                    line_start=node.lineno,
                    line_end=node.end_lineno or node.lineno,
                    file=filename,
                ))
            elif isinstance(node, ast.ClassDef):
                entities.append(CodeEntity(
                    entity_type="class",
                    name=node.name,
                    docstring=ast.get_docstring(node) or "",
                    decorators=[self._decorator_name(d) for d in node.decorator_list],
                    line_start=node.lineno,
                    line_end=node.end_lineno or node.lineno,
                    file=filename,
                ))
        return entities

    def _decorator_name(self, node: ast.expr) -> str:
        if isinstance(node, ast.Name):
            return node.id
        if isinstance(node, ast.Attribute):
            return f"{self._decorator_name(node.value)}.{node.attr}"
        if isinstance(node, ast.Call):
            return self._decorator_name(node.func)
        return ""

    def extract_from_files(self, code_files: dict[str, str]) -> list[CodeEntity]:
        entities = []
        for fname, src in code_files.items():
            entities.extend(self.extract_entities(src, fname))
        return entities

    def summarize_for_llm(self, entities: list[CodeEntity]) -> str:
        lines = []
        for e in entities:
            lines.append(f"[{e.entity_type}] {e.name} ({e.file}:{e.line_start})")
            if e.decorators:
                lines.append(f"  decorators: {', '.join(e.decorators)}")
            if e.docstring:
                lines.append(f"  docstring: {e.docstring[:200]}")
        return "\n".join(lines) if lines else "(no entities found)"

    def extract_test_functions(self, test_files: dict[str, str]) -> list[str]:
        names = []
        for fname, src in test_files.items():
            try:
                tree = ast.parse(src)
                for node in ast.walk(tree):
                    if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                        if node.name.startswith("test"):
                            names.append(f"{fname}::{node.name}")
            except SyntaxError:
                continue
        return names


def extract_zip_python_files(zip_bytes: bytes, max_files: int = 50) -> dict[str, str]:
    """Extract .py files from zip bytes → {filename: source_code}."""
    result: dict[str, str] = {}
    try:
        with zipfile.ZipFile(io.BytesIO(zip_bytes)) as zf:
            for info in zf.infolist():
                if len(result) >= max_files:
                    break
                name = info.filename
                if not name.endswith(".py"):
                    continue
                if "__pycache__" in name or name.endswith(".pyc"):
                    continue
                if info.file_size > 100_000:
                    continue
                try:
                    content = zf.read(name).decode("utf-8", errors="replace")
                    result[name] = content
                except Exception:
                    continue
    except zipfile.BadZipFile:
        pass
    return result
