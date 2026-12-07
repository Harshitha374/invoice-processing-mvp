
from app.decision_engine import build_final_decision


def make_finding(result, severity=None, rule_code="TEST_RULE"):
    return {
        "rule_code": rule_code,
        "category": "TEST",
        "result": result,
        "severity": severity,
        "explanation": "Test finding",
    }


def run_decision(
    mandatory=None,
    arithmetic=None,
    dates=None,
    duplicate=None,
    extraction=None,
    purchase_order=None,
    tax_exemption=None,
):
    return build_final_decision(
        mandatory_field_findings=[] if mandatory is None else mandatory,
        arithmetic_findings=[] if arithmetic is None else arithmetic,
        date_findings=[] if dates is None else dates,
        duplicate_findings=[] if duplicate is None else duplicate,
        extraction_findings=[] if extraction is None else extraction,
        purchase_order_findings=[] if purchase_order is None else purchase_order,
        tax_exemption_findings=[] if tax_exemption is None else tax_exemption,
    )


def test_all_checks_pass_results_in_low_risk():
    result = run_decision(
        arithmetic=[make_finding("PASS")],
        dates=[make_finding("PASS")],
        duplicate=[make_finding("PASS")],
    )

    assert result["risk_level"] == "LOW"
    assert result["decision"] == "ELIGIBLE_FOR_AUTO_APPROVAL"
    assert result["verification_status"] == "COMPLETE"
    assert result["verification_incomplete"] is False


def test_medium_finding_requires_human_review():
    result = run_decision(
        arithmetic=[
            make_finding("FAIL", "MEDIUM", "ARITHMETIC_MISMATCH")
        ]
    )

    assert result["risk_level"] == "MEDIUM"
    assert result["decision"] == "HUMAN_REVIEW_REQUIRED"


def test_high_finding_requires_human_review():
    result = run_decision(
        mandatory=[
            make_finding("FAIL", "HIGH", "MISSING_VENDOR")
        ]
    )

    assert result["risk_level"] == "HIGH"
    assert result["decision"] == "HUMAN_REVIEW_REQUIRED"


def test_hold_without_high_or_medium_results_in_hold():
    result = run_decision(
        arithmetic=[
            make_finding("ERROR", "HOLD", "ARITHMETIC_CHECK_ERROR")
        ]
    )

    assert result["risk_level"] == "HOLD"
    assert result["decision"] == "HOLD_FOR_REVIEW"
    assert result["verification_incomplete"] is True
    assert result["verification_status"] == "INCOMPLETE"


def test_high_finding_is_not_downgraded_by_verification_error():
    result = run_decision(
        mandatory=[
            make_finding("FAIL", "HIGH", "MISSING_VENDOR")
        ],
        arithmetic=[
            make_finding("ERROR", "HOLD", "ARITHMETIC_CHECK_ERROR")
        ],
    )

    assert result["risk_level"] == "HIGH"
    assert result["decision"] == "HUMAN_REVIEW_REQUIRED"
    assert result["verification_incomplete"] is True
    assert result["verification_status"] == "INCOMPLETE"

    rule_codes = [
        finding["rule_code"]
        for finding in result["findings"]
    ]

    assert "MISSING_VENDOR" in rule_codes
    assert "ARITHMETIC_CHECK_ERROR" in rule_codes



def test_missing_verification_check_does_not_allow_approval():
    result = build_final_decision(
        mandatory_field_findings=[],
        arithmetic_findings=[],
        date_findings=[],
        duplicate_findings=[],
        extraction_findings=[],
        purchase_order_findings=[],
        tax_exemption_findings=None,
    )

    assert result["risk_level"] == "HOLD"
    assert result["decision"] == "HOLD_FOR_REVIEW"
    assert result["verification_incomplete"] is True
    assert result["verification_status"] == "INCOMPLETE"

