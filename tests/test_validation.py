import pytest

from src.data_io import builtin
from src.validation import validate


@pytest.mark.parametrize("field,value", [
    ("Q", "0"), ("Q", "-1"), ("Q", "inf"), ("Q", "abc"), ("Pпл", None),
    ("Pзаб", ""), ("Pпл", "-1"), ("Pзаб", "0"), ("Pзаб", "150"),
    ("Режим", "1.5"), ("Режим", "2"), ("Тип", "Нагнетательная"),
    ("Тип", "другое"), ("Скважина", " ")])
def test_bad_row(field, value):
    df = builtin()
    df.loc[0, field] = value
    with pytest.raises(ValueError):
        validate(df)


def test_bad_groups():
    df = builtin()
    for bad in [df.head(0), df.head(1), df.assign(Q="1"), df.drop(columns="Q"),
                df.tail(5).assign(Pзаб="50")]:
        with pytest.raises(ValueError):
            validate(bad)
