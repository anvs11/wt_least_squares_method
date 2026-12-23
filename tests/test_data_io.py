from io import BytesIO

import openpyxl
import pytest

from src.calculations import analyze
from src.data_io import SHEETS, builtin, read_data, workbook


def test_roundtrip():
    results = analyze(builtin())
    blob = workbook(list(results.values()), "P", "Q")
    book = openpyxl.load_workbook(BytesIO(blob))
    assert book.sheetnames == SHEETS
    assert [s.max_row for s in book] == [51, 51, 11, 11]
    assert book.worksheets[2]["C2"].value == pytest.approx(results["A"].a)
    assert book.worksheets[3]["F2"].value == pytest.approx(results["A"].r2)
    assert analyze(read_data(blob, "test.xlsx"))["J"].b == pytest.approx(results["J"].b)


def test_csv():
    csv = builtin().to_csv(index=False, sep=";").replace("149.7", "149,7")
    assert analyze(read_data(csv.encode("utf-8-sig"), "x.csv"))["A"].a == pytest.approx(.51599856)
    with pytest.raises(ValueError):
        read_data(b"x,y\n1,2", "bad.csv")
