# Aegis — Ontology-Backed Cloud Data Governance & GDPR Router

Aegis combines an **Owlready2 OWL ontology**, a **pure-Python prioritized rule engine**, and a **Mesa 3.5** multi-agent pipeline to classify incoming datasets and deterministically route—or block—pipelines according to GDPR, PCI-DSS, and healthcare residency policies.

## Pipeline Architecture

![Aegis Architecture](assets/architecture.png)

`ProducerAgent` (`IngestRequest`) → `PolicyDispatcherAgent` (OWL classification + rules `R1`–`R8`) → `StorageAgent` (`eu-pii-vault`, `pci-vault`, `hipaa-vault`, `analytics-lake`, or `quarantine-blocked`) → `AuditorAgent` (`AuditVerdict`).

## Key Engineering Highlights

- **Real OWL Axioms & RDF Serialization:** Models `Dataset`, `DataField` subclasses, `StorageTarget`, and semantic messages with `equivalent_to` axioms; exports valid **Turtle (`.ttl`)** and **RDF/XML (`.owl`)** via `rdflib` (`207–208` triples per run).
- **Zero-JVM Deterministic Reasoning:** Pure-Python rule evaluator eliminates Java/Pellet runtime fragility while guaranteeing 100% reproducible, hallucination-free decisions.
- **Auditable Proof Chains:** Every verdict cites the exact matched rule (`R1`–`R8`), declarative expression, inferred classes, and full agent message bus history.
- **Live Schema Sandbox:** Toggle dataset fields, origin/target regions (`EU`, `UK`, `US`, `APAC`), encryption at rest, and lawful consent in the sidebar to observe policy changes instantly.

## Quickstart

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
pytest -v
streamlit run app.py
```

## Deployment

Zero external API keys or JVM dependencies required. Deploy directly on Streamlit Community Cloud with **Main file path** set to `app.py`, or build the included `Dockerfile`.
