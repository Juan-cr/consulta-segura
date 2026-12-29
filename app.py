"""Streamlit interface. Run with: streamlit run app.py"""
import json
import logging
import os
import re

import streamlit as st

from consulta_segura import Engine
from consulta_segura.charts import draw
from consulta_segura.database import Database
from consulta_segura.dictionary import DICTIONARY
from consulta_segura.interpreter import GeminiInterpreter
from consulta_segura.maps import draw_map
from consulta_segura.samples import SAMPLES, sample_interpreter

SESSION_LIMIT = 20      # protects the API quota of a public demo
HEADERS = {"n": "Casos (aprox.)", "porcentaje": "Porcentaje", "tasa": "Porcentaje", "promedio": "Promedio"}

st.set_page_config(page_title="ConsultaSegura", page_icon="🔒", layout="centered")


@st.cache_resource
def database() -> Database:
    return Database()


@st.cache_resource
def gemini(key: str) -> GeminiInterpreter:
    return GeminiInterpreter(key)


def api_key() -> str | None:
    try:
        return st.secrets.get("GEMINI_API_KEY") or os.getenv("GEMINI_API_KEY")
    except FileNotFoundError:
        return os.getenv("GEMINI_API_KEY")


def plain(text: str) -> str:
    """Rejection reasons may quote the model, so they are never rendered as Markdown."""
    return re.sub(r"([\\`*_{}\[\]()#+\-.!|<>$:~])", r"\\\1", text[:400])


def ask(question: str) -> None:
    is_sample = any(question.strip() == s[0] for s in SAMPLES)
    if not is_sample and key:
        if st.session_state.get("used", 0) >= SESSION_LIMIT:
            st.session_state.result, st.session_state.notice = None, "Se alcanzó el límite de preguntas de esta sesión."
            return
        st.session_state.used = st.session_state.get("used", 0) + 1
    st.session_state.notice = None
    try:
        # Sample questions always use their saved interpretation: no quota, no wait.
        interpreter = sample_interpreter if is_sample or not key else gemini(key)
        st.session_state.result = Engine(interpreter, database()).ask(question)
        st.session_state.saved = is_sample or not key
    except Exception:
        logging.exception("Query failed")
        st.session_state.result, st.session_state.notice = None, "Ocurrió un error técnico. Intente de nuevo."


key = api_key()

st.title("🔒 ConsultaSegura")
st.markdown("**Pregunte en español. La IA interpreta, Python valida y la base de datos calcula.**  \n"
            "La IA nunca recibe registros de personas.")
st.caption("English: ask questions about household data in plain Spanish. The AI only translates the question; "
           "it never sees a record or calculates a number.")
st.warning("**Datos sintéticos.** Los nombres de las provincias son reales, pero los hogares y todas las cifras son "
           "inventados.  \n*Synthetic data: province names are real; every household and figure is made up.*", icon="🧪")

st.subheader("Pruebe con un ejemplo")
columns = st.columns(2)
for i, (spanish, english, _) in enumerate(SAMPLES):
    if columns[i % 2].button(spanish, key=f"sample_{i}", help=english, width="stretch"):
        ask(spanish)

with st.form("question"):
    typed = st.text_input("O escriba su pregunta", max_chars=300, disabled=not key,
                          placeholder="Ej.: ¿Cuántas personas de zona rural no saben leer?" if key
                          else "Requiere una clave de Gemini (vea el README)")
    sent = st.form_submit_button("Consultar", type="primary", disabled=not key)
if key:
    st.caption("El texto que escriba se envía a Google Gemini. No incluya datos personales.")
if sent:
    with st.spinner("Interpretando la pregunta…"):
        ask(typed)

if st.session_state.get("notice"):
    st.error(st.session_state.notice)
result = st.session_state.get("result")
if result:
    st.divider()
    st.subheader(plain(result.question))
    if result.status == "rejected":
        st.info(f"**No se muestra un resultado.** {plain(result.answer)}", icon="🛡️")
    else:
        st.markdown(result.answer)
        country, bars = draw_map(result), draw(result)
        if country:
            st.plotly_chart(country, theme=None, config={"displayModeBar": False}, key="map")
            if bars and result.query.operation == "conteo":
                st.caption("Las cantidades suelen reflejar el tamaño de cada provincia. Para compararlas, pregunte por el porcentaje.")
        if bars:
            labels = {g: DICTIONARY[g].label for g in result.query.groups}
            with st.expander("Ver barras y tabla", expanded=country is None):
                st.plotly_chart(bars, theme=None, config={"displayModeBar": False}, key="bars")
                st.dataframe(result.table.rename(columns={**labels, **HEADERS}), hide_index=True,
                             column_config={h: st.column_config.NumberColumn(format="localized") for h in HEADERS.values()})
    with st.expander("Cómo se obtuvo esta respuesta"):
        source = "Interpretación escrita a mano para el ejemplo (sin IA)" if st.session_state.saved else "Interpretación de la IA"
        st.markdown(f"**1. {source}**")
        st.code(json.dumps(result.spec, ensure_ascii=False, indent=2) if result.spec else "No se envió a la IA", language="json", wrap_lines=True)
        st.markdown("**2. SQL escrito por Python**")
        st.code(result.sql or "No se ejecutó ninguna consulta", language="sql", wrap_lines=True)
        st.markdown("**3. Control de privacidad**")
        st.markdown("Grupos de menos de 10 casos ocultos, conteos redondeados a 5 y una sola tabla para el texto, "
                    "el mapa, la tabla y el gráfico.")
