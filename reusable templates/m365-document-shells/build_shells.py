"""Generate neutral Office shells using the existing Word writer and M365 workbook dependency."""

from __future__ import annotations

import argparse
import csv
import importlib.util
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
WORD_WRITER = HERE.parents[1] / ".github" / "skills" / "copilot-agent-challenge-builder" / "scripts" / "mdword.py"


def build(output: Path) -> None:
    """Create a new document/workbook folder; never overwrite existing work or build a delivery pack."""
    from openpyxl import Workbook
    from openpyxl.comments import Comment
    from openpyxl.styles import Font
    from openpyxl.worksheet.table import Table, TableStyleInfo

    spec = importlib.util.spec_from_file_location("fbc_canonical_mdword", WORD_WRITER)
    if spec is None or spec.loader is None:
        raise ValueError(f"Canonical Word writer is unavailable: {WORD_WRITER}")
    writer = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(writer)
    brief = (HERE / "business-brief.template.md").read_text(encoding="utf-8")
    with (HERE / "work-items.template.csv").open(newline="", encoding="utf-8-sig") as source:
        records = list(csv.reader(source))
    if not records or records[0] != ["Work item ID", "Status", "Quantity"]:
        raise ValueError("Adapt the workbook adapter when changing the template's three-column schema.")

    workbook = Workbook()
    sheet = workbook.active
    sheet.title = "Work items"
    sheet.append(records[0])
    for number, row in enumerate(records[1:], 2):
        if len(row) != 3 or not row[0] or not row[1]:
            raise ValueError(f"Invalid work-item template row {number}.")
        sheet.append([row[0], row[1], int(row[2])])
        for column in (1, 2):
            sheet.cell(number, column).data_type = "s"
    for cell in sheet[1]:
        cell.font = Font(bold=True)
    for column, width in (("A", 24), ("B", 28), ("C", 16)):
        sheet.column_dimensions[column].width = width
    sheet.freeze_panes = "A2"
    sheet["A1"].comment = Comment("Keep the supplied ID as text, including leading zeroes.", "FBC Builder")
    sheet["B1"].comment = Comment("State the current business status in clear language.", "FBC Builder")
    sheet["C1"].comment = Comment("Whole-number quantity from the source; do not infer missing values.", "FBC Builder")
    if len(records) > 1:
        table = Table(displayName="WorkItems", ref=f"A1:C{len(records)}")
        table.tableStyleInfo = TableStyleInfo(name="TableStyleMedium2", showRowStripes=True)
        sheet.add_table(table)
    dictionary = workbook.create_sheet("Data dictionary")
    dictionary.append(["Column", "Meaning", "Type"])
    dictionary.append(["Work item ID", "Stable identifier supplied by the source", "Text"])
    dictionary.append(["Status", "Current business status", "Text"])
    dictionary.append(["Quantity", "Count of units supplied by the source", "Whole number"])
    dictionary.column_dimensions["A"].width = 24
    dictionary.column_dimensions["B"].width = 55
    dictionary.column_dimensions["C"].width = 20
    output.mkdir()
    workbook.save(output / "work-items.xlsx")
    writer.write_docx(brief, output / "business-brief.docx", draft_note="Template only: adapt and review before use.")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True, help="New folder inside an existing parent directory.")
    args = parser.parse_args()
    try:
        build(args.output)
    except (OSError, ValueError, ModuleNotFoundError) as error:
        print(f"Office shell generation failed: {error}", file=sys.stderr)
        return 1
    print(f"Created document and workbook shells in {args.output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
