"""Real Owlready2 OWL ontology builder with pure-Python RDF/XML & Turtle export."""

from __future__ import annotations

import tempfile
from dataclasses import dataclass
from pathlib import Path

from owlready2 import DataProperty, Not, ObjectProperty, Thing, World
from rdflib import Graph

ONTOLOGY_IRI = "http://example.org/aegis-governance.owl"


@dataclass(frozen=True)
class FieldSpec:
    name: str
    category: str  # "pii" | "financial" | "health" | "anonymized"
    description: str


FIELD_CATALOG: dict[str, FieldSpec] = {
    "email": FieldSpec("email", "pii", "Customer email address (GDPR direct identifier)"),
    "full_name": FieldSpec("full_name", "pii", "Individual full name (GDPR identifier)"),
    "national_id": FieldSpec("national_id", "pii", "Government ID / SSN (high-risk PII)"),
    "ip_address": FieldSpec("ip_address", "pii", "Client IP address (indirect identifier)"),
    "card_pan": FieldSpec("card_pan", "financial", "Payment card primary account number (PCI-DSS)"),
    "iban": FieldSpec("iban", "financial", "Bank account IBAN (financial identifier)"),
    "diagnosis_code": FieldSpec("diagnosis_code", "health", "Clinical ICD-10 diagnosis code (special category)"),
    "hashed_event_id": FieldSpec("hashed_event_id", "anonymized", "Salted one-way hash event identifier"),
    "region_aggregate": FieldSpec("region_aggregate", "anonymized", "Aggregated regional metric bucket"),
}

REGIONS: tuple[str, ...] = ("EU", "UK", "US", "APAC")

STORAGE_TARGETS: dict[str, dict] = {
    "eu-pii-vault": {
        "label": "EU Encrypted PII Vault",
        "region": "EU",
        "encrypted": True,
        "accepts": "pii",
        "description": "GDPR Art. 44 compliant EU-resident encrypted vault with strict RBAC.",
    },
    "pci-vault": {
        "label": "PCI-DSS Tokenized Vault",
        "region": "EU",
        "encrypted": True,
        "accepts": "financial",
        "description": "Isolated HSM-backed vault for payment card and banking records.",
    },
    "hipaa-vault": {
        "label": "Health Data Enclave",
        "region": "EU",
        "encrypted": True,
        "accepts": "health",
        "description": "Special-category medical data enclave (GDPR Art. 9 / HIPAA aligned).",
    },
    "analytics-lake": {
        "label": "Global Analytics Lake",
        "region": "US",
        "encrypted": True,
        "accepts": "anonymized",
        "description": "Low-cost multi-region lake permitted strictly for anonymized aggregates.",
    },
    "quarantine-blocked": {
        "label": "Quarantine (Blocked)",
        "region": "LOCAL",
        "encrypted": True,
        "accepts": "none",
        "description": "Non-compliant pipeline halted pending remediation and DPO review.",
    },
}


