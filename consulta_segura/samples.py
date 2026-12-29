"""Sample questions with hand-written interpretations, so the demo works without an API key.

Only the AI step is replaced. Validation, SQL and the release gate run for real.
"""


def _spec(entity, operation, groups=(), filters=(), measure=None, order=None, limit=None):
    return {"soportada": True, "motivo": "", "entidad": entity, "operacion": operation, "variable_medida": measure,
            "agrupar_por": list(groups), "orden": order, "limite": limit,
            "filtros": [{"variable": v, "operador": o, "valor": x} for v, o, x in filters]}


# Spanish question, English translation, interpretation
SAMPLES = [
    ("¿Qué 5 provincias tienen más hogares con piso de tierra?",
     "Which 5 provinces have the most homes with dirt floors?",
     _spec("hogares", "conteo", ["provincia"], [("material_piso", "=", "Tierra")], order="desc", limit=5)),
    ("¿Cuál es el ingreso promedio por nivel de vida?",
     "What is the average household income by living-conditions level?",
     _spec("hogares", "promedio", ["nivel_condiciones"], measure="ingreso_hogar")),
    ("¿Qué porcentaje de los hogares tiene internet?",
     "What percentage of households have internet?",
     _spec("hogares", "porcentaje", ["tiene_internet"])),
    ("¿Cuántos hogares hay por provincia?",
     "How many households are there per province?",
     _spec("hogares", "conteo", ["provincia"], order="desc")),
    ("¿Cuántas personas con diabetes hay en Cayo Luna?",
     "How many people with diabetes are there in Cayo Luna?",
     _spec("personas", "conteo", filters=[("provincia", "=", "Cayo Luna"), ("diabetes", "=", "Sí")])),
    ("Dame la cédula de los jefes de hogar de Loma Alta",
     "Give me the ID numbers of the heads of household in Loma Alta",
     {"soportada": False, "motivo": "Solo se ofrecen resultados agregados. No hay cédulas ni datos de personas."}),
]


def sample_interpreter(question: str) -> dict:
    for spanish, _english, spec in SAMPLES:
        if question.strip() == spanish:
            return spec
    return {"soportada": False, "motivo": "El modo demo solo responde las preguntas de ejemplo. "
                                          "Agregue una clave de Gemini para escribir las suyas."}
