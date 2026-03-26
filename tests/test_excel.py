import json
import openpyxl
from openpyxl.styles import PatternFill
from pathlib import Path

YELLOW = PatternFill(start_color="FFFF00", end_color="FFFF00", fill_type="solid")
RED = PatternFill(start_color="FF2400", end_color="FF2400", fill_type="solid")

def write_or_flag(ws, cell, value, required=False):
    if value is None:
        ws[cell].fill = RED if required else YELLOW
        ws[cell] = "MISSING - REVIEW"
    else:
        ws[cell] = value

def load_json(path: str) -> dict:
    text = Path(path).read_text(encoding="utf-8")
    return json.loads(text)

def write_income_statement(wb, statement: dict):
    """Tạo 1 sheet cho 1 income statement"""
    name = statement.get("statement_name", "Unknown")
    ws = wb.create_sheet(title=f"Income - {name}")

    # Header
    ws["A1"] = "Field"
    ws["B1"] = "Value"

    # Các field chính
    ws["A2"] = "Revenue"
    ws["A3"] = "Cost of Revenue"
    ws["A4"] = "Gross Profit"
    ws["A5"] = "Total Operating Expenses"
    ws["A6"] = "Operating Income"
    ws["A7"] = "Interest Expense"
    ws["A8"] = "Income Before Tax"
    ws["A9"] = "Income Tax"
    ws["A10"] = "Net Income"

    write_or_flag(ws, "B2",  statement.get("revenue"),                  required=True)
    write_or_flag(ws, "B3",  statement.get("cost_of_revenue"))
    write_or_flag(ws, "B4",  statement.get("gross_profit"))
    write_or_flag(ws, "B5",  statement.get("total_operating_expenses"), required=True)
    write_or_flag(ws, "B6",  statement.get("operating_income"),         required=True)
    write_or_flag(ws, "B7",  statement.get("interest_expense"))
    write_or_flag(ws, "B8",  statement.get("income_before_tax"),        required=True)
    write_or_flag(ws, "B9",  statement.get("income_tax"))
    write_or_flag(ws, "B10", statement.get("net_income"),               required=True)

    # Line items
    line_items = statement.get("line_items", [])
    if line_items:
        ws["A12"] = "--- Line Items ---"
        for i, item in enumerate(line_items, start=13):
            ws[f"A{i}"] = item.get("label")
            ws[f"B{i}"] = item.get("value")

def write_balance_sheet(wb, statement: dict):
    ws = wb.create_sheet(title="Balance Sheet")

    # Header
    ws["A1"] = "Field"
    ws["B1"] = "Value"

    # Các field chính
    ws["A2"] = "Total Assets"
    ws["A3"] = "Total Liabilities"
    ws["A4"] = "Total Equity"
    write_or_flag(ws, "B2", statement.get("assets_total"),     required=True)
    write_or_flag(ws, "B3", statement.get("liabilities_total"), required=True)
    write_or_flag(ws, "B4", statement.get("equity_total"),      required=True)

    # Line items
    line_items = statement.get("line_items", [])
    if line_items:
        ws["A6"] = "--- Line Items ---"
        for i, item in enumerate(line_items, start=7):
            ws[f"A{i}"] = item.get("label")
            ws[f"B{i}"] = item.get("value")

def write_cash_flow(wb, statement: dict):
    ws = wb.create_sheet(title="Cash Flow")

    # Header
    ws["A1"] = "Field"
    ws["B1"] = "Value"

    # Các field chính
    ws["A2"] = "Net Cash from Operating Activities"
    ws["A3"] = "Net Change in Cash"
    ws["A4"] = "Ending Cash Balance"
    
    write_or_flag(ws, "B2", statement.get("net_cash_from_operating"), required=True)
    write_or_flag(ws, "B3", statement.get("net_change_in_cash"),     required=True)
    write_or_flag(ws, "B4", statement.get("ending_cash_balance"),   required=True)

    # Line items
    line_items = statement.get("line_items", [])
    if line_items:
        ws["A6"] = "--- Line Items ---"
        for i, item in enumerate(line_items, start=7):
            ws[f"A{i}"] = item.get("label")
            ws[f"B{i}"] = item.get("value")

def write_summary(wb, data: dict):
    """Sheet tóm tắt thông tin chung"""
    ws = wb.create_sheet(title="Summary", index=0)

    ws["A1"] = "Field"
    ws["B1"] = "Value"
    ws["A2"] = "Company"
    ws["A3"] = "Fiscal Year"
    ws["A4"] = "Currency"
    ws["A5"] = "Period End"

    write_or_flag(ws, "B2", data.get("entity", {}).get("company_name"), required=True)
    write_or_flag(ws, "B3", data.get("period", {}).get("fiscal_year"),  required=True)
    write_or_flag(ws, "B4", data.get("entity", {}).get("currency"))
    write_or_flag(ws, "B5", data.get("period", {}).get("end_date"))

def run_pipeline(json_path: str, output_path: str):
    # Bước 1: đọc JSON
    raw = load_json(json_path)
    data = raw.get("data", {})

    # Bước 2: tạo workbook
    wb = openpyxl.Workbook()
    wb.remove(wb.active)  # xóa sheet mặc định

    # Bước 3: sheet Summary
    write_summary(wb, data)

    # Bước 4: mỗi income statement → 1 sheet
    statements = data.get("income_statements", [])
    for stmt in statements:
        write_income_statement(wb, stmt)

    balance_sheet = data.get("balance_sheet", [])
    write_balance_sheet(wb, balance_sheet)

    cash_flow = data.get("cash_flow", [])
    write_cash_flow(wb, cash_flow)
    
    # Bước 5: lưu
    wb.save(output_path)
    print(f"Xong — {len(statements)} income statement, lưu tại {output_path}")

run_pipeline(
    r"D:\2. Rikkei\SHK\shk_uc1_pilot\shk-uc1-copilot\tests\test_input.json",
    r"D:\2. Rikkei\SHK\shk_uc1_pilot\shk-uc1-copilot\tests\test_output_v2.xlsx"
)