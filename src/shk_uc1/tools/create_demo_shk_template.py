from __future__ import annotations

from pathlib import Path
from openpyxl import Workbook
from openpyxl.workbook.defined_name import DefinedName


def _define_name(wb: Workbook, name: str, sheet: str, cell: str) -> None:
    # Creates a single-cell named range like: CompanyName -> Cover!$B$2
    dn = DefinedName(name=name, attr_text=f"'{sheet}'!${cell[0]}${cell[1:]}")
    wb.defined_names.append(dn)


def create_demo_shk_template(path: Path) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)

    wb = Workbook()

    # ---- Cover ----
    ws = wb.active
    ws.title = "Cover"
    ws["A1"] = "SHK Financial Statement Template (DEMO)"
    ws["A2"] = "Company Name"
    ws["A3"] = "Currency"
    ws["A4"] = "Period End"

    ws["B2"] = ""  # CompanyName
    ws["B3"] = ""  # Currency
    ws["B4"] = ""  # PeriodEnd

    _define_name(wb, "CompanyName", "Cover", "B2")
    _define_name(wb, "Currency", "Cover", "B3")
    _define_name(wb, "PeriodEnd", "Cover", "B4")

    # ---- Income Statement ----
    ws_is = wb.create_sheet("IncomeStatement")
    ws_is["A1"] = "Income Statement (DEMO)"
    ws_is["A3"] = "Metric"
    ws_is["B3"] = "Value"

    ws_is["A4"] = "Revenue"
    ws_is["A5"] = "Cost of Revenue"
    ws_is["A6"] = "Gross Profit"
    ws_is["A7"] = "Operating Income"
    ws_is["A8"] = "Net Income"

    # values in B-column
    ws_is["B4"] = ""
    ws_is["B5"] = ""
    ws_is["B6"] = ""
    ws_is["B7"] = ""
    ws_is["B8"] = ""

    _define_name(wb, "IS_Revenue", "IncomeStatement", "B4")
    _define_name(wb, "IS_COGS", "IncomeStatement", "B5")
    _define_name(wb, "IS_GrossProfit", "IncomeStatement", "B6")
    _define_name(wb, "IS_OperatingIncome", "IncomeStatement", "B7")
    _define_name(wb, "IS_NetIncome", "IncomeStatement", "B8")

    # ---- Balance Sheet ----
    ws_bs = wb.create_sheet("BalanceSheet")
    ws_bs["A1"] = "Balance Sheet (DEMO)"
    ws_bs["A3"] = "Metric"
    ws_bs["B3"] = "Value"

    ws_bs["A4"] = "Assets Total"
    ws_bs["A5"] = "Liabilities Total"
    ws_bs["A6"] = "Equity Total"

    ws_bs["B4"] = ""
    ws_bs["B5"] = ""
    ws_bs["B6"] = ""

    _define_name(wb, "BS_AssetsTotal", "BalanceSheet", "B4")
    _define_name(wb, "BS_LiabilitiesTotal", "BalanceSheet", "B5")
    _define_name(wb, "BS_EquityTotal", "BalanceSheet", "B6")

    wb.save(path)
    return path


if __name__ == "__main__":
    out = Path("templates/shk_template_demo.xlsx").resolve()
    create_demo_shk_template(out)
    print(f"Created demo template: {out}")