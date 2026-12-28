"""Aegis — Ontology-Backed Cloud Data Governance & GDPR Compliance Router.

Run locally:
    streamlit run app.py
"""

from __future__ import annotations

import html

import pandas as pd
import streamlit as st

from src.mas import GovernanceMAS
from src.ontology import FIELD_CATALOG, REGIONS, STORAGE_TARGETS
from src.scenarios import SCENARIOS

st.set_page_config(
    page_title="Aegis — Data Governance Router",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ── Graphite dark theme & unslopped tokens ───────────────────────────────────
st.markdown(
    """
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600&family=JetBrains+Mono:wght@400;500&display=swap');

:root {
  --bg-sidebar: #0f0f10;
  --bg-page: #141415;
  --bg-card: #19191b;
  --bg-raised: #232325;
  --hairline: rgba(237, 237, 237, 0.08);
  --hairline-strong: rgba(237, 237, 237, 0.14);
  --text-primary: #ededed;
  --text-secondary: #a1a1a6;
  --text-muted: #85858b;
  --accent: #60a5fa;
  --ok: #4cc38a;
  --warn: #d99b38;
  --danger: #e5484d;
  --ease: cubic-bezier(0.22, 1, 0.36, 1);
}

html, body, [class*="css"] {
  font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif;
  color: var(--text-primary);
}
.stApp { background-color: var(--bg-page); }
section[data-testid="stSidebar"] {
  background-color: var(--bg-sidebar);
  border-right: 1px solid var(--hairline);
}
section[data-testid="stSidebar"] > div { padding-top: 24px; }
.block-container {
  max-width: 1280px;
  padding: 28px 32px 48px 32px;
}
header[data-testid="stHeader"] { background: transparent; }

.s-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding-bottom: 20px;
  margin-bottom: 24px;
  border-bottom: 1px solid var(--hairline);
}
.s-brand { display: flex; align-items: baseline; gap: 12px; }
.s-wordmark {
  font-size: 20px;
  font-weight: 600;
  letter-spacing: -0.01em;
  color: var(--text-primary);
}
.s-sub { font-size: 13px; color: var(--text-muted); }
.s-status {
  display: inline-flex;
  align-items: center;
  gap: 8px;
  font-family: 'JetBrains Mono', monospace;
  font-size: 12px;
  color: var(--text-secondary);
}
.s-dot {
  width: 8px;
  height: 8px;
  border-radius: 9999px;
  display: inline-block;
  flex-shrink: 0;
}

.s-kpi-grid {
  display: grid;
  grid-template-columns: repeat(4, minmax(0, 1fr));
  gap: 12px;
  margin-bottom: 20px;
}
@media (max-width: 900px) {
  .s-kpi-grid { grid-template-columns: repeat(2, minmax(0, 1fr)); }
}
.s-kpi {
  background: var(--bg-card);
  border: 1px solid var(--hairline);
  border-radius: 12px;
  padding: 16px 20px;
}
.s-kpi-label { font-size: 12px; color: var(--text-muted); margin-bottom: 8px; }
.s-kpi-value {
  font-size: 22px;
  font-weight: 500;
  color: var(--text-primary);
  font-variant-numeric: tabular-nums;
  display: flex;
  align-items: center;
  gap: 8px;
  line-height: 1.2;
}
.s-kpi-meta {
  font-family: 'JetBrains Mono', monospace;
  font-size: 12px;
  color: var(--text-secondary);
  margin-top: 6px;
}

/* Routing flow moment */
.s-panel {
  background: var(--bg-card);
  border: 1px solid var(--hairline);
  border-radius: 12px;
  padding: 20px;
  margin-bottom: 16px;
}
.s-panel-title { font-size: 14px; font-weight: 500; color: var(--text-primary); margin-bottom: 4px; }
.s-panel-caption { font-size: 13px; color: var(--text-muted); margin-bottom: 16px; }
.s-flow {
  display: grid;
  grid-template-columns: 1fr 24px 1fr 24px 1fr 24px 1fr;
  align-items: center;
  gap: 8px;
}
@media (max-width: 900px) {
  .s-flow { grid-template-columns: 1fr; }
  .s-arrow { display: none; }
}
.s-node {
  background: var(--bg-raised);
  border: 1px solid var(--hairline-strong);
  border-radius: 10px;
  padding: 14px 16px;
}
.s-node-role {
  font-family: 'JetBrains Mono', monospace;
  font-size: 11px;
  color: var(--text-muted);
  margin-bottom: 6px;
}
.s-node-name {
  font-size: 14px;
  font-weight: 500;
  color: var(--text-primary);
  display: flex;
  align-items: center;
  gap: 8px;
}
.s-node-meta {
  font-size: 12px;
  color: var(--text-secondary);
  margin-top: 4px;
}
.s-arrow {
  text-align: center;
  color: var(--text-muted);
  font-family: 'JetBrains Mono', monospace;
  font-size: 14px;
}

/* Proof trace rows */
.s-rule-row {
  display: grid;
  grid-template-columns: 44px 1fr 190px;
  gap: 12px;
  align-items: start;
  padding: 12px 14px;
  border-top: 1px solid var(--hairline);
}
.s-rule-row.matched {
  background: rgba(96, 165, 250, 0.06);
}
.s-rule-id {
  font-family: 'JetBrains Mono', monospace;
  font-size: 12px;
  color: var(--text-secondary);
}
.s-rule-expr {
  font-family: 'JetBrains Mono', monospace;
  font-size: 12px;
  color: var(--text-primary);
  margin-bottom: 4px;
}
.s-rule-exp {
  font-size: 13px;
  color: var(--text-secondary);
}
.s-rule-out {
  font-family: 'JetBrains Mono', monospace;
  font-size: 12px;
  text-align: right;
  color: var(--text-muted);
}

.s-divider { border-top: 1px solid var(--hairline); margin: 16px 0; }
.s-mono-meta {
  font-family: 'JetBrains Mono', monospace;
  font-size: 12px;
  color: var(--text-muted);
  font-variant-numeric: tabular-nums;
}

div.stButton > button[kind="primary"] {
  background-color: #ededed;
  color: #141415;
  border: 1px solid #ededed;
  border-radius: 8px;
  font-weight: 500;
  height: 36px;
}
div.stButton > button[kind="secondary"],
div.stDownloadButton > button {
  background-color: var(--bg-raised);
  color: var(--text-primary);
  border: 1px solid var(--hairline-strong);
  border-radius: 8px;
  font-weight: 500;
  height: 36px;
}
div[data-baseweb="tab-list"] {
  gap: 20px;
  border-bottom: 1px solid var(--hairline);
  margin-bottom: 16px;
}
button[data-baseweb="tab"] {
  font-size: 13px !important;
  font-weight: 500 !important;
  color: var(--text-muted) !important;
  padding: 8px 0 !important;
}
button[data-baseweb="tab"][aria-selected="true"] {
  color: var(--text-primary) !important;
}
</style>
""",
    unsafe_allow_html=True,
)


def _esc(val: object) -> str:
    return html.escape(str(val))


def _risk_color(level: str) -> str:
    return {
        "Critical": "#e5484d",
        "High": "#d99b38",
        "Medium": "#60a5fa",
        "Low": "#4cc38a",
    }.get(level, "#85858b")


# ── Sidebar Controls ─────────────────────────────────────────────────────────
with st.sidebar:
    st.markdown('<div class="s-wordmark" style="margin-bottom:4px;">Aegis</div>', unsafe_allow_html=True)
    st.markdown('<div class="s-sub" style="margin-bottom:24px;">Data governance router</div>', unsafe_allow_html=True)

    scenario_key = st.selectbox(
        "Scenario preset",
        options=list(SCENARIOS.keys()),
        format_func=lambda k: f"{SCENARIOS[k].tag} · {SCENARIOS[k].title}",
    )
    scenario = SCENARIOS[scenario_key]

    st.markdown('<div class="s-divider"></div>', unsafe_allow_html=True)

    dataset_id = st.text_input("Dataset ID", value=scenario.dataset_id, key=f"ds_{scenario_key}")
    selected_fields = st.multiselect(
        "Schema fields",
        options=list(FIELD_CATALOG.keys()),
        default=scenario.fields,
        key=f"fields_{scenario_key}",
        help="Toggle fields to see OWL classification and compliance routing update live.",
    )
    col_r1, col_r2 = st.columns(2)
    with col_r1:
        origin_region = st.selectbox(
            "Origin",
            options=list(REGIONS),
            index=REGIONS.index(scenario.origin_region),
            key=f"orig_{scenario_key}",
        )
    with col_r2:
        target_region = st.selectbox(
            "Target",
            options=list(REGIONS),
            index=REGIONS.index(scenario.target_region),
            key=f"tgt_{scenario_key}",
        )

    encryption_at_rest = st.checkbox(
        "Encryption at rest enabled",
        value=scenario.encryption_at_rest,
        key=f"enc_{scenario_key}",
    )
    has_consent = st.checkbox(
        "Lawful basis / consent recorded",
        value=scenario.has_consent,
        key=f"con_{scenario_key}",
    )

    st.markdown('<div class="s-divider"></div>', unsafe_allow_html=True)
    st.markdown(
        '<div class="s-mono-meta">Engine: Owlready2 + rdflib<br>Reasoner: Pure Python (no Java/Pellet)<br>LLM API: None required</div>',
        unsafe_allow_html=True,
    )


# ── Execute Mesa + Ontology pipeline deterministically ───────────────────────
mas = GovernanceMAS(
    dataset_id=dataset_id.strip() or "unnamed_dataset",
    field_names=selected_fields,
    origin_region=origin_region,
    target_region=target_region,
    encryption_at_rest=encryption_at_rest,
    has_consent=has_consent,
)
decision = mas.run_pipeline()
target_meta = STORAGE_TARGETS[decision.assigned_target]
verdict_color = "#4cc38a" if decision.verdict == "ROUTED" else "#e5484d"


# ── Header ───────────────────────────────────────────────────────────────────
st.markdown(
    f"""
<div class="s-header">
  <div class="s-brand">
    <span class="s-wordmark">Aegis</span>
    <span class="s-sub">Ontology-backed GDPR &amp; cloud data governance</span>
  </div>
  <div class="s-status">
    <span class="s-dot" style="background:{verdict_color};"></span>
    <span>{_esc(decision.verdict)} · {_esc(decision.matched_rule_id)}</span>
  </div>
</div>
""",
    unsafe_allow_html=True,
)


# ── KPI Strip ────────────────────────────────────────────────────────────────
classes_display = ", ".join(decision.inferred_classes)
st.markdown(
    f"""
<div class="s-kpi-grid">
  <div class="s-kpi">
    <div class="s-kpi-label">Compliance verdict</div>
    <div class="s-kpi-value"><span class="s-dot" style="background:{verdict_color};"></span>{_esc(decision.verdict)}</div>
    <div class="s-kpi-meta">Rule {_esc(decision.matched_rule_id)} triggered</div>
  </div>
  <div class="s-kpi">
    <div class="s-kpi-label">Assigned target</div>
    <div class="s-kpi-value" style="font-size:18px;">{_esc(decision.assigned_target)}</div>
    <div class="s-kpi-meta">Region: {_esc(target_meta['region'])}</div>
  </div>
  <div class="s-kpi">
    <div class="s-kpi-label">Risk level</div>
    <div class="s-kpi-value"><span class="s-dot" style="background:{_risk_color(decision.risk_level)};"></span>{_esc(decision.risk_level)}</div>
    <div class="s-kpi-meta">{len(selected_fields)} schema field(s)</div>
  </div>
  <div class="s-kpi">
    <div class="s-kpi-label">Inferred class</div>
    <div class="s-kpi-value" style="font-size:16px;">{_esc(decision.inferred_classes[0])}</div>
    <div class="s-kpi-meta">{_esc(classes_display)}</div>
  </div>
</div>
""",
    unsafe_allow_html=True,
)


# ── Tabs ─────────────────────────────────────────────────────────────────────
tab_proof, tab_bus, tab_export = st.tabs(
    ["Routing and proof", "Message bus", "OWL / RDF export"]
)

with tab_proof:
    node_border = "rgba(229,72,77,0.45)" if decision.verdict == "BLOCKED" else "rgba(76,195,138,0.45)"
    st.markdown(
        f"""
<div class="s-panel">
  <div class="s-panel-title">Semantic agent pipeline</div>
  <div class="s-panel-caption">{_esc(decision.reason)}</div>
  <div class="s-flow">
    <div class="s-node">
      <div class="s-node-role">ProducerAgent</div>
      <div class="s-node-name">{_esc(mas.dataset_id)}</div>
      <div class="s-node-meta">{_esc(origin_region)} → {_esc(target_region)} · {len(selected_fields)} field(s)</div>
    </div>
    <div class="s-arrow">→</div>
    <div class="s-node">
      <div class="s-node-role">PolicyDispatcher</div>
      <div class="s-node-name">Rule {_esc(decision.matched_rule_id)}</div>
      <div class="s-node-meta">{_esc(decision.inferred_classes[0])}</div>
    </div>
    <div class="s-arrow">→</div>
    <div class="s-node" style="border-color:{node_border};">
      <div class="s-node-role">StorageAgent</div>
      <div class="s-node-name"><span class="s-dot" style="background:{verdict_color};"></span>{_esc(target_meta['label'])}</div>
      <div class="s-node-meta">{_esc(decision.assigned_target)}</div>
    </div>
    <div class="s-arrow">→</div>
    <div class="s-node">
      <div class="s-node-role">AuditorAgent</div>
      <div class="s-node-name">AuditVerdict</div>
      <div class="s-node-meta">Recorded in ontology</div>
    </div>
  </div>
</div>
""",
        unsafe_allow_html=True,
    )

    rule_rows = []
    for r in decision.trace:
        cls = "s-rule-row matched" if r.matched else "s-rule-row"
        out_color = verdict_color if r.matched else "#85858b"
        rule_rows.append(
            f"""
<div class="{cls}">
  <div class="s-rule-id">{_esc(r.rule_id)}</div>
  <div>
    <div class="s-rule-expr">{_esc(r.expression)}</div>
    <div class="s-rule-exp">{_esc(r.explanation)}</div>
  </div>
  <div class="s-rule-out" style="color:{out_color};">{_esc(r.outcome)}</div>
</div>"""
        )
    st.markdown(
        f"""
<div class="s-panel" style="padding-bottom:8px;">
  <div class="s-panel-title">Compliance rule proof trace</div>
  <div class="s-panel-caption">Prioritized deterministic rule evaluation with auditable proof chain (zero JVM dependency)</div>
  {"".join(rule_rows)}
</div>
""",
        unsafe_allow_html=True,
    )

with tab_bus:
    st.markdown('<div class="s-panel-title" style="margin-bottom:4px;">Ontology-backed message bus</div>', unsafe_allow_html=True)
    st.markdown(
        '<div class="s-panel-caption">Messages exchanged across Mesa agents during this ingestion run</div>',
        unsafe_allow_html=True,
    )
    bus_df = pd.DataFrame(
        [
            {
                "Step": m.step,
                "Type": m.mtype,
                "Sender": m.sender,
                "Receiver": m.receiver,
                "Dataset": m.dataset_id,
                "Summary": m.summary,
            }
            for m in mas.messages
        ]
    )
    st.dataframe(bus_df, width="stretch", hide_index=True)

with tab_export:
    st.markdown('<div class="s-panel-title" style="margin-bottom:4px;">Serialized OWL / RDF ontology</div>', unsafe_allow_html=True)
    turtle = mas.onto_mgr.export_turtle()
    owl_xml = mas.onto_mgr.export_rdfxml()
    triple_cnt = mas.onto_mgr.triple_count()
    st.markdown(
        f'<div class="s-panel-caption">Live graph exported via Owlready2 and rdflib · {triple_cnt} RDF triples</div>',
        unsafe_allow_html=True,
    )

    c1, c2 = st.columns(2)
    with c1:
        st.download_button(
            "Download Turtle (.ttl)",
            data=turtle,
            file_name=f"{mas.dataset_id}.ttl",
            mime="text/turtle",
        )
    with c2:
        st.download_button(
            "Download OWL RDF/XML (.owl)",
            data=owl_xml,
            file_name=f"{mas.dataset_id}.owl",
            mime="application/rdf+xml",
        )

    st.code(turtle[:4000], language="turtle")
