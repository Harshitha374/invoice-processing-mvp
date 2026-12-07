
from typing import Any


REQUIRED_CHECKS = {
    "mandatory_fields",
    "arithmetic",
    "dates",
    "duplicate",
    "extraction_reliability",
    "purchase_order",
    "tax_exemption",
}

RISK_PRIORITY = {
    "LOW": 1,
    "MEDIUM": 2,
    "HOLD": 3,
    "HIGH": 4,
}


def _normalize(value: Any) -> str:
    """Normalize status and severity values."""
    if value is None:
        return ""
    return str(value).strip().upper()


def _make_system_finding(
    check_name: str,
    explanation: str,
) -> dict:
    """Create a HOLD finding when a verification check cannot be trusted."""
    return {
        "rule_code": f"{check_name.upper()}_CHECK_ERROR",
        "category": "SYSTEM",
        "result": "ERROR",
        "severity": "HOLD",
        "explanation": explanation,
    }


def build_final_decision(
    mandatory_field_findings: Any,
    arithmetic_findings: Any,
    date_findings: Any,
    duplicate_findings: Any,
    extraction_findings: Any,
    purchase_order_findings: Any,
    tax_exemption_findings: Any,
) -> dict:
    """
    Combine all verification results into one final invoice decision.

    Risk precedence:
        HIGH > HOLD > MEDIUM > LOW

    HOLD is also reflected separately in verification_status,
    even when a HIGH finding determines the final risk level.
    """

    check_results = {
        "mandatory_fields": mandatory_field_findings,
        "arithmetic": arithmetic_findings,
        "dates": date_findings,
        "duplicate": duplicate_findings,
        "extraction_reliability": extraction_findings,
        "purchase_order": purchase_order_findings,
        "tax_exemption": tax_exemption_findings,
    }

    all_findings = []
    system_findings = []
    completed_checks = []

    # 1. Validate that every required check returned a list.
    for check_name in sorted(REQUIRED_CHECKS):
        results = check_results.get(check_name)

        if not isinstance(results, list):
            system_finding = _make_system_finding(
                check_name,
                f"The {check_name} verification did not return a valid list."
            )
            system_findings.append(system_finding)
            continue

        completed_checks.append(check_name)

        # 2. Validate individual findings.
        for finding in results:
            if not isinstance(finding, dict):
                system_finding = _make_system_finding(
                    check_name,
                    f"The {check_name} verification returned a malformed finding."
                )
                system_findings.append(system_finding)
                continue

            result = _normalize(finding.get("result"))
            severity = _normalize(finding.get("severity"))

            if result == "PASS":
                all_findings.append(finding)
                continue

            if result not in {"FAIL", "ERROR"}:
                system_finding = _make_system_finding(
                    check_name,
                    f"Unrecognized result status: {result or 'MISSING'}."
                )
                system_findings.append(system_finding)
                continue

            if severity not in {"HIGH", "MEDIUM", "HOLD"}:
                system_finding = _make_system_finding(
                    check_name,
                    f"Invalid or missing severity for finding "
                    f"{finding.get('rule_code', 'UNKNOWN')}."
                )
                system_findings.append(system_finding)
                continue

            all_findings.append(finding)

    # Include system errors in final findings.
    all_findings.extend(system_findings)

    # 3. Determine the highest risk severity.
    highest_risk = "LOW"

    for finding in all_findings:
        severity = _normalize(finding.get("severity"))

        if severity in RISK_PRIORITY:
            if RISK_PRIORITY[severity] > RISK_PRIORITY[highest_risk]:
                highest_risk = severity

    # 4. Determine whether verification completed successfully.
    verification_incomplete = any(
        _normalize(finding.get("severity")) == "HOLD"
        or _normalize(finding.get("result")) == "ERROR"
        for finding in all_findings
    )

    verification_status = (
        "INCOMPLETE" if verification_incomplete else "COMPLETE"
    )

    # 5. Produce the final decision.
    if highest_risk == "HIGH":
        decision = "HUMAN_REVIEW_REQUIRED"

    elif highest_risk == "HOLD":
        decision = "HOLD_FOR_REVIEW"

    elif highest_risk == "MEDIUM":
        decision = "HUMAN_REVIEW_REQUIRED"

    else:
        decision = "ELIGIBLE_FOR_AUTO_APPROVAL"

    # 6. Summarize findings.
    summary = {
        "total_findings": len(all_findings),
        "high": 0,
        "medium": 0,
        "hold": 0,
        "passed": 0,
        "failed": 0,
        "errors": 0,
    }

    for finding in all_findings:
        severity = _normalize(finding.get("severity"))
        result = _normalize(finding.get("result"))

        if severity in {"HIGH", "MEDIUM", "HOLD"}:
            summary[severity.lower()] += 1

        if result == "PASS":
            summary["passed"] += 1
        elif result == "FAIL":
            summary["failed"] += 1
        elif result == "ERROR":
            summary["errors"] += 1

    return {
        "risk_level": highest_risk,
        "decision": decision,
        "verification_status": verification_status,
        "verification_incomplete": verification_incomplete,
        "checks_completed": completed_checks,
        "checks_expected": sorted(REQUIRED_CHECKS),
        "findings": all_findings,
        "summary": summary,
    }
