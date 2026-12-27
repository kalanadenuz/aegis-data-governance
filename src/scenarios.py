"""Realistic cloud data-governance & GDPR ingestion scenarios."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class GovernanceScenario:
    key: str
    tag: str
    title: str
    description: str
    dataset_id: str
    fields: list[str]
    origin_region: str
    target_region: str
    encryption_at_rest: bool
    has_consent: bool


SCENARIOS: dict[str, GovernanceScenario] = {
    "eu_customer_pii": GovernanceScenario(
        key="eu_customer_pii",
        tag="ING-101",
        title="EU Customer Signup Stream",
        description="Encrypted EU registration events with documented GDPR consent.",
        dataset_id="eu_signups_v3",
        fields=["email", "full_name", "ip_address"],
        origin_region="EU",
        target_region="EU",
        encryption_at_rest=True,
        has_consent=True,
    ),
    "cross_border_violation": GovernanceScenario(
        key="cross_border_violation",
        tag="ING-102",
        title="Cross-Border PII to US Lake",
        description="EU user profiles attempting direct replication into a US analytics region.",
        dataset_id="eu_crm_export_us",
        fields=["email", "national_id"],
        origin_region="EU",
        target_region="US",
        encryption_at_rest=True,
        has_consent=True,
    ),
    "pci_payments": GovernanceScenario(
        key="pci_payments",
        tag="ING-103",
        title="Checkout Payment Ledger",
        description="Card PAN and IBAN settlement records routed to tokenized vault.",
        dataset_id="checkout_settlement_q4",
        fields=["card_pan", "iban", "email"],
        origin_region="EU",
        target_region="EU",
        encryption_at_rest=True,
        has_consent=True,
    ),
    "clinical_health": GovernanceScenario(
        key="clinical_health",
        tag="ING-104",
        title="Clinical Diagnostics Feed",
        description="Special-category ICD-10 diagnosis codes with verified patient consent.",
        dataset_id="clinical_intake_batch",
        fields=["diagnosis_code", "full_name"],
        origin_region="UK",
        target_region="EU",
        encryption_at_rest=True,
        has_consent=True,
    ),
    "anonymized_telemetry": GovernanceScenario(
        key="anonymized_telemetry",
        tag="ING-105",
        title="Anonymized Product Telemetry",
        description="One-way hashed events and regional aggregates cleared for global analytics.",
        dataset_id="app_telemetry_agg",
        fields=["hashed_event_id", "region_aggregate"],
        origin_region="EU",
        target_region="US",
        encryption_at_rest=True,
        has_consent=True,
    ),
}
