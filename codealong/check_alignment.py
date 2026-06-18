from __future__ import annotations

import ast
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
CODEALONG = ROOT / "codealong"
MAIN_INTENT = ROOT / "qa_core" / "intent" / "classifier.py"
MAIN_RETRIEVAL = ROOT / "qa_core" / "retrieval" / "strategy.py"
POLISHED_CHAPTERS = {
    "ch05_intent_classification": {
        "required": [
            "qa_core/intent/classifier.py",
            "qa_core/intent/rules.py",
            "qa_core/intent/types.py",
            "qa_core/config/rules.py",
            "qa_core/pipeline/route.py",
            "qa_core/pipeline/steps.py",
            "qa_core/scenarios/registry.py",
            "qa_core/scenarios/boundary.py",
            "scripts/demo_intent.py",
            "tests/test_intent.py",
        ],
        "forbidden": [
            "src/app.py",
            "src/intent.py",
        ],
    },
    "ch06_retrieval_strategy": {
        "required": [
            "qa_core/intent/classifier.py",
            "qa_core/intent/question_category.py",
            "qa_core/config/rules.py",
            "qa_core/pipeline/steps.py",
            "qa_core/retrieval/strategy.py",
            "qa_core/scenarios/registry.py",
            "qa_core/scenarios/boundary.py",
            "scripts/demo_retrieval_plan.py",
            "tests/test_intent.py",
            "tests/test_retrieval_plan.py",
        ],
        "forbidden": [
            "src/app.py",
            "src/intent.py",
            "src/retrieval_plan.py",
        ],
    },
    "ch07_query_rewrite_variants": {
        "required": [
            "qa_core/intent/classifier.py",
            "qa_core/intent/question_category.py",
            "qa_core/config/rules.py",
            "qa_core/pipeline/steps.py",
            "qa_core/pipeline/rewrite.py",
            "qa_core/pipeline/query_variants.py",
            "qa_core/retrieval/strategy.py",
            "qa_core/scenarios/registry.py",
            "qa_core/scenarios/boundary.py",
            "qa_core/llm/client.py",
            "qa_core/prompts/constants.py",
            "scripts/demo_query_prepare.py",
            "tests/test_intent.py",
            "tests/test_retrieval_plan.py",
            "tests/test_query_prepare.py",
        ],
        "forbidden": [
            "src/app.py",
            "src/query_variants.py",
        ],
    },
    "ch08_milvus_hybrid_search": {
        "required": [
            "qa_core/intent/classifier.py",
            "qa_core/config/rules.py",
            "qa_core/pipeline/rewrite.py",
            "qa_core/pipeline/query_variants.py",
            "qa_core/retrieval/strategy.py",
            "qa_core/retrieval/store.py",
            "qa_core/retrieval/milvus_compat.py",
            "qa_core/retrieval/models.py",
            "qa_core/retrieval/results.py",
            "qa_core/retrieval/filters.py",
            "qa_core/retrieval/ranking.py",
            "qa_core/retrieval/factory.py",
            "qa_core/governance/data_scope.py",
            "scripts/demo_hybrid_search.py",
            "tests/test_hybrid_search.py",
        ],
        "forbidden": [
            "src/app.py",
            "src/hybrid_search.py",
        ],
    },
}


def parse_module(path: Path) -> ast.Module:
    return ast.parse(path.read_text(encoding="utf-8"), filename=str(path))


def parse_first_existing(*paths: Path) -> ast.Module:
    for path in paths:
        if path.exists():
            return parse_module(path)
    raise AssertionError(f"missing all candidate files: {[str(path) for path in paths]}")


def literal_values(module: ast.Module, name: str) -> list[str]:
    for node in module.body:
        if not isinstance(node, ast.Assign):
            continue
        if not any(isinstance(target, ast.Name) and target.id == name for target in node.targets):
            continue
        value = node.value
        if isinstance(value, ast.Subscript):
            value = value.slice
        if isinstance(value, ast.Tuple):
            return [item.value for item in value.elts if isinstance(item, ast.Constant) and isinstance(item.value, str)]
        if isinstance(value, ast.Constant) and isinstance(value.value, str):
            return [value.value]
    raise AssertionError(f"missing {name}")


