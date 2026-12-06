"""Command-line entry point for the working core modules."""

import argparse
import json
from pathlib import Path
from typing import Sequence

from core.audit.log import AuditLog
from core.connectors.plugin import PluginRegistry
from core.policy.gate import ApprovalGate
from core.tasks.queue import STATES, TaskQueue


def main(argv: Sequence[str] | None = None) -> int:
    """Parse a command and print its result."""
    parser = argparse.ArgumentParser(prog="core")
    parser.add_argument("--data-dir", type=Path, default=Path(".core-data"))
    groups = parser.add_subparsers(dest="group", required=True)

    gate = groups.add_parser("gate")
    gate_commands = gate.add_subparsers(dest="command", required=True)
    gate_check = gate_commands.add_parser("check")
    gate_check.add_argument("--rules", type=Path, default=Path("config.example.toml"))
    _gate_target(gate_check)
    gate_approve = gate_commands.add_parser("approve")
    gate_approve.add_argument("--rules", type=Path, default=Path("config.example.toml"))
    _gate_target(gate_approve)
    gate_approve.add_argument("--who", required=True)
    gate_approve.add_argument("--decision", choices=("approve", "reject"), required=True)
    gate_approve.add_argument("--ttl", type=int, required=True)

    queue = groups.add_parser("queue")
    queue_commands = queue.add_subparsers(dest="command", required=True)
    queue_add = queue_commands.add_parser("add")
    _queue_gate_options(queue_add)
    queue_add.add_argument("--title", required=True)
    queue_add.add_argument("--body", default="")
    queue_claim = queue_commands.add_parser("claim")
    _queue_gate_options(queue_claim)
    queue_claim.add_argument("id")
    queue_list = queue_commands.add_parser("list")
    _queue_gate_options(queue_list)
    queue_list.add_argument("--state", choices=STATES)
    queue_move = queue_commands.add_parser("move")
    _queue_gate_options(queue_move)
    queue_move.add_argument("id")
    queue_move.add_argument("target", choices=STATES)

    audit = groups.add_parser("audit")
    audit_commands = audit.add_subparsers(dest="command", required=True)
    audit_commands.add_parser("verify")

    plugins = groups.add_parser("plugins")
    plugin_commands = plugins.add_subparsers(dest="command", required=True)
    plugin_list = plugin_commands.add_parser("list")
    plugin_list.add_argument("--folder", type=Path, default=Path("examples"))

    args = parser.parse_args(argv)
    if args.group == "gate":
        log = AuditLog(args.data_dir / "audit.jsonl")
        engine = ApprovalGate(args.rules, log)
        if args.command == "check":
            decision = engine.check(args.actor, args.action, args.resource)
            _print({"effect": decision.effect, "reason": decision.reason})
        else:
            engine.record_approval(
                args.who, args.actor, args.action, args.resource, args.decision, args.ttl
            )
            _print({"recorded": args.decision})
    elif args.group == "queue":
        if args.gate:
            if not args.actor:
                parser.error("--actor is required with --gate")
            resource = f"task/{args.id}" if args.command in {"claim", "move"} else "queue"
            decision = ApprovalGate(
                args.rules, AuditLog(args.data_dir / "audit.jsonl")
            ).check(args.actor, f"queue.{args.command}", resource)
            if decision.effect != "allow":
                _print({"effect": decision.effect, "reason": decision.reason})
                return 2
        tasks = TaskQueue(args.data_dir / "tasks")
        if args.command == "add":
            card = tasks.add(args.title, args.body)
            _print({"id": card.id, "state": card.state})
        elif args.command == "claim":
            card = tasks.claim(args.id)
            _print({"id": card.id, "state": card.state})
        elif args.command == "move":
            card = tasks.move(args.id, args.target)
            _print({"id": card.id, "state": card.state})
        else:
            _print([{"id": card.id, "title": card.title, "state": card.state}
                    for card in tasks.list(args.state)])
    elif args.group == "audit":
        result = AuditLog(args.data_dir / "audit.jsonl").verify()
        _print({"ok": result.ok, "count": result.count, "error": result.error})
        return 0 if result.ok else 1
    else:
        registry = PluginRegistry()
        registry.discover(args.folder)
        _print([{"name": item.name, "version": item.version,
                 "capabilities": item.capabilities} for item in registry.list()])
    return 0


def _gate_target(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--actor", required=True)
    parser.add_argument("--action", required=True)
    parser.add_argument("--resource", required=True)


def _queue_gate_options(parser: argparse.ArgumentParser) -> None:
    """Add optional policy checks to one queue command."""
    parser.add_argument("--gate", action="store_true")
    parser.add_argument("--rules", type=Path, default=Path("config.example.toml"))
    parser.add_argument("--actor")


def _print(value: object) -> None:
    print(json.dumps(value, sort_keys=True))


if __name__ == "__main__":
    raise SystemExit(main())
