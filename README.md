# Atmpsphere Overhaul

I really want to write something about my development experience over the half year, but currently i dont have that much time. 

but on the other hand, AO's approach is definitely not a best engineering practice by far, especially the choice of webgpu(that is because i am more familiar with wgsl). So, some further update with the help of AI is definitely on my plan. I lost all my ego seeing AI could write flawless shaders and engines by september, while in May they still struggled writing good multithread computation without blocking everything pointlessly with thread locks. 
Yeah, what a time to be alive.

## Development documentation

For the duct-pressure numerical work, start with the
[development roadmap](dev-docs/plan/README.md) and
[Phase 3.5 handoff](dev-docs/plan/phase3.5-compatible-deflation/01-progress-and-handoff.md).
The [simulation model](dev-docs/simulation-model/README.md) documents pinned
source-derived equations, and [runtime validation](dev-docs/simulation-validation/README.md)
documents the evidence contract. Bounded B03b, B04 and B05/B06 SOR24 evidence is not production approval.
See the [current B06 checkpoint and gate disposition](dev-docs/plan/phase3.5-compatible-deflation/phase-b-dynamic-topology/82-b06-bounded-engineering-checkpoint.md);
R01 admission, long fan and physical accounting remain open; Legacy remains default.
