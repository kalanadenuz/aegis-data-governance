# Aegis — Ontology-Backed Cloud Data Governance & GDPR Compliance Router

A standalone, production-grade upgrade of **Lab 03** (*Complex Systems and Agent Technology*). Transforms the lecture's `Agent Ontology.ipynb` (Mesa + Owlready2 + SWRL) into a deterministic, auditable **GDPR & Cloud Data Governance Router** with **zero Java/Pellet crash** and **zero LLM API dependency**.

## Mapping from Lab 03

| Lecture Concept | Aegis Upgrade | Purpose |
|---|---|---|
| `Pizza` / `Topping` / `VegetarianPizza` | `Dataset` / `DataField` / `RestrictedPIIDataset` / `FinancialDataset` / `HealthDataset` / `AnonymizedDataset` | Real OWL `equivalent_to` classification |
| `CustomerAgent` | `ProducerAgent` | Submits `IngestRequest` into the ontology |
| `DispatcherAgent` | `PolicyDispatcherAgent` | Evaluates prioritized SWRL-style rules (`R1`–`R8`) |
| `ChefVeg` / `ChefAll` | `StorageAgent`s | `eu-pii-vault`, `pci-vault`, `hipaa-vault`, `analytics-lake`, `quarantine-blocked` |
| `CourierAgent` | `AuditorAgent` | Persists immutable `AuditVerdict` individuals in the ontology |
| Pellet/Java reasoner | Pure-Python rule engine | Eliminates `UnsupportedClassVersionError` and provides exact proof traces |

## Key Features

- **Deterministic & auditable:** Every routing or blocking decision cites the exact rule ID (`R1`–`R8`), SWRL-style expression, and inferred OWL classes.
- **Interactive schema editor:** Toggle fields, origin/target regions, encryption, and consent in the sidebar to see compliance verdicts update live.
- **Real OWL / RDF export:** Download live **Turtle (`.ttl`)** and **RDF/XML (`.owl`)** artifacts generated with `owlready2` and `rdflib`.
- **Zero API keys, $0 forever hosting:** Runs purely in Python — no Ollama or cloud LLM APIs needed.

## Run Locally

```bash
cd data-governance-router
uv venv .venv && source .venv/bin/activate
uv pip install -r requirements.txt

pytest -v
streamlit run app.py
```

## Deploy Live Free (Streamlit Community Cloud)

1. Push `data-governance-router/` to a public GitHub repository.
2. Open [share.streamlit.io](https://share.streamlit.io), pick the repo, and set **Main file path** to `app.py`.
3. Click **Deploy** — zero secrets or API keys required.
