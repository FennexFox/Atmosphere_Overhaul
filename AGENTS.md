# Working on Atmosphere Overhaul

English is the default for repository documentation, code comments, issues and pull requests. Use the user's language for conversation. Closer AGENTS.md files may provide more specific guidance.

## Start here

Read the [live handoff](dev-docs/plan/phase3.5-compatible-deflation/01-progress-and-handoff.md) and [owner decisions](dev-docs/plan/phase3.5-compatible-deflation/03-decisions-and-backlog.md#owner-decisions), then only the applicable [gate](dev-docs/plan/phase3.5-compatible-deflation/02-regression-matrix.md) and [evidence](dev-docs/plan/phase3.5-compatible-deflation/phase-b-dynamic-topology/README.md). Dated run instructions describe their original experiments. Inspect the actual branch and dirty tree before editing.

## Implementation and verification

- Aim for consistent pressure, flow and accepted transport across supported maps within a measured work budget. Keep solver accuracy, execution safety and physical quality distinct. Use independent references and explain material transients. Preserve failed controls.
- Prioritize RW1.7. The RW1.7 project consumes shared C# in `1.6/Source`. Check actual project links before editing. Preserve unrelated changes and keep generated files, local binaries, logs, saves and ZIPs out of commits.
- Keep Legacy as the default. Respect admission and ownership boundaries. Never retry or switch solvers on partially mutated state. Obtain owner approval for production selection, physical model changes, scope expansion or changed acceptance criteria.
- Reuse pinned raw evidence and existing inspectors. Compare candidates offline, then use the relevant source-linked managed tests in `Tests`. Use isolated Native runs only for a specific unanswered runtime question. Record inputs, revision, build identity where applicable, work and memory costs, observed results and limitations.
- Update the handoff in place at each verified logical boundary. Record detailed evidence once in the appropriate topic. Follow the [roadmap](dev-docs/plan/README.md#shared-working-rules) for review and commit discipline.

## Coordinator and subagent models

Use delegation when a bounded investigation or implementation can proceed independently. The coordinator defines the question, assigns ownership, resolves conflicting evidence, and verifies the integrated result. Use the following routing preferences when the runtime offers model and reasoning-effort selection.

| Role | Model and effort | Suitable work |
| --- | --- | --- |
| Coordinator | `gpt-6.2-astra`, low | Plan the change, divide work, integrate findings, and perform final checks. |
| Inventory worker | `gpt-6-luna`, low | Locate definitions, archive members or test entry points. |
| Bounded analysis worker | `gpt-6-luna`, medium | Trace one numerical or observation path or make a small, mechanically specified edit. |
| Default implementation worker | `gpt-6-luna`, xhigh | Implement scoped patches, debug localized behavior, and add relevant regression coverage. |
| Deeper bounded investigation | `gpt-6-luna`, max | Revisit an incomplete xhigh result when several local causes need comparison or verification. |
| Integration worker | `gpt-6.2-sol`, medium | Resolve interactions spanning atmospheric rows, duct response, topology, transport or rollback. Escalate directly here when context breadth is the difficulty. |
| Difficult implementation | `gpt-6.2-sol`, high | Handle persistent cross-component bugs or state transitions that Sol medium could not resolve. |
| Coordinator escalation | `gpt-6.2-astra`, medium | Reassess a disproved assumption, reconcile conflicting source and runtime evidence, or decide an architectural change. |
| Exceptional coordinator escalation | `gpt-6.2-astra`, high | Resolve a high-impact decision that remains open after Astra medium. |

Give each worker a fresh, narrow context, a concrete question, and an expected deliverable. Select both model and effort explicitly when supported. Assign separate write scopes to concurrent workers. Ask for inspected paths or symbols, observed results, checks run, and unresolved assumptions.

Choose escalation by the cause of the difficulty. The coordinator checks consequential claims against the source or a reproducible game observation and resolves disagreements by examining the evidence. Return routine work to the least expensive reliable worker once the difficult decision is settled. If a preferred model is unavailable, preserve the role and choose an available model with suitable capability. Handle small tasks directly when delegation would add more overhead than it saves.
