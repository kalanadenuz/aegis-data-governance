"""Unit tests for Aegis ontology classification, rule engine, Mesa MAS, and RDF export."""

from __future__ import annotations

from src.mas import GovernanceMAS
from src.scenarios import SCENARIOS


def test_eu_pii_routed_to_eu_vault():
    sc = SCENARIOS["eu_customer_pii"]
    mas = GovernanceMAS(
        dataset_id=sc.dataset_id,
        field_names=sc.fields,
        origin_region=sc.origin_region,
        target_region=sc.target_region,
        encryption_at_rest=sc.encryption_at_rest,
        has_consent=sc.has_consent,
    )
    decision = mas.run_pipeline()
    assert decision.verdict == "ROUTED"
    assert decision.assigned_target == "eu-pii-vault"
    assert decision.matched_rule_id == "R7"
    assert "RestrictedPIIDataset" in decision.inferred_classes
    assert mas.completed is True


def test_cross_border_eu_pii_to_us_is_blocked():
    sc = SCENARIOS["cross_border_violation"]
    mas = GovernanceMAS(
        dataset_id=sc.dataset_id,
        field_names=sc.fields,
        origin_region=sc.origin_region,
        target_region=sc.target_region,
        encryption_at_rest=sc.encryption_at_rest,
        has_consent=sc.has_consent,
    )
    decision = mas.run_pipeline()
    assert decision.verdict == "BLOCKED"
    assert decision.assigned_target == "quarantine-blocked"
    assert decision.matched_rule_id == "R4"
    assert decision.risk_level == "Critical"


def test_unencrypted_or_no_consent_sensitive_data_is_blocked():
    mas_unenc = GovernanceMAS("ds1", ["email"], "EU", "EU", encryption_at_rest=False, has_consent=True)
    d1 = mas_unenc.run_pipeline()
    assert d1.verdict == "BLOCKED"
    assert d1.matched_rule_id == "R2"

    mas_noconsent = GovernanceMAS("ds2", ["card_pan"], "EU", "EU", encryption_at_rest=True, has_consent=False)
    d2 = mas_noconsent.run_pipeline()
    assert d2.verdict == "BLOCKED"
    assert d2.matched_rule_id == "R3"


def test_pci_health_and_anonymized_routing():
    pci = SCENARIOS["pci_payments"]
    assert GovernanceMAS(pci.dataset_id, pci.fields, pci.origin_region, pci.target_region).run_pipeline().assigned_target == "pci-vault"

    health = SCENARIOS["clinical_health"]
    assert GovernanceMAS(health.dataset_id, health.fields, health.origin_region, health.target_region).run_pipeline().assigned_target == "hipaa-vault"

    anon = SCENARIOS["anonymized_telemetry"]
    d_anon = GovernanceMAS(anon.dataset_id, anon.fields, anon.origin_region, anon.target_region).run_pipeline()
    assert d_anon.verdict == "ROUTED"
    assert d_anon.assigned_target == "analytics-lake"
    assert "AnonymizedDataset" in d_anon.inferred_classes


def test_empty_schema_is_quarantined():
    d = GovernanceMAS("empty_ds", [], "EU", "EU").run_pipeline()
    assert d.verdict == "BLOCKED"
    assert d.matched_rule_id == "R1"


def test_owl_and_turtle_export_without_java():
    sc = SCENARIOS["eu_customer_pii"]
    mas = GovernanceMAS(sc.dataset_id, sc.fields, sc.origin_region, sc.target_region)
    mas.run_pipeline()
    ttl = mas.onto_mgr.export_turtle()
    owl = mas.onto_mgr.export_rdfxml()
    assert "RestrictedPIIDataset" in ttl
    assert "eu_pii_vault" in ttl
    assert "RDF" in owl
    assert mas.onto_mgr.triple_count() > 30
