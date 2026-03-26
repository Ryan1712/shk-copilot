# src/shk_uc1/pipeline/steps/step_04_write_excel.py

from __future__ import annotations
from pathlib import Path
import json
from typing import Any, Dict, List

from openpyxl import Workbook
from openpyxl.utils import get_column_letter


def _read_json(path: Path) -> Dict[str, Any]:
    with path.open("r", encoding="utf-8") as f:
        return json.load(f)


def _autosize_columns(ws, max_width: int = 60) -> None:
    widths: Dict[int, int] = {}
    for row in ws.iter_rows():
        for cell in row:
            if cell.value is None:
                continue
            s = str(cell.value)
            col = cell.column
            widths[col] = max(widths.get(col, 0), len(s))
    for col, w in widths.items():
        ws.column_dimensions[get_column_letter(col)].width = min(max(10, w + 2), max_width)


def step_04_write_excel(ctx, settings=None) -> Path:
    """
    Reads:
      <job_dir>/03_validate/normalized.json
      <job_dir>/03_validate/validation_report.json
    Writes:
      <job_dir>/04_excel/draft.xlsx
    Returns:
      Path to draft.xlsx
    """
    job_dir: Path = ctx.job_dir

    normalized_path = job_dir / "03_validate" / "normalized.json"
    validation_path = job_dir / "03_validate" / "validation_report.json"
    output_dir = job_dir / "04_excel"
    output_path = output_dir / "draft.xlsx"

    normalized = _read_json(normalized_path)
    validation = _read_json(validation_path)

    output_dir.mkdir(parents=True, exist_ok=True)

    wb = Workbook()

    # --- Summary ---
    ws = wb.active
    ws.title = "Summary"
    data = normalized.get("data", {})
    period = data.get("period", {})
    entity = data.get("entity", {})
    bs = data.get("balance_sheet", {})
    sp = data.get("statements_present", {})

    status = validation.get("status", "")
    issue_summary = validation.get("issue_summary", {})

    ws.append(("Field", "Value"))
    rows = [
        ("Company", entity.get("company_name")),
        ("Currency", entity.get("currency")),
        ("Doc Type", data.get("doc_type")),
        ("Fiscal Year", period.get("fiscal_year")),
        ("Period Type", period.get("period_type")),
        ("Start Date", period.get("start_date")),
        ("End Date", period.get("end_date")),
        ("", ""),
        ("Validation Status", status),
        ("Errors", issue_summary.get("errors", 0)),
        ("Warnings", issue_summary.get("warnings", 0)),
        ("Info", issue_summary.get("info", 0)),
        ("", ""),
        ("Assets Total", bs.get("assets_total")),
        ("Liabilities Total", bs.get("liabilities_total")),
        ("Equity Total", bs.get("equity_total")),
        ("", ""),
        ("Statements Present", ""),
        ("Income Statement", sp.get("income_statement")),
        ("Balance Sheet", sp.get("balance_sheet")),
        ("Cash Flow", sp.get("cash_flow")),
        ("Equity Changes", sp.get("equity_changes")),
        ("Notes", sp.get("notes")),
        ("Retained Earnings", sp.get("retained_earnings")),
    ]
    for r in rows:
        ws.append(r)
    ws.freeze_panes = "A2"
    _autosize_columns(ws)

    # --- Income Statements ---
    income_statements: List[Dict[str, Any]] = (data.get("income_statements") or [])
    ws_inc = wb.create_sheet("Income_Statements")
    headers = [
        "statement_name", "revenue", "cost_of_revenue", "gross_profit",
        "total_operating_expenses", "operating_income", "interest_expense",
        "income_before_tax", "income_tax", "net_income"
    ]
    ws_inc.append(headers)
    for s in income_statements:
        ws_inc.append([
            s.get("statement_name"),
            s.get("revenue"),
            s.get("cost_of_revenue"),
            s.get("gross_profit"),
            s.get("total_operating_expenses"),
            s.get("operating_income"),
            s.get("interest_expense"),
            s.get("income_before_tax"),
            s.get("income_tax"),
            s.get("net_income"),
        ])
    ws_inc.freeze_panes = "A2"
    _autosize_columns(ws_inc)

    ws_li = wb.create_sheet("Income_LineItems")
    ws_li.append(["statement_name", "label", "value"])
    for s in income_statements:
        name = s.get("statement_name")
        for li in (s.get("line_items") or []):
            ws_li.append([name, li.get("label"), li.get("value")])
    ws_li.freeze_panes = "A2"
    _autosize_columns(ws_li)

    # --- Balance Sheet ---
    ws_bs = wb.create_sheet("Balance_Sheet")
    ws_bs.append(["label", "value"])
    for li in (bs.get("line_items") or []):
        ws_bs.append([li.get("label"), li.get("value")])
    ws_bs.append(["", ""])
    ws_bs.append(["assets_total", bs.get("assets_total")])
    ws_bs.append(["liabilities_total", bs.get("liabilities_total")])
    ws_bs.append(["equity_total", bs.get("equity_total")])
    ws_bs.freeze_panes = "A2"
    _autosize_columns(ws_bs)

    # --- Retained Earnings ---
    re = data.get("retained_earnings", {}) or {}
    ws_re = wb.create_sheet("Retained_Earnings")
    ws_re.append(["field", "value"])
    ws_re.append(["beginning_balance", re.get("beginning_balance")])
    ws_re.append(["net_income", re.get("net_income")])
    ws_re.append(["dividends", re.get("dividends")])
    ws_re.append(["ending_balance", re.get("ending_balance")])
    ws_re.freeze_panes = "A2"
    _autosize_columns(ws_re)

    # --- Validation Issues ---
    ws_vi = wb.create_sheet("Validation_Issues")
    ws_vi.append(["severity", "code", "message", "path"])
    for issue in (validation.get("issues") or []):
        ws_vi.append([
            issue.get("severity"),
            issue.get("code"),
            issue.get("message"),
            issue.get("path"),
        ])
    ws_vi.freeze_panes = "A2"
    _autosize_columns(ws_vi)

    wb.save(output_path)
    ctx.step_artifacts["draft_excel_path"] = str(output_path)
    return output_path