def dataclass_or_class_fields(module: ast.Module, class_name: str) -> list[str]:
    for node in module.body:
        if not isinstance(node, ast.ClassDef) or node.name != class_name:
            continue
        fields: list[str] = []
        for stmt in node.body:
            if isinstance(stmt, ast.AnnAssign) and isinstance(stmt.target, ast.Name):
                fields.append(stmt.target.id)
        return fields
    raise AssertionError(f"missing class {class_name}")


def function_arg_names(module: ast.Module, function_name: str) -> list[str]:
    for node in module.body:
        if isinstance(node, ast.FunctionDef) and node.name == function_name:
            return [arg.arg for arg in node.args.args]
    raise AssertionError(f"missing function {function_name}")


def function_all_arg_names(module: ast.Module, function_name: str) -> list[str]:
    for node in module.body:
        if isinstance(node, ast.FunctionDef) and node.name == function_name:
            return [arg.arg for arg in (*node.args.args, *node.args.kwonlyargs)]
    raise AssertionError(f"missing function {function_name}")


def function_call_sequence(module: ast.Module, function_name: str) -> list[str]:
    for node in module.body:
        if not isinstance(node, ast.FunctionDef) or node.name != function_name:
            continue
        calls: list[str] = []
        for child in ast.walk(node):
            if not isinstance(child, ast.Call):
                continue
            func = child.func
            if isinstance(func, ast.Name):
                calls.append(func.id)
            elif isinstance(func, ast.Attribute):
                calls.append(func.attr)
        return calls
    raise AssertionError(f"missing function {function_name}")


def calls_named(module: ast.Module, function_name: str) -> list[ast.Call]:
    calls: list[ast.Call] = []
    for node in ast.walk(module):
        if not isinstance(node, ast.Call):
            continue
        func = node.func
        if isinstance(func, ast.Name) and func.id == function_name:
            calls.append(node)
        elif isinstance(func, ast.Attribute) and func.attr == function_name:
            calls.append(node)
    return calls


def assigned_names(module: ast.Module) -> set[str]:
    names: set[str] = set()
    for node in module.body:
        if isinstance(node, ast.Assign):
            for target in node.targets:
                if isinstance(target, ast.Name):
                    names.add(target.id)
        elif isinstance(node, ast.AnnAssign) and isinstance(node.target, ast.Name):
            names.add(node.target.id)
    return names


def class_method_call_sequence(module: ast.Module, class_name: str, method_name: str) -> list[str]:
    for node in module.body:
        if not isinstance(node, ast.ClassDef) or node.name != class_name:
            continue
        for stmt in node.body:
            if not isinstance(stmt, ast.FunctionDef) or stmt.name != method_name:
                continue
            calls: list[str] = []
            for child in ast.walk(stmt):
                if not isinstance(child, ast.Call):
                    continue
                func = child.func
                if isinstance(func, ast.Name):
                    calls.append(func.id)
                elif isinstance(func, ast.Attribute):
                    calls.append(func.attr)
            return calls
    raise AssertionError(f"missing method {class_name}.{method_name}")


def assert_subsequence(label: str, calls: list[str], expected: list[str]) -> None:
    position = 0
    for call in calls:
        if position < len(expected) and call == expected[position]:
            position += 1
    if position != len(expected):
        raise AssertionError(f"{label}: expected call order {expected!r}, got {calls!r}")


def assert_equal(label: str, actual: object, expected: object) -> None:
    if actual != expected:
        raise AssertionError(f"{label}: expected {expected!r}, got {actual!r}")


def check_chapter_layout(chapter: Path, spec: dict[str, list[str]]) -> None:
    for relative in spec["required"]:
        path = chapter / relative
        if not path.exists():
            raise AssertionError(f"{chapter.name}: missing required file {relative}")
    for relative in spec["forbidden"]:
        path = chapter / relative
        if path.exists():
            raise AssertionError(f"{chapter.name}: legacy file should be removed: {relative}")


