"""Declarative SWRL-style compliance rules with auditable proof traces."""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(frozen=True)
class RuleEvaluation:
    rule_id: str
    expression: str
    matched: bool
    outcome: str
    explanation: str


@dataclass
class GovernanceDecision:
    dataset_id: str
    inferred_classes: list[str]
    verdict: str  # "ROUTED" | "BLOCKED"
    assigned_target: str
    matched_rule_id: str
    risk_level: str  # "Low" | "Medium" | "High" | "Critical"
    reason: str
    trace: list[RuleEvaluation] = field(default_factory=list)


def evaluate_governance_rules(
    dataset_id: str,
    inferred_classes: list[str],
    origin_region: str,
    requested_target_region: str,
    encryption_at_rest: bool,
    has_consent: bool,
    field_names: list[str],
) -> GovernanceDecision:
    """Evaluate prioritized SWRL-equivalent rules deterministically with zero Java dependency."""
    is_sensitive = any(
        c in inferred_classes
        for c in ("HealthDataset", "FinancialDataset", "RestrictedPIIDataset")
    )
    is_cross_border_eu = (
        origin_region in ("EU", "UK") and requested_target_region not in ("EU", "UK")
    )

    trace: list[RuleEvaluation] = []

    # R1: Unclassified empty schema
    empty_match = len(field_names) == 0
    trace.append(
        RuleEvaluation(
            rule_id="R1",
            expression="Dataset(?d) ^ noFields(?d) -> Quarantine(?d)",
            matched=empty_match,
            outcome="BLOCKED -> quarantine-blocked" if empty_match else "skipped",
            explanation="Empty or unclassified schemas cannot bypass data classification.",
        )
    )
    if empty_match:
        return GovernanceDecision(
            dataset_id=dataset_id,
            inferred_classes=inferred_classes,
            verdict="BLOCKED",
            assigned_target="quarantine-blocked",
            matched_rule_id="R1",
            risk_level="High",
            reason="Dataset contains no declared schema fields for classification.",
            trace=trace,
        )

    # R2: Unencrypted sensitive data
    unenc_match = is_sensitive and not encryption_at_rest
    trace.append(
        RuleEvaluation(
            rule_id="R2",
            expression="SensitiveDataset(?d) ^ encryptionAtRest(?d, false) -> Block(?d)",
            matched=unenc_match,
            outcome="BLOCKED -> quarantine-blocked" if unenc_match else "skipped",
            explanation="Sensitive data (PII, Financial, Health) must be encrypted at rest.",
        )
    )
    if unenc_match:
        return GovernanceDecision(
            dataset_id=dataset_id,
            inferred_classes=inferred_classes,
            verdict="BLOCKED",
            assigned_target="quarantine-blocked",
            matched_rule_id="R2",
            risk_level="Critical",
            reason="Sensitive dataset violates mandatory encryption-at-rest policy.",
            trace=trace,
        )

    # R3: Missing lawful consent for sensitive dataset
    consent_match = is_sensitive and not has_consent
    trace.append(
        RuleEvaluation(
            rule_id="R3",
            expression="SensitiveDataset(?d) ^ hasConsent(?d, false) -> Block(?d)",
            matched=consent_match,
            outcome="BLOCKED -> quarantine-blocked" if consent_match else "skipped",
            explanation="GDPR Art. 6 requires documented consent or lawful basis before ingesting sensitive records.",
        )
    )
    if consent_match:
        return GovernanceDecision(
            dataset_id=dataset_id,
            inferred_classes=inferred_classes,
            verdict="BLOCKED",
            assigned_target="quarantine-blocked",
            matched_rule_id="R3",
            risk_level="Critical",
            reason="Sensitive ingestion blocked due to missing lawful basis / consent.",
            trace=trace,
        )

    # R4: EU/UK cross-border transfer block for sensitive datasets
    xborder_match = is_sensitive and is_cross_border_eu
    trace.append(
        RuleEvaluation(
            rule_id="R4",
            expression="SensitiveDataset(?d) ^ originRegion(?d, EU|UK) ^ targetRegion(?d, US|APAC) -> Block(?d)",
            matched=xborder_match,
            outcome="BLOCKED -> quarantine-blocked" if xborder_match else "skipped",
            explanation="GDPR Chapter V blocks sensitive EU/UK data from routing to non-adequate regions without SCCs.",
        )
    )
    if xborder_match:
        return GovernanceDecision(
            dataset_id=dataset_id,
            inferred_classes=inferred_classes,
            verdict="BLOCKED",
            assigned_target="quarantine-blocked",
            matched_rule_id="R4",
            risk_level="Critical",
            reason=f"Cross-border transfer from {origin_region} to {requested_target_region} violates residency policy.",
            trace=trace,
        )

    # R5: Special-category Health data routing
    health_match = "HealthDataset" in inferred_classes
    trace.append(
        RuleEvaluation(
            rule_id="R5",
            expression="HealthDataset(?d) -> assignedTarget(?d, hipaa-vault)",
            matched=health_match,
            outcome="ROUTED -> hipaa-vault" if health_match else "skipped",
            explanation="GDPR Art. 9 special-category health data must reside in the Health Data Enclave.",
        )
    )
    if health_match:
        return GovernanceDecision(
            dataset_id=dataset_id,
            inferred_classes=inferred_classes,
            verdict="ROUTED",
            assigned_target="hipaa-vault",
            matched_rule_id="R5",
            risk_level="High",
            reason="Special-category health fields detected; routed to isolated Health Data Enclave.",
            trace=trace,
        )

    # R6: Financial / PCI data routing
    fin_match = "FinancialDataset" in inferred_classes
    trace.append(
        RuleEvaluation(
            rule_id="R6",
            expression="FinancialDataset(?d) -> assignedTarget(?d, pci-vault)",
            matched=fin_match,
            outcome="ROUTED -> pci-vault" if fin_match else "skipped",
            explanation="Payment card and banking identifiers require the HSM-backed PCI-DSS Tokenized Vault.",
        )
    )
    if fin_match:
        return GovernanceDecision(
            dataset_id=dataset_id,
            inferred_classes=inferred_classes,
            verdict="ROUTED",
            assigned_target="pci-vault",
            matched_rule_id="R6",
            risk_level="High",
            reason="Financial identifiers detected; routed to PCI-DSS Tokenized Vault.",
            trace=trace,
        )

    # R7: Restricted PII routing
    pii_match = "RestrictedPIIDataset" in inferred_classes
    trace.append(
        RuleEvaluation(
            rule_id="R7",
            expression="RestrictedPIIDataset(?d) -> assignedTarget(?d, eu-pii-vault)",
            matched=pii_match,
            outcome="ROUTED -> eu-pii-vault" if pii_match else "skipped",
            explanation="Personal identifiers are routed to the EU Encrypted PII Vault with strict RBAC.",
        )
    )
    if pii_match:
        return GovernanceDecision(
            dataset_id=dataset_id,
            inferred_classes=inferred_classes,
            verdict="ROUTED",
            assigned_target="eu-pii-vault",
            matched_rule_id="R7",
            risk_level="Medium",
            reason="PII fields detected with valid consent and encryption; routed to EU PII Vault.",
            trace=trace,
        )

    # R8: Anonymized public-safe analytics routing
    trace.append(
        RuleEvaluation(
            rule_id="R8",
            expression="AnonymizedDataset(?d) -> assignedTarget(?d, analytics-lake)",
            matched=True,
            outcome="ROUTED -> analytics-lake",
            explanation="No PII, financial, or health fields present; safe for Global Analytics Lake.",
        )
    )
    return GovernanceDecision(
        dataset_id=dataset_id,
        inferred_classes=inferred_classes,
        verdict="ROUTED",
        assigned_target="analytics-lake",
        matched_rule_id="R8",
        risk_level="Low",
        reason="Dataset contains only anonymized fields; cleared for Global Analytics Lake.",
        trace=trace,
    )
