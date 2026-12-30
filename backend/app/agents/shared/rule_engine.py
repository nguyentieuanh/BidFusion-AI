import re
from dataclasses import dataclass
from enum import Enum
from typing import Any


class RuleType(str, Enum):
    KEYWORD_MATCH = "keyword_match"
    RANGE_CHECK = "range_check"
    THRESHOLD_CHECK = "threshold_check"
    REGEX_MATCH = "regex_match"
    CONTAINS_ALL = "contains_all"
    CONTAINS_ANY = "contains_any"
    FIELD_PRESENT = "field_present"


@dataclass
class Rule:
    name: str
    rule_type: RuleType
    field: str
    params: dict[str, Any]
    category: str = ""
    description: str = ""


@dataclass
class RuleResult:
    rule_name: str
    passed: bool
    details: str
    matched_value: Any = None


def evaluate_rule(rule: Rule, data: dict[str, Any]) -> RuleResult:
    value = data.get(rule.field)
    if value is None:
        return RuleResult(
            rule_name=rule.name,
            passed=False,
            details=f"Trường '{rule.field}' không tồn tại trong dữ liệu",
        )

    match rule.rule_type:
        case RuleType.KEYWORD_MATCH:
            keywords: list[str] = rule.params.get("keywords", [])
            text = str(value).lower()
            found = [kw for kw in keywords if kw.lower() in text]
            return RuleResult(
                rule_name=rule.name,
                passed=len(found) > 0,
                details=f"Từ khóa tìm thấy: {found}" if found else "Không tìm thấy từ khóa nào",
                matched_value=found,
            )

        case RuleType.RANGE_CHECK:
            min_val = rule.params.get("min")
            max_val = rule.params.get("max")
            numeric = float(value)
            in_range = (min_val is None or numeric >= min_val) and (max_val is None or numeric <= max_val)
            return RuleResult(
                rule_name=rule.name,
                passed=in_range,
                details=f"Giá trị {numeric} {'nằm trong' if in_range else 'ngoài'} khoảng [{min_val}, {max_val}]",
                matched_value=numeric,
            )

        case RuleType.THRESHOLD_CHECK:
            threshold = rule.params.get("threshold", 0)
            op = rule.params.get("operator", ">=")
            numeric = float(value)
            ops = {">=": numeric >= threshold, "<=": numeric <= threshold, ">": numeric > threshold, "<": numeric < threshold, "==": numeric == threshold}
            passed = ops.get(op, False)
            return RuleResult(
                rule_name=rule.name,
                passed=passed,
                details=f"Giá trị {numeric} {op} {threshold}: {'đạt' if passed else 'không đạt'}",
                matched_value=numeric,
            )

        case RuleType.REGEX_MATCH:
            pattern = rule.params.get("pattern", "")
            match = re.search(pattern, str(value))
            return RuleResult(
                rule_name=rule.name,
                passed=match is not None,
                details=f"Regex {'khớp' if match else 'không khớp'}: {pattern}",
                matched_value=match.group() if match else None,
            )

        case RuleType.CONTAINS_ALL:
            required: list[str] = rule.params.get("items", [])
            text = str(value).lower()
            missing = [item for item in required if item.lower() not in text]
            return RuleResult(
                rule_name=rule.name,
                passed=len(missing) == 0,
                details=f"Thiếu: {missing}" if missing else "Đầy đủ tất cả mục",
                matched_value=missing,
            )

        case RuleType.CONTAINS_ANY:
            items: list[str] = rule.params.get("items", [])
            text = str(value).lower()
            found_items = [item for item in items if item.lower() in text]
            return RuleResult(
                rule_name=rule.name,
                passed=len(found_items) > 0,
                details=f"Tìm thấy: {found_items}" if found_items else "Không tìm thấy mục nào",
                matched_value=found_items,
            )

        case RuleType.FIELD_PRESENT:
            return RuleResult(
                rule_name=rule.name,
                passed=True,
                details=f"Trường '{rule.field}' tồn tại",
                matched_value=value,
            )

    return RuleResult(rule_name=rule.name, passed=False, details="Loại rule không hợp lệ")


def evaluate_rules(rules: list[Rule], data: dict[str, Any]) -> list[RuleResult]:
    return [evaluate_rule(rule, data) for rule in rules]


REQUIREMENT_CLASSIFICATION_RULES: list[Rule] = [
    Rule(
        name="technical_spec",
        rule_type=RuleType.KEYWORD_MATCH,
        field="text",
        params={"keywords": ["thông số kỹ thuật", "cấu hình", "tính năng", "đặc tính kỹ thuật", "yêu cầu kỹ thuật"]},
        category="TCDG_KyThuat",
        description="Yêu cầu về thông số kỹ thuật",
    ),
    Rule(
        name="experience_requirement",
        rule_type=RuleType.KEYWORD_MATCH,
        field="text",
        params={"keywords": ["kinh nghiệm", "năm kinh nghiệm", "dự án tương tự", "hợp đồng tương tự"]},
        category="TCDG_KinhNghiem",
        description="Yêu cầu về kinh nghiệm",
    ),
    Rule(
        name="financial_requirement",
        rule_type=RuleType.KEYWORD_MATCH,
        field="text",
        params={"keywords": ["tài chính", "doanh thu", "vốn", "bảo lãnh", "ngân hàng", "báo cáo tài chính"]},
        category="TCDG_TaiChinh",
        description="Yêu cầu về năng lực tài chính",
    ),
    Rule(
        name="personnel_requirement",
        rule_type=RuleType.KEYWORD_MATCH,
        field="text",
        params={"keywords": ["nhân sự", "chuyên gia", "kỹ sư", "bằng cấp", "chứng chỉ", "trình độ"]},
        category="TCDG_NhanSu",
        description="Yêu cầu về nhân sự chủ chốt",
    ),
    Rule(
        name="legal_requirement",
        rule_type=RuleType.KEYWORD_MATCH,
        field="text",
        params={"keywords": ["pháp lý", "giấy phép", "đăng ký kinh doanh", "giấy chứng nhận", "ISO"]},
        category="TCDG_PhapLy",
        description="Yêu cầu về năng lực pháp lý",
    ),
    Rule(
        name="schedule_requirement",
        rule_type=RuleType.KEYWORD_MATCH,
        field="text",
        params={"keywords": ["tiến độ", "thời gian", "thời hạn", "ngày hoàn thành", "lịch trình"]},
        category="TCDG_TienDo",
        description="Yêu cầu về tiến độ thực hiện",
    ),
    Rule(
        name="methodology_requirement",
        rule_type=RuleType.KEYWORD_MATCH,
        field="text",
        params={"keywords": ["giải pháp", "phương pháp", "quy trình", "biện pháp thi công", "phương án"]},
        category="TCDG_GiaiPhap",
        description="Yêu cầu về giải pháp kỹ thuật",
    ),
]
