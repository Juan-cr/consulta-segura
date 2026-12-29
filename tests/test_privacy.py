"""The promises made in the README, written as tests."""
import json
import sqlite3

import pandas as pd
import pytest

from consulta_segura import Engine
from consulta_segura.charts import draw
from consulta_segura.database import CSV, Database
from consulta_segura.interpreter import build_prompt
from consulta_segura.maps import draw_map, provinces
from consulta_segura.privacy import COUNT_BASE, MIN_GROUP
from consulta_segura.samples import _spec

DATA = pd.read_csv(CSV)
DB = Database(DATA)


def ask(spec, question="pregunta"):
    return Engine(lambda _q: spec, DB).ask(question)


def test_small_counts_and_zero_get_the_same_refusal():
    few = ask(_spec("hogares", "conteo", filters=[("provincia", "=", "Pedernales")]))
    none = ask(_spec("personas", "conteo", filters=[("edad", ">", 200)]))
    assert few.status == none.status == "rejected"
    assert few.table is None and few.answer == none.answer


@pytest.mark.parametrize("operation,measure", [("conteo", None), ("porcentaje", None), ("promedio", "ingreso_hogar"), ("tasa", None)])
def test_small_groups_are_missing_from_every_output(operation, measure):
    result = ask(_spec("hogares", operation, ["provincia"], measure=measure,
                       condition=("tiene_internet", "=", "Sí") if operation == "tasa" else None))
    chart = draw(result)
    assert "Pedernales" in set(DATA.provincia)
    for output in (result.answer, result.table.to_json(force_ascii=False), chart.to_json(), repr(result)):
        assert "Pedernales" not in output


def test_chart_shows_exactly_what_the_table_shows():
    """The bug in the first prototype: the table hid small groups, the chart did not."""
    result = ask(_spec("hogares", "conteo", ["provincia"]))
    bars = draw(result).data[0]
    assert dict(zip(bars.y, bars.x)) == dict(zip(result.table.provincia, result.table.n))


@pytest.mark.parametrize("spec", [
    _spec("hogares", "conteo", ["provincia"]),
    _spec("personas", "tasa", ["provincia"], condition=("discapacidad", "=", "Sí"))])
def test_map_shows_only_published_provinces(spec):
    """Every province is outlined, but a hidden one looks like any other without a result."""
    result = ask(spec)
    published = set(result.table.provincia)
    shapes = {t.name: t for t in draw_map(result).data if t.name}
    assert set(shapes) == set(provinces()) and "Pedernales" not in published
    for name, trace in shapes.items():
        assert ("Sin resultado publicado" in trace.text) == (name not in published)
    assert "DATOS SINTÉTICOS" in draw_map(result).to_json().encode().decode("unicode_escape")


def test_percentages_near_zero_or_one_hundred_are_hidden():
    """If 97 of 100 meet a condition, publishing the rate would expose the other 3."""
    base = DATA[DATA.es_jefe == "Sí"].head(200).assign(provincia="Azua", tiene_internet="Sí")
    base.loc[base.index[:3], "tiene_internet"] = "No"
    spec = _spec("hogares", "tasa", condition=("tiene_internet", "=", "Sí"))
    assert Engine(lambda _q: spec, Database(base)).ask("x").status == "rejected"


def test_one_hidden_group_cannot_be_recovered_by_subtraction():
    result = ask(_spec("hogares", "conteo", ["provincia"]))
    assert result.hidden_groups >= 2
    assert not {"Pedernales", "Independencia"} & set(result.table.provincia)


def test_average_of_a_tiny_group_is_refused():
    result = ask(_spec("hogares", "promedio", filters=[("provincia", "=", "Pedernales")], measure="ingreso_hogar"))
    assert result.status == "rejected"


def test_every_published_count_is_rounded_and_large_enough():
    for groups in (["provincia"], ["zona", "nivel_condiciones"], ["provincia", "discapacidad"]):
        table = ask(_spec("personas", "conteo", groups)).table
        assert (table.n % COUNT_BASE == 0).all() and (table.n >= MIN_GROUP).all()


def test_prompt_contains_no_records():
    prompt = build_prompt("¿Cuántos hogares hay?")
    assert not any(str(v) in prompt for v in DATA.ingreso_hogar.unique()[:500])


def test_personal_data_never_reaches_the_model():
    calls = []
    engine = Engine(lambda q: calls.append(q), DB)
    for text in ("Busca la cédula 000-0000000-0", "¿De quién es el 809-555-0100?", "Datos de ana@example.com"):
        assert engine.ask(text).status == "rejected"
    assert calls == []


@pytest.mark.parametrize("change", [
    {"operacion": "maximo", "variable_medida": "ingreso_hogar"}, {"operacion": "listado"}, {"operacion": ["conteo"]},
    {"entidad": "encuesta; DROP TABLE encuesta"}, {"entidad": {}}, {"soportada": "true"},
    {"agrupar_por": ["edad"]}, {"agrupar_por": ["ingreso_hogar"]}, {"agrupar_por": ["es_jefe"]}, {"agrupar_por": "zona"},
    {"agrupar_por": ['zona" UNION SELECT sql FROM sqlite_master --']},
    {"agrupar_por": ["zona", "sexo", "provincia"]}, {"operacion": "promedio", "variable_medida": "rowid"},
    {"filtros": [{"variable": "provincia", "operador": "=", "valor": "x' OR 1=1 --"}]},
    {"filtros": [{"variable": "provincia", "operador": "LIKE", "valor": "%"}]},
    {"filtros": [{"variable": "provincia", "operador": "in", "valor": []}]},
    {"filtros": [{"variable": "edad", "operador": ">", "valor": "nan"}]}, {"filtros": ["provincia"]},
    {"operacion": "tasa"}, {"operacion": "tasa", "condicion": {"variable": "es_jefe", "operador": "=", "valor": "Sí"}},
])
def test_a_hostile_model_cannot_get_past_validation(change):
    result = ask({**_spec("hogares", "conteo"), **change})
    assert result.status == "rejected" and result.sql is None


@pytest.mark.parametrize("bad", [None, [], "texto", 7, {}])
def test_malformed_model_output_is_rejected(bad):
    assert ask(bad).status == "rejected"


@pytest.mark.parametrize("sql", [
    "DELETE FROM encuesta", "DROP TABLE encuesta", "UPDATE encuesta SET edad = 1", "PRAGMA table_info(encuesta)",
    "SELECT * FROM sqlite_master", "ATTACH DATABASE 'x.db' AS x", "SELECT max(ingreso_hogar) FROM encuesta"])
def test_sqlite_itself_refuses_anything_but_safe_reads(sql):
    with pytest.raises(sqlite3.DatabaseError):
        DB.run(sql, [])
    assert int(DB.run("SELECT COUNT(*) AS n FROM encuesta", []).n[0]) == len(DATA)
