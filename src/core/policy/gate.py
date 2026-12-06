"""TOML policy rules with time-limited approval records."""

import fnmatch
import tomllib
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Callable, NamedTuple

from core.audit.log import AuditLog


class Decision(NamedTuple):
    """Outcome of one policy check."""

    effect: str
    reason: str


class Rule(NamedTuple):
    actor: str
    action: str
    resource: str
    effect: str


class ApprovalGate:
    """Apply the first matching rule and record every decision."""

    def __init__(
        self,
        rules_path: str | Path,
        audit: AuditLog,
        clock: Callable[[], datetime] | None = None,
    ) -> None:
        self.audit = audit
        self.clock = clock or (lambda: datetime.now(timezone.utc))
        with Path(rules_path).open("rb") as stream:
            source = tomllib.load(stream)
        raw_rules = source.get("rules", [])
        if not isinstance(raw_rules, list):
            raise ValueError("rules must be a list")
        self.rules: list[Rule] = []
        for item in raw_rules:
            if not isinstance(item, dict):
                raise ValueError("each rule must be a table")
            if item.get("effect") not in {"allow", "ask", "deny"}:
                raise ValueError("rule effect must be allow, ask, or deny")
            self.rules.append(
                Rule(
                    actor=_pattern(item, "actor"),
                    action=_pattern(item, "action"),
                    resource=_pattern(item, "resource"),
                    effect=item["effect"],
                )
            )

    def check(self, actor: str, action: str, resource: str) -> Decision:
        """Return allow, ask, or deny, then append the decision to audit."""
        rule = next(
            (
                item
                for item in self.rules
                if fnmatch.fnmatchcase(actor, item.actor)
                and fnmatch.fnmatchcase(action, item.action)
                and fnmatch.fnmatchcase(resource, item.resource)
            ),
            None,
        )
        if rule is None:
            decision = Decision("deny", "no matching rule")
        elif rule.effect != "ask":
            decision = Decision(rule.effect, "matching rule")
        else:
            approval = self._latest_approval(actor, action, resource)
            if approval is None:
                decision = Decision("ask", "approval required")
            elif approval["decision"] == "approve":
                decision = Decision("allow", "active approval")
            else:
                decision = Decision("deny", "approval rejected")
        self.audit.append(
            "gate_decision",
            {
                "actor": actor,
                "action": action,
                "resource": resource,
                "effect": decision.effect,
                "reason": decision.reason,
            },
        )
        return decision

    def record_approval(
        self,
        who: str,
        actor: str,
        action: str,
        resource: str,
        decision: str,
        ttl_seconds: int,
    ) -> None:
        """Record an explicit approval or rejection with an expiry."""
        if not who or decision not in {"approve", "reject"} or ttl_seconds <= 0:
            raise ValueError("who, decision, and positive duration are required")
        now = self.clock()
        if now.tzinfo is None:
            raise ValueError("clock must return an aware time")
        self.audit.append(
            "gate_approval",
            {
                "who": who,
                "when": now.isoformat(),
                "actor": actor,
                "action": action,
                "resource": resource,
                "decision": decision,
                "expires_at": (now + timedelta(seconds=ttl_seconds)).isoformat(),
            },
        )

    def _latest_approval(self, actor: str, action: str, resource: str) -> dict | None:
        now = self.clock()
        if now.tzinfo is None:
            raise ValueError("clock must return an aware time")
        check = self.audit.verify()
        if not check.ok:
            raise ValueError(f"audit verification failed: {check.error}")
        for entry in reversed(self.audit.entries()):
            if entry["kind"] != "gate_approval":
                continue
            data = entry["data"]
            if (
                data["actor"] == actor
                and data["action"] == action
                and data["resource"] == resource
            ):
                return data if datetime.fromisoformat(data["expires_at"]) > now else None
        return None


def _pattern(item: dict, key: str) -> str:
    value = item.get(key)
    if not isinstance(value, str) or not value:
        raise ValueError(f"rule {key} must be a nonempty pattern")
    return value
