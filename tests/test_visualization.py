from src.calculations import analyze
from src.data_io import builtin
from src.visualization import diagram


def test_residual_segments_and_pressure_order():
    wells = analyze(builtin())
    for name, first in [("A", "пл"), ("G", "заб")]:
        result = wells[name]
        fig = diagram([result])
        assert fig.layout.yaxis.title.text.startswith(f"(P<sub>{first}</sub>²")
        stems, points = [t for t in fig.data if t.yaxis == "y2"]
        assert stems.mode == "lines" and points.mode == "markers"
        deviations = next(t for t in fig.data if t.name == "Отклонения")
        for i, (_, row) in enumerate(result.modes.sort_values("Q").iterrows()):
            segment = slice(3*i, 3*i+3)
            assert stems.x[segment] == (row.Q, row.Q, None)
            assert stems.y[segment] == (0, row["ε"], None)
            assert deviations.y[segment] == (row.y, row["ŷ"], None)
    mixed = diagram([wells["A"], wells["G"]], compare=True)
    assert mixed.layout.yaxis.title.text.startswith("|P")

