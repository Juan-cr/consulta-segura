"""The data dictionary: the only description of the database the language model ever receives."""
from dataclasses import dataclass, field

YES_NO = ("Sí", "No")
DIFFICULTY = ("Sin dificultad", "Alguna dificultad", "Mucha dificultad", "No puede hacerlo")


@dataclass(frozen=True)
class Variable:
    label: str
    synonyms: str
    values: tuple = ()          # allowed categories; empty for numeric variables
    round_to: float = 0.1       # numeric averages are published rounded to this step
    numeric: bool = field(init=False)

    def __post_init__(self):
        object.__setattr__(self, "numeric", not self.values)


DICTIONARY = {
    "provincia": Variable("Provincia", "territorio, lugar, demarcación; la capital = Distrito Nacional", (
        "Azua", "Bahoruco", "Barahona", "Dajabón", "Distrito Nacional", "Duarte", "El Seibo", "Elías Piña",
        "Espaillat", "Hato Mayor", "Hermanas Mirabal", "Independencia", "La Altagracia", "La Romana", "La Vega",
        "María Trinidad Sánchez", "Monseñor Nouel", "Monte Cristi", "Monte Plata", "Pedernales", "Peravia",
        "Puerto Plata", "Samaná", "San Cristóbal", "San José de Ocoa", "San Juan", "San Pedro de Macorís",
        "Sánchez Ramírez", "Santiago", "Santiago Rodríguez", "Santo Domingo", "Valverde")),
    "zona": Variable("Zona", "urbano, rural, campo, ciudad", ("Urbana", "Rural")),
    "nivel_condiciones": Variable("Nivel de condiciones de vida", "pobreza, calidad de vida; Muy bajo = peores condiciones",
                                  ("Muy bajo", "Bajo", "Medio", "Alto")),
    "material_piso": Variable("Material del piso", "piso de tierra, suelo", ("Tierra", "Cemento", "Cerámica")),
    "material_techo": Variable("Material del techo", "techo de zinc", ("Zinc", "Concreto")),
    "acceso_agua": Variable("Acceso a agua", "agua potable, acueducto", YES_NO),
    "servicio_sanitario": Variable("Servicio sanitario", "baño, inodoro, letrina", ("Inodoro", "Letrina", "No tiene")),
    "combustible_cocinar": Variable("Combustible para cocinar", "leña, carbón, gas, estufa",
                                    ("Gas propano", "Leña o carbón", "Electricidad")),
    "tiene_internet": Variable("Tiene internet", "wifi, conexión", YES_NO),
    "tiene_computadora": Variable("Tiene computadora", "laptop, PC", YES_NO),
    "jefatura_femenina": Variable("Jefatura femenina", "hogar dirigido por una mujer, jefa de hogar", YES_NO),
    "sexo": Variable("Sexo", "mujeres, hombres, género", ("Mujer", "Hombre")),
    "sabe_leer": Variable("Sabe leer y escribir", "alfabetización, analfabeto (10 años o más)", YES_NO),
    "estudia": Variable("Estudia", "escuela, inscrito, asistencia escolar (5 años o más)", YES_NO),
    "hipertension": Variable("Hipertensión", "presión alta, hipertenso", YES_NO),
    "diabetes": Variable("Diabetes", "azúcar alta, diabético", YES_NO),
    "discapacidad": Variable("Discapacidad", "mucha dificultad o no puede, en al menos una de seis actividades", YES_NO),
    "dif_caminar": Variable("Dificultad para caminar", "movilidad, escaleras", DIFFICULTY),
    "dif_ver": Variable("Dificultad para ver", "visión, ciego", DIFFICULTY),
    "dif_oir": Variable("Dificultad para oír", "audición, sordo", DIFFICULTY),
    "dif_cuidado_personal": Variable("Dificultad de cuidado personal", "bañarse, vestirse", DIFFICULTY),
    "dif_comunicarse": Variable("Dificultad para comunicarse", "hablar", DIFFICULTY),
    "dif_recordar": Variable("Dificultad para recordar", "memoria, concentración", DIFFICULTY),
    "edad": Variable("Edad", "años", round_to=0.1),
    "dormitorios": Variable("Dormitorios", "habitaciones, cuartos", round_to=0.1),
    "tamano_hogar": Variable("Tamaño del hogar", "personas por hogar, miembros", round_to=0.1),
    "ingreso_hogar": Variable("Ingreso mensual del hogar", "salario, dinero, ganancias (moneda ficticia)", round_to=100),
}


def describe() -> str:
    """Dictionary as prompt text. Metadata only: no records, counts or statistics."""
    lines = []
    for name, v in DICTIONARY.items():
        kind = "numérica" if v.numeric else "valores: " + " | ".join(v.values)
        lines.append(f"- {name}: {v.label}. Sinónimos: {v.synonyms}. {kind}")
    return "\n".join(lines)
