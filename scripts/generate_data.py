"""Generate the synthetic household dataset used by the demo.

Every probability below was invented for this project. Nothing was estimated
from, sampled from, or calibrated to a real registry, survey or census, and the
provinces do not exist. The results say nothing about any real population.

    python scripts/generate_data.py
"""
from pathlib import Path

import numpy as np
import pandas as pd

SEED = 2026
HOUSEHOLDS = 3_000
OUTPUT = Path(__file__).resolve().parents[1] / "data" / "synthetic_households.csv"

# province: (share of households, invented hardship level from 0 to 1)
PROVINCES = {
    "Costa Azul": (0.22, 0.25), "Valle Claro": (0.19, 0.35), "Puerto Nuevo": (0.15, 0.30),
    "Loma Alta": (0.12, 0.55), "Llano Grande": (0.11, 0.45), "Río Sereno": (0.09, 0.50),
    "Sierra Verde": (0.07, 0.70), "Monte Bravo": (0.04, 0.75),
    "Isla Palma": (0.0085, 0.40), "Cayo Luna": (0.0015, 0.40),  # tiny on purpose
}
DIFFICULTIES = ["dif_caminar", "dif_ver", "dif_oir", "dif_cuidado_personal", "dif_comunicarse", "dif_recordar"]
LEVELS = ["Sin dificultad", "Alguna dificultad", "Mucha dificultad", "No puede hacerlo"]


def generate(seed: int = SEED, households: int = HOUSEHOLDS) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    yes = lambda p: "Sí" if rng.random() < p else "No"
    names = list(PROVINCES)
    shares = np.array([PROVINCES[p][0] for p in names])
    rows = []
    for _ in range(households):
        province = rng.choice(names, p=shares / shares.sum())
        h = float(np.clip(rng.normal(PROVINCES[province][1], 0.20), 0.02, 0.98))
        zone = "Rural" if rng.random() < 0.10 + 0.6 * h else "Urbana"
        size = int(np.clip(rng.poisson(2.3) + 1, 1, 10))
        floor = rng.choice(["Tierra", "Cemento", "Cerámica"], p=[0.22 * h, 0.55 + 0.1 * h, 0.45 - 0.32 * h])
        roof = rng.choice(["Zinc", "Concreto"], p=[0.15 + 0.7 * h, 0.85 - 0.7 * h])
        water, bedrooms = yes(0.98 - 0.45 * h), int(np.clip(rng.poisson(1.6) + 1, 1, 6))
        toilet = rng.choice(["Inodoro", "Letrina", "No tiene"], p=[1 - 0.65 * h, 0.55 * h, 0.10 * h])
        fuel = rng.choice(["Gas propano", "Leña o carbón", "Electricidad"], p=[0.94 - 0.4 * h, 0.4 * h, 0.06])
        income = round(float(rng.lognormal(10.35 - 1.1 * h, 0.45)), 2)
        # Simple, transparent score. It is NOT an official poverty index.
        points = ((floor != "Tierra") + (roof == "Concreto") + (water == "Sí")
                  + (toilet == "Inodoro") + (size / bedrooms <= 2.5))
        level = {5: "Alto", 4: "Medio", 3: "Bajo"}.get(int(points), "Muy bajo")
        home = dict(provincia=province, zona=zone, nivel_condiciones=level, material_piso=floor, material_techo=roof,
                    acceso_agua=water, servicio_sanitario=toilet, combustible_cocinar=fuel, dormitorios=bedrooms,
                    tamano_hogar=size, tiene_internet=yes(0.85 - 0.6 * h), tiene_computadora=yes(0.55 - 0.45 * h),
                    ingreso_hogar=income)
        female_head = yes(0.45)
        for i in range(size):
            head = i == 0
            age = int(rng.integers(20, 86)) if head else int(np.clip(rng.gamma(1.9, 14), 0, 95))
            sex = ("Mujer" if female_head == "Sí" else "Hombre") if head else str(rng.choice(["Mujer", "Hombre"]))
            person = dict(es_jefe="Sí" if head else "No", jefatura_femenina=female_head, sexo=sex, edad=age,
                          sabe_leer=yes(0.985 - 0.12 * h - 0.0015 * age) if age >= 10 else None,
                          estudia=yes(0.96 - 0.12 * h) if 5 <= age <= 17 else (yes(0.12) if age > 17 else None),
                          hipertension=yes(min(0.6, max(0.01, (age - 25) / 110))),
                          diabetes=yes(min(0.3, max(0.005, (age - 30) / 230))))
            risk = 0.01 + 0.0016 * max(age - 30, 0)
            for d in DIFFICULTIES:
                person[d] = str(rng.choice(LEVELS, p=[1 - 1.9 * risk, 1.3 * risk, 0.45 * risk, 0.15 * risk])) if age >= 5 else None
            rows.append({**home, **person})
    df = pd.DataFrame(rows)
    # Washington Group cut-off: "a lot of difficulty" or "cannot do" in at least one domain.
    severe = df[DIFFICULTIES].isin(LEVELS[2:]).any(axis=1).map({True: "Sí", False: "No"})
    df["discapacidad"] = severe.where(df[DIFFICULTIES].notna().any(axis=1))
    return df.sample(frac=1, random_state=seed).reset_index(drop=True)


if __name__ == "__main__":
    data = generate()
    OUTPUT.parent.mkdir(exist_ok=True)
    data.to_csv(OUTPUT, index=False, encoding="utf-8")
    print(f"{len(data):,} people in {(data.es_jefe == 'Sí').sum():,} households -> {OUTPUT}")
