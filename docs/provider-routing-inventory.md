# R01 provider routing inventory

This inventories checked-in profiles and implementation, not the user's live provider configuration. A declared option, readiness label or finished response is not evidence about an actual socket, unloaded model, or enforced resource limit.

| Task / surface | Checked-in context / output | Workload / residency request | Dispatcher and failure boundary |
|---|---|---|---|
| Assistant chat, CLI and shared API | 8192 / 1024; thinking off | Interactive; provider-default residency | Both use the Core application/session route. Bounded finish reason and local stream closure; closure is not daemon stop. Shared API never gains local-control authority. |
| Assistant proposal | 4096 / 256 | Interactive; provider default | Separate proposal extraction. Response repair is distinct from provider fallback; cut-off replies skip extraction. No assertion of durable memory from generation. |
| Adventure event candidate | Provider-default context / 512 | Balanced; provider default | Explicit turn command, configured envelope/schema, independently validated output; no automatic staging. |
| Adventure mutation or resource candidate | Provider-default context / 256 each | Balanced; provider default | Explicit typed candidate workflow. Neither authority nor a commit follows from the model call. |
| Adventure participant action | 4096 / 256; thinking off | Interactive; keep-alive 0 requested | Bounded action review; no automatic performance of action. Closing a stream does not prove the worker stopped or unloaded. |
| Document annotation | Provider-default context / 1024 | Background; provider default | Core sends bounded chunks. Specific separately configured fallback task only, no fallback configured by the checked-in defaults. Persistent job state and private-worker activation are separate gates. |
| Research claims / relationships | Provider-default context / 2048 or 1024 | Background; keep-alive 0 requested | Separate explicit tasks. Results remain untrusted review material. No implicit model call for deterministic answer presentation. |
| Retrieval evaluation, dedicated coding, vision, image generation | No corresponding default generation profile | No default admission or residency promise | The known task vocabulary is not a wired adapter. Retrieval evaluation can run without chat; declared vision/image capability is not implemented by the chat adapter. |

## What Core can and cannot observe

- `TaskProfiles` resolves model and task options; the route planner checks declared adapter capability. `RoutedChatExecutor` checks optional thinking/keep-alive support before submission, preserves a selected route, and owns in-process workload/stream lease closure. A profile's token options are sent to the adapter, not an independent measurement of enforcement. The explicit process gate covers its admitted processes only, not unrelated callers sharing the same GPU.
- Configured means an adapter exists. Unprobed includes adapters with no supported probe; ordinary tasks may remain provisionally routable. A healthy explicit model-list probe yields available, and a failed/unavailable probe yields unavailable. A failing generation or lifecycle error is a distinct observation and does not prove future unavailability. The disabled adapter is explicitly unconfigured; zero-provider mode must not probe or submit it, and must not silently select a fallback.
- Passive route/status and Core-only commands work offline. Opt-in probe does not generate but may contact a provider. No live probe or model was required for this inventory. No passive indicator proves backend cancel, host resource isolation, cloud disabled or residency. A keep-alive request is not an unload receipt; use bounded verification on authorized live runs.
- R04 must fail closed for protected disclosure when concrete route, model and enforced controls cannot be attested. An ordinary configured HTTP adapter, provider labels or a successful availability probe do not satisfy it. Keep protected wiring disabled until the actual bounded send and no-fallback path are verified.
