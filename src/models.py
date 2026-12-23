from dataclasses import dataclass

import pandas as pd

COLUMNS = ["Скважина", "Тип", "Режим", "Pпл", "Pзаб", "Q"]
TYPES = ["Добывающая", "Нагнетательная"]


@dataclass
class Result:
    name: str
    kind: str
    modes: pd.DataFrame
    a: float
    b: float
    sse: float
    rmse: float
    r2: float | None
    warnings: list[str]
