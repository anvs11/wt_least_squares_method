import numpy as np
import pandas as pd

from .models import COLUMNS, TYPES


def validate(data: pd.DataFrame) -> pd.DataFrame:
    missing = set(COLUMNS) - set(data)
    if missing:
        raise ValueError("Нет столбцов: " + ", ".join(sorted(missing)))
    if data.empty:
        raise ValueError("Добавьте режимы исследования.")
    df = data[COLUMNS].copy().reset_index(drop=True)

    def check(mask, message):
        if mask.any():
            rows = ", ".join(map(str, np.flatnonzero(mask) + 1))
            raise ValueError(f"{message} Строки данных: {rows}.")

    check(df.isna().any(axis=1), "Заполните все поля.")
    df["Скважина"] = df["Скважина"].astype(str)
    check(df["Скважина"].str.strip() == "", "Укажите скважину.")
    check(~df["Тип"].isin(TYPES), "Выберите тип скважины.")
    for col in COLUMNS[2:]:
        values = pd.to_numeric(df[col].astype(str).str.replace(",", ".", regex=False),
                               errors="coerce").astype(float)
        check(~np.isfinite(values), f"{col} — требуется число.")
        check(values <= 0, f"{col} должно быть больше нуля.")
        df[col] = values
    check((df["Режим"] % 1 != 0) | (df["Режим"] > 2**53 - 1),
          "Укажите целый номер режима в допустимом диапазоне.")
    df["Режим"] = df["Режим"].astype(int)
    check(df.duplicated(["Скважина", "Режим"], keep=False), "Номер режима повторяется.")
    for name, group in df.groupby("Скважина", sort=False):
        if group["Тип"].nunique() != 1:
            raise ValueError(f"{name}: укажите один тип скважины.")
        if len(group) < 2:
            raise ValueError(f"{name}: требуется минимум два режима.")
        if group.Q.nunique() < 2:
            raise ValueError(f"{name}: нужны разные значения Q.")
    prod = df["Тип"] == TYPES[0]
    check(prod & (df.Pпл <= df.Pзаб), "Для добычи требуется Pпл > Pзаб.")
    check(~prod & (df.Pпл >= df.Pзаб), "Для нагнетания требуется Pзаб > Pпл.")
    return df