def check_intent_alignment(chapter: Path, main_intent_module: ast.Module) -> None:
    classifier_module = parse_module(chapter / "qa_core" / "intent" / "classifier.py")
    type_module = parse_first_existing(
        chapter / "qa_core" / "intent" / "types.py",
        chapter / "qa_core" / "intent" / "classifier.py",
    )
    assert_equal(f"{chapter.name} Intent Literal", literal_values(type_module, "Intent"), literal_values(main_intent_module, "Intent"))
    assert_equal(
        f"{chapter.name} IntentResult fields",
        dataclass_or_class_fields(type_module, "IntentResult"),
        dataclass_or_class_fields(main_intent_module, "IntentResult"),
    )
    assert_equal(
        f"{chapter.name} classify_direct_intent args",
        function_arg_names(classifier_module, "classify_direct_intent"),
        ["query", "scenario"],
    )
    fields = dataclass_or_class_fields(type_module, "IntentResult")
    if "route" in fields or "matched_question" in fields:
        raise AssertionError(f"{chapter.name}: IntentResult must not contain route or matched_question")


def check_route_alignment(chapter: Path) -> None:
    steps_module = parse_module(chapter / "qa_core" / "pipeline" / "steps.py")
    route_module = parse_first_existing(
        chapter / "qa_core" / "pipeline" / "route.py",
        chapter / "qa_core" / "pipeline" / "steps.py",
    )
    assert_equal(
        f"{chapter.name} RouteName Literal",
        literal_values(route_module, "RouteName"),
        ["direct_answer", "faq_exact", "retrieval"],
    )
    assert_equal(
        f"{chapter.name} RouteDecision fields",
        dataclass_or_class_fields(route_module, "RouteDecision"),
        ["route", "answer", "intent", "reason"],
    )
    assert_equal(
        f"{chapter.name} decide_route args",
        function_arg_names(steps_module, "decide_route"),
        ["query", "scenario", "source_filter"],
    )
    for function_name in (
        "validate_source_filter",
        "should_try_faq_fast_path",
        "detect_boundary_answer",
    ):
        function_arg_names(steps_module, function_name)
    for forbidden in ("FAQ_FAST_PATH_HINTS", "FAQ_ANSWERS"):
        if forbidden in assigned_names(steps_module):
            raise AssertionError(f"{chapter.name}: {forbidden} must live in config/rules.toml, not steps.py")
    if "get_rule_config" not in function_call_sequence(steps_module, "should_try_faq_fast_path"):
        raise AssertionError(f"{chapter.name}: should_try_faq_fast_path must load rules from config/rules.toml")
    assert_subsequence(
        f"{chapter.name} decide_route call order",
        function_call_sequence(steps_module, "decide_route"),
        [
            "validate_source_filter",
            "classify_direct_intent",
            "detect_boundary_answer",
            "should_try_faq_fast_path",
            "RouteDecision",
        ],
    )


def check_retrieval_alignment(chapter: Path, main_retrieval_module: ast.Module) -> None:
    strategy_path = chapter / "qa_core" / "retrieval" / "strategy.py"
    if not strategy_path.exists():
        return
    module = parse_module(strategy_path)
    assert_equal(
        f"{chapter.name} RetrievalPlan fields",
        dataclass_or_class_fields(module, "RetrievalPlan"),
        dataclass_or_class_fields(main_retrieval_module, "RetrievalPlan"),
    )


