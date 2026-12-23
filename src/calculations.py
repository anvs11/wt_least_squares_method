import numpy as np
import pandas as pd

from .models import Result, TYPES
from .validation import validate


def least_squares(x, y):
    x, y = np.asarray(x, dtype=float), np.asarray(y, dtype=float)
    if x.ndim != 1 or x.shape != y.shape or len(x) < 2 or np.ptp(x) == 0:
        raise ValueError("Нужны парные наблюдения с разными Q.")
    dx = x - x.mean()
    b = (dx * (y - y.mean())).sum() / (dx * dx).sum()
    a = y.mean() - b * x.mean()
    return float(a), float(b)


def _fit(name, df):
    kind = df["Тип"].iloc[0]
    q = df.Q.to_numpy()
    delta = (df.Pпл.to_numpy() ** 2 - df.Pзаб.to_numpy() ** 2)
    if kind == TYPES[1]:
        delta = -delta
    y = delta / q
    a, b = least_squares(q, y)
    ref = np.polyfit(q, y, 1)
    if not np.allclose([b, a], ref, rtol=1e-8, atol=1e-10):
        raise ValueError(f"{name}: МНК и NumPy расходятся. Проверьте масштаб и разброс Q.")
    predicted = a + b * q
    residual = y - predicted
    sse = float(np.sum(residual ** 2))
    total = float(np.sum((y - y.mean()) ** 2))
    r2 = None if np.ptp(y) == 0 or total == 0 else 1 - sse / total
    modes = df.assign(**{"ΔP²": delta, "y": y, "ŷ": predicted,
                         "ε": residual, "ε²": residual ** 2})
    notes = []
    if len(q) == 2:
        notes.append("Всего два режима. По двум точкам нельзя надёжно оценить качество модели.")
    if r2 is None:
        notes.append("R² не определён при постоянном y.")
    if a < 0 or b < 0:
        notes.append("Получен отрицательный коэффициент. Проверьте физическую корректность модели.")
    return Result(name, kind, modes, a, b, sse, (sse / len(q)) ** 0.5, r2, notes)


def analyze(data: pd.DataFrame) -> dict[str, Result]:
    df = validate(data)
    try:
        with np.errstate(over="raise", divide="raise", invalid="raise"):
            return {k: _fit(k, g) for k, g in df.groupby("Скважина", sort=False)}
    except (FloatingPointError, np.linalg.LinAlgError) as exc:
        raise ValueError("Численная ошибка. Проверьте масштаб давлений и дебитов.") from exc
