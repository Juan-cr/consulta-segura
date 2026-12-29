"""Layer 1: treat the model's output as untrusted input and rebuild it from allow-lists."""
import math
import re
import unicodedata
from dataclasses import dataclass

from .dictionary import DICTIONARY

ENTITIES = {"hogares", "personas"}
OPERATIONS = {"conteo", "porcentaje", "tasa", "promedio"}   # no min, max or listings: they expose one person's value
OPERATORS = {"=", "!=", "in", "not in", ">", ">=", "<", "<="}
MAX_GROUPS, MAX_FILTERS, MAX_LIMIT = 2, 6, 50


class RejectedQuery(Exception):
    """The question cannot be answered safely. The message is safe to show to the user."""


@dataclass(frozen=True)
class Filter:
    variable: str
    operator: str
    value: object


@dataclass(frozen=True)
class Query:
    entity: str
    operation: str
    measure: str | None
    groups: tuple[str, ...]
    filters: tuple[Filter, ...]
    order: str | None
    limit: int | None
    condition: Filter | None = None     # for "tasa": what is being measured, e.g. cooks with gas


def normalize(text) -> str:
    text = unicodedata.normalize("NFD", str(text)).encode("ascii", "ignore").decode()
    return re.sub(r"\s+", " ", text).strip().lower()


def _known(name) -> str:
    if not isinstance(name, str) or name not in DICTIONARY:
        raise RejectedQuery(f"La variable «{name}» no está disponible.")
    return name


def _value(name: str, value):
    variable = DICTIONARY[name]
    if variable.numeric:
        try:
            number = float(value)
        except (TypeError, ValueError):
            number = math.nan
        if isinstance(value, bool) or not math.isfinite(number):
            raise RejectedQuery(f"«{value}» no es un número válido para {variable.label}.")
        return number
    match = {normalize(v): v for v in variable.values}.get(normalize(value))
    if match is None:
        raise RejectedQuery(f"«{value}» no es un valor de {variable.label}. Opciones: {', '.join(variable.values)}.")
    return match


def _list(spec: dict, key: str, maximum: int) -> list:
    items = spec.get(key) or []
    if not isinstance(items, list) or len(items) > maximum:
        raise RejectedQuery(f"«{key}» admite como máximo {maximum} elementos.")
    return items


def _filter(raw) -> Filter:
    if not isinstance(raw, dict):
        raise RejectedQuery("Hay un filtro con formato incorrecto.")
    name, operator, value = _known(raw.get("variable")), raw.get("operador"), raw.get("valor")
    if not isinstance(operator, str) or operator not in OPERATORS:
        raise RejectedQuery(f"Operador no permitido: {operator}")
    if operator in {"in", "not in"}:
        values = value if isinstance(value, list) else [value]
        if not 0 < len(values) <= 20:
            raise RejectedQuery("La lista de valores del filtro no es válida.")
        return Filter(name, operator, tuple(_value(name, v) for v in values))
    if operator not in {"=", "!="} and not DICTIONARY[name].numeric:
        raise RejectedQuery(f"El operador {operator} solo se usa con números.")
    return Filter(name, operator, _value(name, value))


def validate(spec) -> Query:
    if not isinstance(spec, dict):
        raise RejectedQuery("No se pudo interpretar la pregunta.")
    if spec.get("soportada") is not True:
        raise RejectedQuery(str(spec.get("motivo") or "La pregunta no se puede responder con estos datos."))
    entity, operation = spec.get("entidad"), spec.get("operacion")
    if not isinstance(entity, str) or entity not in ENTITIES:
        raise RejectedQuery("La consulta debe referirse a hogares o personas.")
    if not isinstance(operation, str) or operation not in OPERATIONS:
        raise RejectedQuery("Solo se permiten conteos, porcentajes y promedios.")

    groups = tuple(dict.fromkeys(_known(g) for g in _list(spec, "agrupar_por", MAX_GROUPS)))
    if any(DICTIONARY[g].numeric for g in groups):
        raise RejectedQuery("Solo se puede agrupar por categorías.")
    if operation == "porcentaje" and not groups:
        raise RejectedQuery("Un porcentaje necesita una categoría para comparar.")
    measure, condition = None, None
    if operation == "tasa":
        condition = _filter(spec.get("condicion"))
    if operation == "promedio":
        measure = _known(spec.get("variable_medida"))
        if not DICTIONARY[measure].numeric:
            raise RejectedQuery("El promedio necesita una variable numérica.")

    limit = spec.get("limite")
    limit = limit if isinstance(limit, int) and not isinstance(limit, bool) and 0 < limit <= MAX_LIMIT else None
    order = spec.get("orden") if spec.get("orden") in ("asc", "desc") else None
    return Query(entity, operation, measure, groups,
                 tuple(_filter(f) for f in _list(spec, "filtros", MAX_FILTERS)), order, limit, condition)
