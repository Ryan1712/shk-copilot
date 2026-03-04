"""
Step 03 - Validate extracted financial statement JSON

Input:
  - ctx.extraction_result_path -> out/jobs/<job_id>/02_extract/extraction_result.json

Outputs:
  - out/jobs/<job_id>/03_validate/normalized.json
  - out/jobs/<job_id>/03_validate/validation_report.json

This step is schema-aware for the current extracted JSON shape:
  root: { prompt_version, data: {...}, warnings: [] }
  data.balance_sheet.{assets_total, liabilities_total, equity_total}
  data.retained_earnings.{beginning_balance, net_income, dividends, ending_balance}
  data.income_statements[]
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Any, Dict, List, Optional

from shk_uc1.pipeline.context import PipelineContext


class ValidationStepError(Exception):
    pass


def _dec(x: Any) -> Optional[Decimal]:
    if x is None:
        return None
    if isinstance(x, Decimal):
        return x
    if isinstance(x, (int, float)):
        try:
            return Decimal(str(x))
        except InvalidOperation:
            return None
    if isinstance(x, str):
        s = x.strip()
        if not s:
            return None
        s = s.replace(",", "")
        try:
            return Decimal(s)
        except InvalidOperation:
            return None
    return None


@dataclass
class Issue:
    severity: str  # "error" | "warning" | "info"
    code: str
    message: str
    path: str = ""


def _add(issues: List[Issue], severity: str, code: str, message: str, path: str = "") -> None:
    issues.append(Issue(severity=severity, code=code, message=message, path=path))


def _status(issues: List[Issue]) -> str:
    rank = {"info": 1, "warning": 2, "error": 3}
    m = 0
    for it in issues:
        m = max(m, rank.get(it.severity, 0))
    if m >= 3:
        return "fail"
    if m == 2:
        return "warn"
    return "pass"


def _calc_gross_profit(revenue: Decimal, cost: Decimal) -> Decimal:
    # If cost is negative, treat as negative expense (rev + cost). If positive, rev - cost.
    return revenue + cost if cost < 0 else revenue - cost

def _abs_dec(x: Any) -> Optional[Decimal]:
    d = _dec(x)
    if d is None:
        return None
    return d.copy_abs()

def _normalized_for_output(doc: Dict[str, Any]) -> Dict[str, Any]:
    out = json.loads(json.dumps(doc))
    data = out.get("data")
    if not isinstance(data, dict):
        return out
    stmts = data.get("income_statements")
    if isinstance(stmts, list):
        for st in stmts:
            if not isinstance(st, dict):
                continue
            for k in ("cost_of_revenue", "total_operating_expenses", "interest_expense", "income_tax"):
                if st.get(k) is not None:
                    d = _dec(st.get(k))
                    if d is not None:
                        st[k] = float(d.copy_abs()) if d != d.to_integral() else int(d.copy_abs())
    return out

def step_03_validate(ctx: PipelineContext, tolerance: str = "1.0") -> Dict[str, Any]:
    """
    Validate extraction_result.json and produce validation_report.json.

    Returns:
      dict report (also written to disk)
    """
    if not ctx.extraction_result_path:
        raise ValidationStepError("ctx.extraction_result_path is not set")

    in_path = Path(ctx.extraction_result_path)
    if not in_path.exists():
        raise FileNotFoundError(f"Missing extraction result: {in_path}")

    tol = Decimal(str(tolerance))

    doc = json.loads(in_path.read_text(encoding="utf-8"))
    if not isinstance(doc, dict):
        raise ValidationStepError("extraction_result.json root must be an object")

    data = doc.get("data")
    issues: List[Issue] = []
    checks: Dict[str, Any] = {}

    if not isinstance(data, dict):
        _add(issues, "error", "DATA_MISSING", "Missing or invalid 'data' object.", "data")
        data = {}

    # --- Balance sheet ---
    bs = data.get("balance_sheet")
    if isinstance(bs, dict):
        a = _dec(bs.get("assets_total"))
        l = _dec(bs.get("liabilities_total"))
        e = _dec(bs.get("equity_total"))

        if a is not None and l is not None and e is not None:
            expected = l + e
            diff = (a - expected).copy_abs()
            checks["balance_sheet.assets_total"] = str(a)
            checks["balance_sheet.liabilities_plus_equity"] = str(expected)
            checks["balance_sheet.abs_diff"] = str(diff)
            if diff > tol:
                _add(
                    issues,
                    "error",
                    "BS_NOT_BALANCED",
                    f"Balance sheet not balanced: assets={a} vs liabilities+equity={expected} (diff={diff})",
                    "data.balance_sheet",
                )
            else:
                checks["balance_sheet.balanced"] = True
        else:
            _add(
                issues,
                "info",
                "BS_TOTALS_MISSING",
                "Missing one of assets_total/liabilities_total/equity_total; cannot check balance.",
                "data.balance_sheet",
            )
    else:
        _add(issues, "info", "BS_MISSING", "balance_sheet missing; skipping.", "data.balance_sheet")

    # --- Retained earnings ---
    re = data.get("retained_earnings")
    if isinstance(re, dict):
        beg = _dec(re.get("beginning_balance"))
        ni = _dec(re.get("net_income"))
        div = _dec(re.get("dividends"))
        end = _dec(re.get("ending_balance"))

        if beg is not None and ni is not None and div is not None and end is not None:
            expected = beg + ni + div
            diff = (end - expected).copy_abs()
            checks["retained_earnings.expected_end"] = str(expected)
            checks["retained_earnings.reported_end"] = str(end)
            checks["retained_earnings.abs_diff"] = str(diff)
            if diff > tol:
                _add(
                    issues,
                    "error",
                    "RE_NOT_RECONCILED",
                    f"Retained earnings not reconciled: expected_end={expected} vs reported_end={end} (diff={diff})",
                    "data.retained_earnings",
                )
            else:
                checks["retained_earnings.reconciled"] = True
        else:
            _add(
                issues,
                "info",
                "RE_TOTALS_MISSING",
                "Missing one of beginning_balance/net_income/dividends/ending_balance; cannot reconcile.",
                "data.retained_earnings",
            )
    else:
        _add(issues, "info", "RE_MISSING", "retained_earnings missing; skipping.", "data.retained_earnings")

    # --- Income statements ---
    stmts = data.get("income_statements")
    if isinstance(stmts, list) and all(isinstance(x, dict) for x in stmts):
        for i, st in enumerate(stmts):
            name = st.get("statement_name") or f"#{i}"
            base_path = f"data.income_statements[{i}]"

            rev = _dec(st.get("revenue"))
            cost = _abs_dec(st.get("cost_of_revenue"))
            gp = _dec(st.get("gross_profit"))
            opex = _abs_dec(st.get("total_operating_expenses"))
            opinc = _dec(st.get("operating_income"))
            interest = _abs_dec(st.get("interest_expense"))
            pretax = _dec(st.get("income_before_tax"))
            tax = _abs_dec(st.get("income_tax"))
            ni = _dec(st.get("net_income"))

            if cost is not None and cost < 0:
                _add(
                    issues,
                    "info",
                    "IS_COST_NEGATIVE",
                    f"[{name}] cost_of_revenue is negative ({cost}); interpreting as negative expense (rev + cost).",
                    f"{base_path}.cost_of_revenue",
                )

            # gross_profit if possible
            if rev is not None and cost is not None and gp is not None:
                expected_gp = _calc_gross_profit(rev, cost)
                diff = (gp - expected_gp).copy_abs()
                checks[f"income[{i}].gross_profit_expected"] = str(expected_gp)
                checks[f"income[{i}].gross_profit_reported"] = str(gp)
                checks[f"income[{i}].gross_profit_abs_diff"] = str(diff)
                if diff > tol:
                    _add(
                        issues,
                        "warning",
                        "IS_GROSS_PROFIT_MISMATCH",
                        f"[{name}] gross_profit mismatch: expected={expected_gp}, reported={gp}, diff={diff}",
                        f"{base_path}.gross_profit",
                    )
            elif gp is None and rev is not None and cost is not None:
                expected_gp = _calc_gross_profit(rev, cost)
                _add(
                    issues,
                    "info",
                    "IS_GROSS_PROFIT_MISSING",
                    f"[{name}] gross_profit missing; expected gross_profit={expected_gp}",
                    f"{base_path}.gross_profit",
                )

            # operating_income
            if gp is not None and opex is not None and opinc is not None:
                expected_op = gp - opex
                diff = (opinc - expected_op).copy_abs()
                checks[f"income[{i}].operating_income_expected"] = str(expected_op)
                checks[f"income[{i}].operating_income_reported"] = str(opinc)
                checks[f"income[{i}].operating_income_abs_diff"] = str(diff)
                if diff > tol:
                    _add(
                        issues,
                        "warning",
                        "IS_OPERATING_INCOME_MISMATCH",
                        f"[{name}] operating_income mismatch: expected={expected_op}, reported={opinc}, diff={diff}",
                        f"{base_path}.operating_income",
                    )

            # pretax
            if opinc is not None and interest is not None and pretax is not None:
                expected_pre = opinc - interest
                diff = (pretax - expected_pre).copy_abs()
                checks[f"income[{i}].pretax_expected"] = str(expected_pre)
                checks[f"income[{i}].pretax_reported"] = str(pretax)
                checks[f"income[{i}].pretax_abs_diff"] = str(diff)
                if diff > tol:
                    _add(
                        issues,
                        "warning",
                        "IS_PRETAX_MISMATCH",
                        f"[{name}] income_before_tax mismatch: expected={expected_pre}, reported={pretax}, diff={diff}",
                        f"{base_path}.income_before_tax",
                    )

            # net income
            if pretax is not None and tax is not None and ni is not None:
                expected_ni = pretax - tax
                diff = (ni - expected_ni).copy_abs()
                checks[f"income[{i}].net_income_expected"] = str(expected_ni)
                checks[f"income[{i}].net_income_reported"] = str(ni)
                checks[f"income[{i}].net_income_abs_diff"] = str(diff)
                if diff > tol:
                    _add(
                        issues,
                        "warning",
                        "IS_NET_INCOME_MISMATCH",
                        f"[{name}] net_income mismatch: expected={expected_ni}, reported={ni}, diff={diff}",
                        f"{base_path}.net_income",
                    )
    else:
        _add(issues, "info", "IS_MISSING", "income_statements missing or invalid; skipping.", "data.income_statements")

    # --- Confidence ---
    conf = data.get("confidence")
    if isinstance(conf, dict) and "overall" in conf:
        try:
            v = float(conf["overall"])
            checks["confidence.overall"] = v
            if v < 0.6:
                _add(issues, "warning", "LOW_CONFIDENCE", f"Overall confidence low: {v}", "data.confidence.overall")
        except Exception:
            _add(issues, "info", "CONFIDENCE_BAD_TYPE", f"confidence.overall not numeric: {conf.get('overall')}", "data.confidence.overall")

    # --- Write outputs ---
    out_dir = Path(ctx.job_dir) / "03_validate"
    out_dir.mkdir(parents=True, exist_ok=True)

    normalized_path = out_dir / "normalized.json"
    report_path = out_dir / "validation_report.json"

    normalized_doc = _normalized_for_output(doc)
    normalized_path.write_text(json.dumps(normalized_doc, ensure_ascii=False, indent=2), encoding="utf-8")

    report = {
        "status": _status(issues),  # pass | warn | fail
        "issue_summary": {
            "errors": sum(1 for i in issues if i.severity == "error"),
            "warnings": sum(1 for i in issues if i.severity == "warning"),
            "info": sum(1 for i in issues if i.severity == "info"),
        },
        "issues": [i.__dict__ for i in issues],
        "checks": checks,
        "tolerance": str(tol),
        "inputs": {
            "extraction_result_json": str(in_path),
        },
        "outputs": {
            "normalized_json": str(normalized_path),
            "validation_report_json": str(report_path),
        },
    }

    report_path.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")

    # Attach to ctx
    ctx.validation_report = report
    ctx.step_artifacts["validation_report_written"] = True
    ctx.step_artifacts["normalized_written"] = True

    return report