def check_llm_query_preparation_alignment(chapter: Path) -> None:
    if chapter.name < "ch07_query_rewrite_variants":
        return
    rewrite_module = parse_module(chapter / "qa_core" / "pipeline" / "rewrite.py")
    variants_module = parse_module(chapter / "qa_core" / "pipeline" / "query_variants.py")
    rewrite_calls = function_call_sequence(rewrite_module, "rewrite_query_if_needed")
    variants_calls = function_call_sequence(variants_module, "generate_query_variants")
    if "get_chat_model" not in rewrite_calls or "invoke" not in rewrite_calls:
        raise AssertionError(f"{chapter.name}: rewrite_query_if_needed must call get_chat_model().invoke(...) like main project")
    if "get_chat_model" not in variants_calls or "with_structured_output" not in variants_calls or "invoke" not in variants_calls:
        raise AssertionError(
            f"{chapter.name}: generate_query_variants must keep rule-first + LLM structured-output fallback"
        )
    variant_args = function_all_arg_names(variants_module, "generate_query_variants")
    if "allow_short_structured" not in variant_args:
        raise AssertionError(f"{chapter.name}: generate_query_variants must expose allow_short_structured for FOLLOW_UP queries")
    variant_text = (chapter / "qa_core" / "pipeline" / "query_variants.py").read_text(encoding="utf-8")
    for required in ("allow_short_structured", "FOLLOW_UP_REWRITE_MARKERS", "get_rule_config().query_variants"):
        if required not in variant_text:
            raise AssertionError(f"{chapter.name}: query_variants.py missing follow-up variant guard fragment {required!r}")
    dataclass_or_class_fields(variants_module, "QueryVariants")
    for path in [
        *chapter.glob("scripts/*.py"),
        *chapter.rglob("qa_core/application/*.py"),
        *chapter.rglob("qa_core/pipeline/*.py"),
    ]:
        if path.name == "query_variants.py" or not path.exists():
            continue
        text = path.read_text(encoding="utf-8")
        if "generate_query_variants(" not in text:
            continue
        module = parse_module(path)
        for call in calls_named(module, "generate_query_variants"):
            keyword_names = {keyword.arg for keyword in call.keywords if keyword.arg}
            if "allow_short_structured" not in keyword_names:
                raise AssertionError(
                    f"{chapter.name}: {path.relative_to(chapter)} calls generate_query_variants without allow_short_structured"
                )


def check_hybrid_search_alignment(chapter: Path) -> None:
    if chapter.name != "ch08_milvus_hybrid_search":
        return
    store_module = parse_module(chapter / "qa_core" / "retrieval" / "store.py")
    results_module = parse_module(chapter / "qa_core" / "retrieval" / "results.py")
    filters_module = parse_module(chapter / "qa_core" / "retrieval" / "filters.py")
    ranking_module = parse_module(chapter / "qa_core" / "retrieval" / "ranking.py")
    dataclass_or_class_fields(results_module, "RetrievalHit")
    dataclass_or_class_fields(results_module, "RetrievalResult")
    function_arg_names(filters_module, "build_source_expr")
    for function_name in ("normalize_queries", "merge_hits_by_document", "sort_hits_by_score"):
        function_arg_names(ranking_module, function_name)
    for function_name in ("search", "search_many"):
        class_method_call_sequence(store_module, "MilvusHybridStore", function_name)
    search_many_calls = class_method_call_sequence(store_module, "MilvusHybridStore", "search_many")
    for expected_call in ("normalize_queries", "search", "merge_hits_by_document", "sort_hits_by_score"):
        if expected_call not in search_many_calls:
            raise AssertionError(f"{chapter.name}: search_many must call {expected_call}")


def check_no_legacy_text(chapter: Path) -> None:
    forbidden_fragments = [
        "IntentName",
        "intent=\"EMPTY_QUERY\"",
        "intent='EMPTY_QUERY'",
        "intent=\"THANKS\"",
        "intent='THANKS'",
        "class Route(",
        "matched_question",
        "intent.route",
        "result.route",
        "InMemoryHybridStore",
        "InMemoryHistoryStore",
        "InMemoryStore",
        "memory://codealong",
        "教学 fake",
        "课堂替身",
        "teaching_faq_answers",
    ]
    for path in chapter.rglob("*"):
        if path.suffix not in {".py", ".md"} or "__pycache__" in path.parts:
            continue
        text = path.read_text(encoding="utf-8")
        for fragment in forbidden_fragments:
            if fragment in text:
                raise AssertionError(f"{chapter.name}: forbidden fragment {fragment!r} in {path.relative_to(chapter)}")


def main() -> int:
    main_intent_module = parse_module(MAIN_INTENT)
    main_retrieval_module = parse_module(MAIN_RETRIEVAL)
    for chapter_name, spec in POLISHED_CHAPTERS.items():
        chapter = CODEALONG / "chapters" / chapter_name
        check_chapter_layout(chapter, spec)
        check_intent_alignment(chapter, main_intent_module)
        check_route_alignment(chapter)
        check_retrieval_alignment(chapter, main_retrieval_module)
        check_llm_query_preparation_alignment(chapter)
        check_hybrid_search_alignment(chapter)
        check_no_legacy_text(chapter)
    print("Codealong alignment checks passed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
