import csv
from io import BytesIO, StringIO
from pathlib import Path

import pandas as pd
from openpyxl.styles import Font, PatternFill
from openpyxl.utils import get_column_letter

from .models import COLUMNS

BUILTIN = Path(__file__).resolve().parents[1] / "data" / "wells.csv"
SHEETS = ["Исходные данные", "Расчётные значения по режимам",
          "Коэффициенты A и B", "Статистические показатели"]


def read_data(content: bytes, filename: str) -> pd.DataFrame:
    stream = BytesIO(content)
    options = dict(dtype=str, keep_default_na=False)
    if filename.lower().endswith(".xlsx"):
        df = pd.read_excel(stream, engine="openpyxl", **options)
    else:
        text = content.decode("utf-8-sig")
        try:
            dialect = csv.Sniffer().sniff(text.partition("\n")[0], delimiters=",;\t")
            rows = csv.reader(StringIO(text), dialect, strict=True)
            header = next(rows)
            for row in rows:
                if len(row) != len(header):
                    raise ValueError(f"Строка {rows.line_num}: неверное число полей.")
        except csv.Error as exc:
            raise ValueError("Проверьте разделители и кавычки CSV.") from exc
        df = pd.read_csv(StringIO(text), sep=dialect.delimiter, **options)
    missing = set(COLUMNS) - set(df)
    if missing:
        raise ValueError("Нет столбцов: " + ", ".join(sorted(missing)))
    return df[COLUMNS]


def builtin():
    return read_data(BUILTIN.read_bytes(), BUILTIN.name)


def summary(results):
    return pd.DataFrame([{"Скважина": r.name, "Тип": r.kind, "Режимов": len(r.modes),
                          "A": r.a, "B": r.b, "SSE": r.sse, "RMSE": r.rmse,
                          "R²": r.r2} for r in results])


def workbook(results, pressure="", flow=""):
    modes = pd.concat([r.modes for r in results])
    stats = summary(results)
    coef = stats[["Скважина", "Тип", "A", "B"]].copy()
    coef["Ед. P"], coef["Ед. Q"] = pressure, flow
    frames = [modes[COLUMNS], modes, coef, stats.drop(columns=["A", "B"])]
    output = BytesIO()
    with pd.ExcelWriter(output, engine="openpyxl") as writer:
        for name, frame in zip(SHEETS, frames):
            frame.to_excel(writer, sheet_name=name, index=False)
            sheet = writer.sheets[name]
            sheet.freeze_panes = "B2"
            sheet.auto_filter.ref = sheet.dimensions
            for i, column in enumerate(sheet.columns, 1):
                sheet.column_dimensions[get_column_letter(i)].width = 21
                column[0].font = Font(bold=True, color="FFFFFF")
                column[0].fill = PatternFill("solid", fgColor="204B83")
                for cell in column[1:]:
                    if isinstance(cell.value, str):
                        cell.data_type = "s"
    return output.getvalue()
