"""Mesa 3.x ontology-backed multi-agent governance router.

Maps Lab 03's PizzaMAS directly to Cloud Data Governance:
- CustomerAgent   -> ProducerAgent      (submits IngestRequest)
- DispatcherAgent -> PolicyDispatcher   (runs OWL classification + SWRL-style rules)
- ChefAgent       -> StorageAgent       (validates target policy and accepts/blocks dataset)
- CourierAgent    -> AuditorAgent       (records immutable AuditVerdict message in ontology)
"""

from __future__ import annotations

from dataclasses import dataclass

from mesa import Agent, Model

from src.ontology import STORAGE_TARGETS, GovernanceOntology
from src.rules import GovernanceDecision, evaluate_governance_rules


@dataclass
class BusMessage:
    step: int
    mtype: str
    sender: str
    receiver: str
    dataset_id: str
    summary: str
    processed: bool = False


class OntologyAgent(Agent):
    def __init__(self, model: GovernanceMAS, name: str, owl_ind):
        super().__init__(model)
        self.name = name
        self.owl_ind = owl_ind


class ProducerAgent(OntologyAgent):
    def step(self) -> None:
        if self.model._submitted:
            return
        ds = self.model.dataset_ind
        with self.model.onto_mgr.onto:
            owl_msg = self.model.onto_mgr.onto.IngestRequest(f"req_{ds.name}")
            owl_msg.sender = [self.owl_ind]
            owl_msg.receiver = [self.model.dispatcher.owl_ind]
            owl_msg.aboutDataset = [ds]
        self.model.emit(
            mtype="IngestRequest",
            sender=self.name,
            receiver=self.model.dispatcher.name,
            dataset_id=ds.name,
            summary=f"Submitted {len(self.model.field_names)} field(s) ({self.model.origin_region} -> {self.model.target_region})",
        )
        self.model._submitted = True


class PolicyDispatcherAgent(OntologyAgent):
    def step(self) -> None:
        for msg in list(self.model.messages):
            if msg.mtype != "IngestRequest" or msg.processed:
                continue
            ds = self.model.dataset_ind
            inferred = self.model.onto_mgr.classify_dataset_pure_python(ds)
            decision = evaluate_governance_rules(
                dataset_id=ds.name,
                inferred_classes=inferred,
                origin_region=self.model.origin_region,
                requested_target_region=self.model.target_region,
                encryption_at_rest=self.model.encryption_at_rest,
                has_consent=self.model.has_consent,
                field_names=self.model.field_names,
            )
            self.model.decision = decision

            target_ind = getattr(
                self.model.onto_mgr.onto, decision.assigned_target.replace("-", "_")
            )
            with self.model.onto_mgr.onto:
                ds.assignedTarget = [target_ind]
                owl_route = self.model.onto_mgr.onto.RouteOrder(f"route_{ds.name}")
                owl_route.sender = [self.owl_ind]
                owl_route.receiver = [target_ind]
                owl_route.aboutDataset = [ds]

            self.model.emit(
                mtype="RouteOrder",
                sender=self.name,
                receiver=decision.assigned_target,
                dataset_id=ds.name,
                summary=f"[{decision.matched_rule_id}] {', '.join(inferred)} -> {decision.assigned_target}",
            )
            msg.processed = True


class StorageAgent(OntologyAgent):
    def __init__(self, model: GovernanceMAS, target_id: str, owl_ind):
        super().__init__(model, name=target_id, owl_ind=owl_ind)

    def step(self) -> None:
        for msg in list(self.model.messages):
            if msg.mtype != "RouteOrder" or msg.processed:
                continue
            if msg.receiver != self.name:
                continue
            decision = self.model.decision
            assert decision is not None
            action_text = (
                "Accepted and persisted inside policy boundary"
                if decision.verdict == "ROUTED"
                else "Quarantined — ingestion blocked by compliance policy"
            )
            self.model.emit(
                mtype="StorageAck",
                sender=self.name,
                receiver=self.model.auditor.name,
                dataset_id=msg.dataset_id,
                summary=action_text,
            )
            msg.processed = True


class AuditorAgent(OntologyAgent):
    def step(self) -> None:
        for msg in list(self.model.messages):
            if msg.mtype != "StorageAck" or msg.processed:
                continue
            decision = self.model.decision
            assert decision is not None
            with self.model.onto_mgr.onto:
                verdict_ind = self.model.onto_mgr.onto.AuditVerdict(
                    f"verdict_{msg.dataset_id}"
                )
                verdict_ind.sender = [self.owl_ind]
                verdict_ind.aboutDataset = [self.model.dataset_ind]
                verdict_ind.decisionStatus = [decision.verdict]
                verdict_ind.ruleId = [decision.matched_rule_id]
            self.model.emit(
                mtype="AuditVerdict",
                sender=self.name,
                receiver="compliance-log",
                dataset_id=msg.dataset_id,
                summary=f"Recorded verdict={decision.verdict} rule={decision.matched_rule_id} risk={decision.risk_level}",
            )
            msg.processed = True
            self.model.completed = True


class GovernanceMAS(Model):
    """Discrete-step Mesa 3.x ontology-backed governance routing pipeline."""

    def __init__(
        self,
        dataset_id: str,
        field_names: list[str],
        origin_region: str,
        target_region: str,
        encryption_at_rest: bool = True,
        has_consent: bool = True,
    ):
        super().__init__(rng=42)
        self.onto_mgr = GovernanceOntology()
        self.dataset_id = dataset_id
        self.field_names = list(field_names)
        self.origin_region = origin_region
        self.target_region = target_region
        self.encryption_at_rest = encryption_at_rest
        self.has_consent = has_consent

        self.dataset_ind = self.onto_mgr.register_dataset(
            dataset_id=dataset_id,
            field_names=self.field_names,
            origin_region=origin_region,
            requested_target_region=target_region,
            encryption_at_rest=encryption_at_rest,
            has_consent=has_consent,
        )

        self.messages: list[BusMessage] = []
        self.decision: GovernanceDecision | None = None
        self.tick = 0
        self._submitted = False
        self.completed = False

        onto = self.onto_mgr.onto
        self.producer = ProducerAgent(self, "producer-1", onto.producer_1)
        self.dispatcher = PolicyDispatcherAgent(self, "policy-dispatcher", onto.policy_dispatcher)
        self.auditor = AuditorAgent(self, "compliance-auditor", onto.compliance_auditor)
        self.storage_agents = [
            StorageAgent(
                self,
                target_id,
                getattr(onto, f"storage_{target_id.replace('-', '_')}"),
            )
            for target_id in STORAGE_TARGETS
        ]

    def emit(
        self, mtype: str, sender: str, receiver: str, dataset_id: str, summary: str
    ) -> None:
        self.messages.append(
            BusMessage(
                step=self.tick,
                mtype=mtype,
                sender=sender,
                receiver=receiver,
                dataset_id=dataset_id,
                summary=summary,
            )
        )

    def step(self) -> None:
        self.tick += 1
        self.producer.step()
        self.dispatcher.step()
        for agent in self.storage_agents:
            agent.step()
        self.auditor.step()

    def run_pipeline(self) -> GovernanceDecision:
        for _ in range(3):
            if self.completed:
                break
            self.step()
        assert self.decision is not None
        return self.decision
