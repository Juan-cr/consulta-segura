"""Published numbers match an independent pandas calculation."""
import pandas as pd
import pytest

from consulta_segura import Engine
from consulta_segura.database import CSV, Database
from consulta_segura.dictionary import DICTIONARY
from consulta_segura.samples import SAMPLES, _spec, sample_interpreter

P = pd.read_csv(CSV)
H = P[P.es_jefe == "Sí"]
DB = Database(P)
ask = lambda spec: Engine(lambda _q: spec, DB).ask("pregunta")


@pytest.mark.parametrize("spec,expected", [
    (_spec("personas", "conteo"), len(P)),
    (_spec("hogares", "conteo", filters=[("combustible_cocinar", "=", "lena o CARBON")]), (H.combustible_cocinar == "Leña o carbón").sum()),
    (_spec("personas", "conteo", filters=[("edad", ">=", 60), ("zona", "=", "Rural")]), ((P.edad >= 60) & (P.zona == "Rural")).sum()),
    (_spec("hogares", "conteo", filters=[("provincia", "in", ["Loma Alta", "Río Sereno"])]), H.provincia.isin(["Loma Alta", "Río Sereno"]).sum()),
])
def test_counts(spec, expected):
    assert abs(ask(spec).table.n[0] - expected) <= 2.5


def test_average():
    assert abs(ask(_spec("hogares", "promedio", measure="ingreso_hogar")).table.promedio[0] - H.ingreso_hogar.mean()) <= 50


def test_percentages():
    table = ask(_spec("hogares", "porcentaje", ["jefatura_femenina"])).table.set_index("jefatura_femenina")
    assert abs(table.porcentaje["Sí"] - 100 * (H.jefatura_femenina == "Sí").mean()) < 0.3
    assert abs(table.porcentaje.sum() - 100) < 0.2


def test_ranking():
    table = ask(SAMPLES[0][2]).table
    assert len(table) == 5 and table.n.is_monotonic_decreasing


def test_dictionary_matches_the_data():
    for name, variable in DICTIONARY.items():
        assert name in P.columns
        if not variable.numeric:
            assert set(P[name].dropna()) <= set(variable.values)


def test_sample_questions():
    engine = Engine(sample_interpreter, DB)
    assert [engine.ask(s[0]).status for s in SAMPLES] == ["ok"] * 4 + ["rejected"] * 2
