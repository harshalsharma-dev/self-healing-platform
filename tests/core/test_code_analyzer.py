from pathlib import Path

import pytest

from core.code_analyzer import (
    analyze_file,
    analyze_source,
    find_function,
    find_function_by_line,
)

PROJECT_ROOT = Path(__file__).resolve().parents[2]


def test_analyze_actual_pricing_file():
    analysis = analyze_file(
        "demo_app/pricing.py",
        project_root=PROJECT_ROOT,
    )

    assert analysis.file_path == "demo_app/pricing.py"
    assert len(analysis.functions) == 4

    assert {function.name for function in analysis.functions} == {
        "round_money",
        "calculate_subtotal",
        "calculate_discount",
        "generate_invoice",
    }


def test_extract_imports():
    source = """
import os
from decimal import Decimal
"""

    analysis = analyze_source(source)

    assert analysis.imports == [
        "import os",
        "from decimal import Decimal",
    ]


def test_extract_function_parameters():
    source = """
def calculate(price, quantity):
    return price * quantity
"""

    analysis = analyze_source(source)
    function = find_function(analysis, "calculate")

    assert function is not None
    assert function.parameters == ["price", "quantity"]


def test_extract_advanced_parameters():
    source = """
def process(a, /, b, *args, enabled=True, **kwargs):
    pass
"""

    analysis = analyze_source(source)
    function = find_function(analysis, "process")

    assert function is not None
    assert function.parameters == [
        "a",
        "b",
        "*args",
        "enabled",
        "**kwargs",
    ]


def test_extract_function_source():
    source = """def calculate(a, b):
    return a + b
"""

    analysis = analyze_source(source)
    function = find_function(analysis, "calculate")

    assert function is not None
    assert function.source_code == source.rstrip()
    assert function.start_line == 1
    assert function.end_line == 2


def test_extract_docstring():
    source = '''
def calculate():
    """Calculate invoice total."""
    return 100
'''

    analysis = analyze_source(source)
    function = find_function(analysis, "calculate")

    assert function is not None
    assert function.docstring == "Calculate invoice total."


def test_extract_function_calls():
    source = """
def generate_invoice(order):
    subtotal = calculate_subtotal(order)
    return round_money(subtotal)
"""

    analysis = analyze_source(source)
    function = find_function(analysis, "generate_invoice")

    assert function is not None
    assert function.calls == [
        "calculate_subtotal",
        "round_money",
    ]


def test_analyze_async_function():
    source = """
async def fetch_order(order_id):
    return await repository.get(order_id)
"""

    analysis = analyze_source(source)
    function = find_function(analysis, "fetch_order")

    assert function is not None
    assert function.is_async is True
    assert function.parameters == ["order_id"]
    assert "repository.get" in function.calls


def test_analyze_class_and_methods():
    source = '''
class InvoiceService:
    """Invoice processing service."""

    def calculate(self, amount):
        return amount

    async def fetch(self):
        return None
'''

    analysis = analyze_source(source)

    assert len(analysis.classes) == 1

    cls = analysis.classes[0]

    assert cls.name == "InvoiceService"
    assert cls.methods == ["calculate", "fetch"]
    assert cls.docstring == "Invoice processing service."

    method = find_function(analysis, "InvoiceService.calculate")

    assert method is not None
    assert method.parameters == ["self", "amount"]


def test_analyze_nested_functions():
    source = """
def outer():
    def inner():
        return 10

    return inner()
"""

    analysis = analyze_source(source)

    outer = find_function(analysis, "outer")
    inner = find_function(analysis, "outer.inner")

    assert outer is not None
    assert inner is not None
    assert outer.calls == ["inner"]


def test_exclude_nested_function_calls():
    source = """
def outer():
    def inner():
        return hidden_call()

    return visible_call()
"""

    analysis = analyze_source(source)

    outer = find_function(analysis, "outer")
    inner = find_function(analysis, "outer.inner")

    assert outer is not None
    assert inner is not None

    assert outer.calls == ["visible_call"]
    assert inner.calls == ["hidden_call"]


def test_extract_decorated_function():
    source = """@staticmethod
def calculate():
    return 100
"""

    analysis = analyze_source(source)
    function = find_function(analysis, "calculate")

    assert function is not None
    assert function.start_line == 1
    assert function.source_code.startswith("@staticmethod")


def test_find_function_by_line():
    source = """def calculate():
    return 100
"""

    analysis = analyze_source(source)
    function = find_function_by_line(analysis, 2)

    assert function is not None
    assert function.name == "calculate"


def test_find_innermost_function_by_line():
    source = """def outer():
    def inner():
        return 10

    return inner()
"""

    analysis = analyze_source(source)
    function = find_function_by_line(analysis, 3)

    assert function is not None
    assert function.qualified_name == "outer.inner"


def test_function_not_found():
    analysis = analyze_source("value = 100")

    assert find_function(analysis, "missing") is None
    assert find_function_by_line(analysis, 1) is None


def test_invalid_python_syntax():
    with pytest.raises(SyntaxError):
        analyze_source("def broken_function(")


def test_reject_non_python_file(tmp_path):
    file_path = tmp_path / "sample.txt"
    file_path.write_text("sample content", encoding="utf-8")

    with pytest.raises(ValueError, match="Only Python"):
        analyze_file(file_path, project_root=tmp_path)


def test_reject_file_outside_project(tmp_path):
    project_root = tmp_path / "project"
    project_root.mkdir()

    outside_file = tmp_path / "outside.py"
    outside_file.write_text("value = 100", encoding="utf-8")

    with pytest.raises(ValueError, match="outside"):
        analyze_file(
            outside_file,
            project_root=project_root,
        )


def test_missing_source_file(tmp_path):
    with pytest.raises(FileNotFoundError):
        analyze_file(
            "missing.py",
            project_root=tmp_path,
        )


def test_source_is_not_executed():
    source = """
raise RuntimeError("This code must not execute")

def calculate():
    return 100
"""

    analysis = analyze_source(source)

    assert find_function(analysis, "calculate") is not None
