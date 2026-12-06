# Architecture

The CLI connects four independent local modules. The gate reads ordered
`[[rules]]` tables from TOML. Each rule requires `actor`, `action`,
`resource`, and `effect`. Patterns use shell-style wildcards. The first
matching rule wins; no match means deny. An `ask` rule needs an exact,
unexpired approval for the actor, action, and resource.

Approval records and decisions go to the audit log. Each JSONL entry contains
a UTC time, kind, data, previous hash, and its own SHA-256 hash. Rotation keeps
the chain continuous across numbered files. Verification detects changed
entries and broken links. A hash chain alone cannot prove that the final
entries were never deleted; an external checkpoint would be needed for that.

The queue stores Markdown cards with a small front matter header in one
directory per state. A card is written through a temporary file. Transitions
use an atomic rename on the same filesystem. A per-task lock limits each
transition to one caller. Old locks may be reclaimed after the configured
stale interval; operators should choose that interval with expected work
duration in mind. The queue does not execute tasks.

CLI queue commands may opt into a gate check with `--gate`. This check uses
the supplied actor, a `queue.<command>` action, and either `queue` or
`task/<id>` as the resource. Checks that do not return allow stop before a
queue object is created. The CLI does not authenticate the actor or force
the flag; applications needing enforcement must provide both controls.

Plugins expose `name`, `version`, `capabilities`, and `run(payload)`.
Discovery loads installed entry points in the `core_skeleton.plugins` group
and Python files in a specified folder. Discovery executes plugin code, so
only trusted plugins and folders should be used.

Agent registry and routing, memory, library, and ingestion remain abstract
interfaces. They are present to reserve boundaries for later implementations.