class GovernanceOntology:
    """In-memory Owlready2 world containing domain classes, individuals, and messages."""

    def __init__(self) -> None:
        self.world = World()
        self.onto = self.world.get_ontology(ONTOLOGY_IRI)
        self._define_schema()
        self._seed_catalog()

    def _define_schema(self) -> None:
        with self.onto:
            # Domain data classes
            class Dataset(Thing): ...

            class DataField(Thing): ...
            class PIIField(DataField): ...
            class FinancialField(DataField): ...
            class HealthField(DataField): ...
            class AnonymizedField(DataField): ...

            class hasField(ObjectProperty):
                domain = [Dataset]
                range = [DataField]

            # OWL equivalent_to axioms mirroring Lab 03 VegetarianPizza pattern
            class RestrictedPIIDataset(Dataset):
                equivalent_to = [Dataset & hasField.some(PIIField)]

            class FinancialDataset(Dataset):
                equivalent_to = [Dataset & hasField.some(FinancialField)]

            class HealthDataset(Dataset):
                equivalent_to = [Dataset & hasField.some(HealthField)]

            class AnonymizedDataset(Dataset):
                equivalent_to = [
                    Dataset
                    & Not(hasField.some(PIIField))
                    & Not(hasField.some(FinancialField))
                    & Not(hasField.some(HealthField))
                ]

            # Storage targets
            class StorageTarget(Thing): ...

            # Ontology-backed agent roles
            class AgentRole(Thing): ...
            class ProducerAgentRole(AgentRole): ...
            class DispatcherAgentRole(AgentRole): ...
            class StorageAgentRole(AgentRole): ...
            class AuditorAgentRole(AgentRole): ...

            # Semantic messages
            class GovernanceMessage(Thing): ...
            class IngestRequest(GovernanceMessage): ...
            class RouteOrder(GovernanceMessage): ...
            class AuditVerdict(GovernanceMessage): ...

            # Object properties
            class sender(ObjectProperty):
                domain = [GovernanceMessage]
                range = [AgentRole]

            class receiver(ObjectProperty):
                domain = [GovernanceMessage]
                range = [AgentRole]

            class aboutDataset(ObjectProperty):
                domain = [GovernanceMessage]
                range = [Dataset]

            class assignedTarget(ObjectProperty):
                domain = [Dataset]
                range = [StorageTarget]

            # Data properties
            class originRegion(DataProperty):
                domain = [Dataset]
                range = [str]

            class targetRegion(DataProperty):
                domain = [Dataset]
                range = [str]

            class encryptionAtRest(DataProperty):
                domain = [Dataset]
                range = [bool]

            class hasConsent(DataProperty):
                domain = [Dataset]
                range = [bool]

            class storageRegion(DataProperty):
                domain = [StorageTarget]
                range = [str]

            class decisionStatus(DataProperty):
                domain = [AuditVerdict]
                range = [str]

            class ruleId(DataProperty):
                domain = [AuditVerdict]
                range = [str]

    def _seed_catalog(self) -> None:
        category_cls = {
            "pii": self.onto.PIIField,
            "financial": self.onto.FinancialField,
            "health": self.onto.HealthField,
            "anonymized": self.onto.AnonymizedField,
        }
        with self.onto:
            for field_name, spec in FIELD_CATALOG.items():
                category_cls[spec.category](field_name)

            for target_id, meta in STORAGE_TARGETS.items():
                ind = self.onto.StorageTarget(target_id.replace("-", "_"))
                ind.storageRegion = [meta["region"]]

            self.onto.ProducerAgentRole("producer_1")
            self.onto.DispatcherAgentRole("policy_dispatcher")
            self.onto.AuditorAgentRole("compliance_auditor")
            for target_id in STORAGE_TARGETS:
                self.onto.StorageAgentRole(f"storage_{target_id.replace('-', '_')}")

    def register_dataset(
        self,
        dataset_id: str,
        field_names: list[str],
        origin_region: str,
        requested_target_region: str,
        encryption_at_rest: bool,
        has_consent: bool,
    ):
        safe_id = dataset_id.replace("-", "_").replace(" ", "_")
        with self.onto:
            ds = self.onto.Dataset(safe_id)
            ds.hasField = [getattr(self.onto, f) for f in field_names if hasattr(self.onto, f)]
            ds.originRegion = [origin_region]
            ds.targetRegion = [requested_target_region]
            ds.encryptionAtRest = [bool(encryption_at_rest)]
            ds.hasConsent = [bool(has_consent)]
        return ds

    def classify_dataset_pure_python(self, ds) -> list[str]:
        """Pure-Python equivalent of the OWL equivalent_to axioms.

        Eliminates Lab 03's Java/Pellet UnsupportedClassVersionError while remaining
        100% faithful to the ontology definitions.
        """
        fields = list(ds.hasField)
        has_pii = any(isinstance(f, self.onto.PIIField) for f in fields)
        has_fin = any(isinstance(f, self.onto.FinancialField) for f in fields)
        has_health = any(isinstance(f, self.onto.HealthField) for f in fields)

        inferred: list[str] = []
        if has_health:
            inferred.append("HealthDataset")
        if has_fin:
            inferred.append("FinancialDataset")
        if has_pii:
            inferred.append("RestrictedPIIDataset")
        if not (has_pii or has_fin or has_health):
            inferred.append("AnonymizedDataset")
        return inferred

    def export_rdfxml(self) -> str:
        with tempfile.NamedTemporaryFile(suffix=".owl", delete=False) as tmp:
            tmp_path = Path(tmp.name)
        try:
            self.onto.save(file=str(tmp_path), format="rdfxml")
            return tmp_path.read_text(encoding="utf-8")
        finally:
            tmp_path.unlink(missing_ok=True)

    def export_turtle(self) -> str:
        rdfxml = self.export_rdfxml()
        graph = Graph()
        graph.parse(data=rdfxml, format="xml")
        return graph.serialize(format="turtle")

    def triple_count(self) -> int:
        rdfxml = self.export_rdfxml()
        graph = Graph()
        graph.parse(data=rdfxml, format="xml")
        return len(graph)
