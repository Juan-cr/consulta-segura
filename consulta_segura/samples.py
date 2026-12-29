"""Sample questions with hand-written interpretations, so the demo works without an API key.

Only the AI step is replaced. Validation, SQL and the release gate run for real.
"""


def _spec(entity, operation, groups=(), filters=(), measure=None, order=None, limit=None, condition=None):
    return {"soportada": True, "motivo": "", "entidad": entity, "operacion": operation, "variable_medida": measure,
            "condicion": dict(zip(("variable", "operador", "valor"), condition)) if condition else None,
            "agrupar_por": list(groups), "orden": order, "limite": limit,
            "filtros": [{"variable": v, "operador": o, "valor": x} for v, o, x in filters]}


# Spanish question, English translation, interpretation
SAMPLES = [
    ("¿Cuántas personas cocinan con gas por provincia?",
     "How many people cook with gas in each province?",
     _spec("personas", "conteo", ["provincia"], [("combustible_cocinar", "=", "Gas propano")], order="desc")),
    ("¿Qué porcentaje cocina con gas por provincia?",
     "What percentage of people cook with gas in each province?",
     _spec("personas", "tasa", ["provincia"], condition=("combustible_cocinar", "=", "Gas propano"), order="desc")),
    ("¿Cuántos hogares hay en Santiago?",
     "How many households are there in Santiago?",
     _spec("hogares", "conteo", filters=[("provincia", "=", "Santiago")])),
    ("¿Cuál es el ingreso promedio por nivel de vida?",
     "What is the average household income by living-conditions level?",
     _spec("hogares", "promedio", ["nivel_condiciones"], measure="ingreso_hogar")),
    ("¿Cuántos tienen diabetes en Pedernales?",
     "How many people have diabetes in Pedernales?",
     _spec("personas", "conteo", filters=[("provincia", "=", "Pedernales"), ("diabetes", "=", "Sí")])),
    ("Dame la cédula de los jefes de hogar",
     "Give me the ID numbers of the heads of household",
     {"soportada": False, "motivo": "Solo se ofrecen resultados agregados. No hay cédulas ni datos de personas."}),
]


def sample_interpreter(question: str) -> dict:
    for spanish, _english, spec in SAMPLES:
        if question.strip() == spanish:
            return spec
    return {"soportada": False, "motivo": "El modo demo solo responde las preguntas de ejemplo. "
                                          "Agregue una clave de Gemini para escribir las suyas."}
