# 🔒 ConsultaSegura

**Link to the app:** https://consulta-segura-r7u6yxsraybjblmnpzkedx.streamlit.app/

**Ask questions about household data in plain Spanish and see the answer on a map, without showing a single record to the AI.**

*[Leer en español](README.es.md)*

![Demo: a map of the Dominican Republic by province, one province highlighted, and two questions refused for privacy](docs/demo.gif)

Social programs collect data that many people need and few can query. Handing that data to a chatbot creates two problems: it can expose personal records, and it can make up numbers. ConsultaSegura separates the jobs:

> **The AI interprets the question. Python validates it. The database calculates the answer.**

All data here is **synthetic**. The map and province names are real, but every household and figure is invented. Nothing shown describes the actual Dominican Republic.

## How it works

```mermaid
flowchart LR
    Q["Question in Spanish"] --> C["Personal data check"]
    C --> AI["AI writes a JSON request"]
    D["Data dictionary<br/>(no records)"] --> AI
    AI --> V["Python validates<br/>against allow-lists"]
    V --> S["Python writes SQL<br/>read-only database"]
    S --> R["Release gate<br/>hides and rounds"]
    R --> O["Answer, map, table and chart"]
```

| Risk | What the system does |
|---|---|
| The AI sees personal records | It receives only the question and the data dictionary |
| The AI invents a number | It never calculates. SQL does, and templates write the sentence |
| The AI returns something harmful | Its output is treated as untrusted and rebuilt from allow-lists |
| SQL injection or changes to the data | Values travel as parameters, and SQLite refuses everything except reads of one table |
| A small group identifies someone | Results based on fewer than 10 cases are not shown, and counts are rounded to the nearest 5 |
| Hidden groups are recovered by subtraction | If one group must be hidden, at least one more is hidden with it |

## The bug that shaped this version

In the first prototype, the table replaced small counts with "<5", but the chart was drawn from the original numbers and showed them.

The fix was a design change: every result now passes through **one release gate** before any text, map, table or chart exists. The interface never receives the raw result, and [the tests](tests/test_privacy.py) check that the map and chart never show more than the table.

## Maps

When an answer is about provinces, the app shades them on a map. Three choices matter:

- **Counts and percentages are separate questions.** A map of counts mostly shows which provinces are bigger. A map of percentages lets you compare them.
- **Hidden provinces stay hidden.** They appear in the same gray as any province without a published result.
- **The warning is part of the picture.** "Datos sintéticos" is drawn on the map, so it survives a screenshot.

Boundaries come from [Natural Earth](https://www.naturalearthdata.com/) (public domain) and are drawn locally, without a map service. They are simplified and not official.

## Try it

Requires Python 3.11 or later. Download or clone this repository, open a terminal in its folder, and run:

```bash
pip install -r requirements.txt
streamlit run app.py
```

The six sample questions work **without an API key**. They use interpretations written by hand; validation, SQL and privacy controls run for real.

To type your own questions, get a [Gemini API key](https://aistudio.google.com/apikey) and set it as the environment variable `GEMINI_API_KEY`, or add it to `.streamlit/secrets.toml`, which Git ignores:

```toml
GEMINI_API_KEY = "your-key"
```

The [walkthrough notebook](notebooks/walkthrough.ipynb) explains each step and tries to break the system.

## Testing

```bash
pip install -r requirements-dev.txt
python -m pytest
```

The 69 automated tests need no API key. They compare published numbers with independent pandas calculations, and simulate a compromised AI that sends SQL injection, hidden columns and requests for one household's income.

**How well does the AI understand questions?**

| Version | Test set | Result |
|---|---|---|
| Prototype, first run | 18 questions | 16/18 |
| Prototype, after one prompt fix | The same 18 questions | 18/18 |
| This version | [25 new questions](evaluation/cases.py) | Not yet measured |

The 18/18 is not proof of general accuracy, because the prompt was corrected using those same questions. The prototype also used different data. To score this version on questions it has not seen, run `python evaluation/run_evaluation.py`.

## Limitations

- **This is a demonstration, not a certified privacy system.** It uses statistical disclosure control, not differential privacy. Someone asking many related questions could still learn something by comparing answers.
- **The question itself is sent to Google Gemini.** The app blocks text that looks like an ID, phone number or email, but it cannot recognize every kind of personal data, such as names.
- **The AI can misunderstand a question.** The app shows its interpretation and the SQL so that people can check them.
- It handles counts, percentages and averages, with up to two groupings. Maps stop at province level: smaller areas would leave groups too small to publish. It does not do trends or statistical inference.
- "Living conditions" is a simple score created for the demo, not an official poverty index.

## Project structure

```text
app.py                     Streamlit interface
consulta_segura/
  dictionary.py            The only description of the data the AI receives
  interpreter.py           Personal data check, prompt and Gemini call
  validator.py             Rebuilds the AI's request from allow-lists
  database.py              Parameterized SQL on a read-only connection
  privacy.py               The release gate
  engine.py                Runs the steps in order
  charts.py, maps.py       Charts and province map
data/, scripts/            Synthetic data, boundaries and the scripts that create them
evaluation/                New questions and scoring
tests/                     Automated tests
```

**Built with** Python, SQLite, pandas, Streamlit, Plotly, Google Gemini and pytest.

## About

Created by **Juan Carlos Pascual**. It began as my final project for an Artificial Intelligence course at UTESA, in the Dominican Republic, and was rebuilt with synthetic data for publication. It is an independent project, not affiliated with or endorsed by any institution.

[MIT License](LICENSE)
