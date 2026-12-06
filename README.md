# core-skeleton

> **Experimental v0.1:** This is a foundation, not a secure product. The
> approval gate records a caller-supplied approver identity and does **not**
> authenticate approvers; integrate your own authentication. Queue commands
> are not gate-enforced by default.

A generic Python 3.11+ core with four working modules and five interface-only
areas. Version 0.1.0 is a small local foundation, not a production service.

## Working modules

- Policy gate: ordered TOML rules return `allow`, `ask`, or `deny`.
  Approval records expire, and every check is audited.
- Task queue: Markdown cards move through `ready → claimed → review →
  accepted | parked` with atomic file moves and task locks.
- Audit log: append-only JSONL events have a hash chain and size-based rotation.
- Plugins: installed entry points or a trusted local folder can supply plugins.
  `examples/echo.py` returns its input.

The CLI exposes these features through `core gate check`, `core queue
add|claim|list|move`, `core audit verify`, and `core plugins list`. It also
provides `core gate approve` to record an approval or rejection.

## Quickstart

Install from this checkout with Python 3.11 or newer:

```sh
python -m pip install -e .
core gate check --rules config.example.toml --actor sample --action example.read --resource item
core gate approve --rules config.example.toml --who reviewer --actor sample --action example.read --resource item --decision approve --ttl 300
core gate check --rules config.example.toml --actor sample --action example.read --resource item
core queue add --title "Example task" --body "Example body"
core queue list --state ready
core audit verify
core plugins list --folder examples
```

The default local data directory is `.core-data`. The queue commands return
task IDs for later `claim` and `move` calls. An unknown action is denied.
The example rule asks for approval; it is not an open access policy.

### Optional queue gate

Add `--gate --actor <actor> --rules <policy-file>` to any `core queue`
subcommand to require an `allow` decision before the queue operation. An
`ask` or `deny` decision prints its reason, exits with status 2, and leaves
the queue untouched. Every gated check is written to the audit log. The flag
is opt-in and the actor is caller supplied, so a surrounding application must
authenticate callers and require the flag if it needs enforcement.

Gate actions are `queue.add`, `queue.claim`, `queue.list`, and
`queue.move`. The resource is `queue` for add and list, or
`task/<id>` for claim and move. Rules not explicitly matching these values
default to deny. For example, after adding an `allow` rule for
`queue.list` on `queue`:

```sh
core queue list --gate --actor sample --rules config.example.toml
```

Run tests with `python -m unittest discover -s tests -v` or, when installed,
`python -m pytest tests`.

## Architecture

```mermaid
flowchart LR
    CLI --> Gate
    CLI --> Queue
    CLI --> Plugins
    Gate --> Audit
    Queue --> Cards[Markdown cards]
    Audit --> Events[JSONL chain]
    Plugins --> Extensions[Trusted extensions]
```

See [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) for file formats and limits.

## Interfaces only

`agents/registry`, `agents/routing`, `memory/store`, `library/store`,
and `ingestor/pipeline` define abstract contracts with no implementation.
This package has no worker execution, persistence for those interfaces, or
external service connections.

Licensed under Apache-2.0. The license permits commercial use. No trademark
rights are granted. See [CLA.md](CLA.md) for contribution terms.
