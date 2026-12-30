import ast
from pathlib import Path

from core.models import ClassInfo, FunctionInfo, SourceAnalysis


def extract_parameters(
    node: ast.FunctionDef | ast.AsyncFunctionDef,
) -> list[str]:
    arguments = node.args

    parameters = [arg.arg for arg in arguments.posonlyargs + arguments.args]

    if arguments.vararg:
        parameters.append(f"*{arguments.vararg.arg}")

    parameters.extend(arg.arg for arg in arguments.kwonlyargs)

    if arguments.kwarg:
        parameters.append(f"**{arguments.kwarg.arg}")

    return parameters


class CallCollector(ast.NodeVisitor):
    def __init__(self):
        self.calls: set[str] = set()

    def visit_Call(self, node: ast.Call) -> None:
        self.calls.add(ast.unparse(node.func))
        self.generic_visit(node)

    def visit_FunctionDef(self, node: ast.FunctionDef) -> None:
        pass

    def visit_AsyncFunctionDef(self, node: ast.AsyncFunctionDef) -> None:
        pass

    def visit_ClassDef(self, node: ast.ClassDef) -> None:
        pass


def extract_function_calls(
    node: ast.FunctionDef | ast.AsyncFunctionDef,
) -> list[str]:
    collector = CallCollector()

    for statement in node.body:
        collector.visit(statement)

    return sorted(collector.calls)


class SourceVisitor(ast.NodeVisitor):
    def __init__(self, source_code: str, file_path: str):
        self.source_code = source_code
        self.analysis = SourceAnalysis(file_path=file_path)
        self.scope: list[str] = []

    def qualified_name(self, name: str) -> str:
        return ".".join([*self.scope, name])

    def visit_Import(self, node: ast.Import) -> None:
        self.analysis.imports.append(ast.unparse(node))

    def visit_ImportFrom(self, node: ast.ImportFrom) -> None:
        self.analysis.imports.append(ast.unparse(node))

    def visit_FunctionDef(self, node: ast.FunctionDef) -> None:
        self.process_function(node)

    def visit_AsyncFunctionDef(self, node: ast.AsyncFunctionDef) -> None:
        self.process_function(node)

    def process_function(
        self,
        node: ast.FunctionDef | ast.AsyncFunctionDef,
    ) -> None:
        start_line = min(
            [node.lineno] + [decorator.lineno for decorator in node.decorator_list]
        )

        end_line = node.end_lineno or node.lineno

        source_lines = self.source_code.splitlines(keepends=True)

        function = FunctionInfo(
            name=node.name,
            qualified_name=self.qualified_name(node.name),
            parameters=extract_parameters(node),
            start_line=start_line,
            end_line=end_line,
            source_code="".join(source_lines[start_line - 1 : end_line]).rstrip(),
            docstring=ast.get_docstring(node),
            is_async=isinstance(node, ast.AsyncFunctionDef),
            calls=extract_function_calls(node),
        )

        self.analysis.functions.append(function)

        self.scope.append(node.name)
        self.generic_visit(node)
        self.scope.pop()

    def visit_ClassDef(self, node: ast.ClassDef) -> None:
        methods = [
            child.name
            for child in node.body
            if isinstance(child, (ast.FunctionDef, ast.AsyncFunctionDef))
        ]

        class_info = ClassInfo(
            name=node.name,
            qualified_name=self.qualified_name(node.name),
            start_line=node.lineno,
            end_line=node.end_lineno or node.lineno,
            methods=methods,
            docstring=ast.get_docstring(node),
        )

        self.analysis.classes.append(class_info)

        self.scope.append(node.name)
        self.generic_visit(node)
        self.scope.pop()


def analyze_source(
    source_code: str,
    file_path: str = "<memory>",
) -> SourceAnalysis:
    tree = ast.parse(source_code, filename=file_path)

    visitor = SourceVisitor(source_code, file_path)
    visitor.visit(tree)

    return visitor.analysis


def analyze_file(
    file_path: str | Path,
    project_root: str | Path = ".",
) -> SourceAnalysis:
    root = Path(project_root).resolve()
    path = (root / file_path).resolve()

    if not path.is_relative_to(root):
        raise ValueError("Source file is outside the project root.")

    if path.suffix != ".py":
        raise ValueError("Only Python source files are supported.")

    source_code = path.read_text(encoding="utf-8")

    return analyze_source(
        source_code,
        path.relative_to(root).as_posix(),
    )


def find_function(
    analysis: SourceAnalysis,
    qualified_name: str,
) -> FunctionInfo | None:
    for function in analysis.functions:
        if function.qualified_name == qualified_name:
            return function

    return None


def find_function_by_line(
    analysis: SourceAnalysis,
    line_number: int,
) -> FunctionInfo | None:
    matches = [
        function
        for function in analysis.functions
        if function.start_line <= line_number <= function.end_line
    ]

    if not matches:
        return None

    return min(
        matches,
        key=lambda function: function.end_line - function.start_line,
    )
