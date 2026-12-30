from typing import Any

from app.agents.shared.rule_engine import (
    REQUIREMENT_CLASSIFICATION_RULES,
    evaluate_rules,
)
from app.agents.understanding.state import UnderstandingState


async def requirement_classify(state: UnderstandingState) -> dict[str, Any]:
    errors: list[str] = list(state.get("errors", []))
    requirements = state.get("requirements", [])
    classified: list[dict[str, Any]] = []

    for req in requirements:
        try:
            data = {"text": req.get("text", "") + " " + req.get("description", "")}
            results = evaluate_rules(REQUIREMENT_CLASSIFICATION_RULES, data)
            matched = [r for r in results if r.passed]

            if matched:
                best = max(matched, key=lambda r: len(r.matched_value) if isinstance(r.matched_value, list) else 1)
                rule = next(r for r in REQUIREMENT_CLASSIFICATION_RULES if r.name == best.rule_name)
                category = rule.category
            else:
                category = "TCDG_Khac"

            classified.append({
                **req,
                "category": category,
                "classification_details": [
                    {"rule": r.rule_name, "passed": r.passed, "details": r.details}
                    for r in results
                ],
            })
        except Exception as e:
            errors.append(f"requirement_classify: Lỗi phân loại: {e}")
            classified.append({**req, "category": "TCDG_Khac", "classification_details": []})

    return {"classified_requirements": classified, "errors": errors}
