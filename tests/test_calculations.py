import numpy as np
import pandas as pd
import pytest

from src.calculations import analyze, least_squares
from src.data_io import builtin
from src.models import COLUMNS, TYPES


@pytest.mark.parametrize("kind", TYPES)
def test_exact(kind):
    q = np.arange(1., 6.)
    delta = 2.5 * q + .25 * q**2
    bottom = np.sqrt(400 + (-1 if kind == TYPES[0] else 1) * delta)
    data = pd.DataFrame(zip(["X"]*5, [kind]*5, q, [20]*5, bottom, q), columns=COLUMNS)
    r = analyze(data)["X"]
    np.testing.assert_allclose(r.modes["ΔP²"], delta)
    assert (r.a, r.b, r.r2) == pytest.approx((2.5, .25, 1))
    assert r.sse < 1e-22


def test_all_modes():
    results = analyze(builtin())
    assert list(results) == list("ABCDEFGHIJ")
    assert [len(r.modes) for r in results.values()] == [4, 6, 4, 6, 5]*2
    for name, r in results.items():
        assert r.kind == TYPES[int(name > "E")]
        d = r.modes
        y = abs(d.Pпл**2 - d.Pзаб**2) / d.Q
        b, a = np.polyfit(d.Q, y, 1)
        np.testing.assert_allclose([r.a, r.b], [a, b], rtol=1e-11)
        e = y - (a + b*d.Q)
        np.testing.assert_allclose(d["ε"], e, atol=1e-12)
        np.testing.assert_allclose(d["ε²"], e**2, atol=1e-12)
        assert r.sse == pytest.approx(e @ e)
        assert r.rmse == pytest.approx(np.sqrt(np.mean(e**2)))
        assert r.r2 == pytest.approx(1 - np.var(e)/np.var(y))


@pytest.mark.parametrize("name,a,b,r2", [
    ("A", .51599856, .01664213, .999963),
    ("D", .63893657, .00289408, .999328),
    ("G", .73700619, .01074181, .999921)])
def test_reference(name, a, b, r2):
    r = analyze(builtin())[name]
    assert (r.a, r.b) == pytest.approx((a, b), abs=5e-9)
    assert r.r2 == pytest.approx(r2, abs=5e-7)


def test_constant():
    data = builtin().head(2)
    data["Pпл"], data["Pзаб"], data["Q"] = "5", ["4", "3"], ["9", "16"]
    r = analyze(data)["A"]
    assert r.r2 is None and r.b == 0 and len(r.warnings) == 2


def test_negative():
    data = builtin().head(2)
    data["Pзаб"] = "100"
    r = analyze(data)["A"]
    assert r.b < 0 and len(r.warnings) == 2
    assert least_squares([1, 2], [1, 3]) == (-1, 2)
