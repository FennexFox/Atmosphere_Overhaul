# Atmosphere Overhaul

I really want to write something about my development experience over the half year, but currently i dont have that much time. 

but on the other hand, AO's approach is definitely not a best engineering practice by far, especially the choice of webgpu(that is because i am more familiar with wgsl). So, some further update with the help of AI is definitely on my plan. I lost all my ego seeing AI could write flawless shaders and engines by september, while in May they still struggled writing good multithread computation without blocking everything pointlessly with thread locks. 
Yeah, what a time to be alive.

## Repository layout

- [Mod metadata](About/About.xml) declares the package. [Load folders](LoadFolders.xml) selects versioned definitions, assets and compatibility folders. The [RimWorld 1.7 project](1.7/Source/AtmosphereOverhaul.csproj) compiles the shared C# sources under `1.6/Source`.
- [AtmosphereMapComponent](1.6/Source/AtmosphereOverhaul/RimWorld/AtmosphereMapComponent.cs) connects map ticks and boundary conditions to the [local engine](1.6/Source/AtmosphereOverhaul/Simulation/LocalAtmosphereEngine.cs). The [global engine](1.6/Source/GlobalEngine/GlobalEngine.csproj) and [world component](1.6/Source/AtmosphereOverhaul/RimWorld/Global/GlobalAtmosphereWorldComponent.cs) provide the planetary weather inputs.
- [Runtime regression](Tests/RuntimeRegression/README.md) documents game replays, standalone checks, and evidence export.

## Development documentation

For the duct-pressure numerical work, start with the
[development roadmap](dev-docs/plan/README.md) and
[Phase 3.5 handoff](dev-docs/plan/phase3.5-compatible-deflation/01-progress-and-handoff.md).
The [simulation model](dev-docs/simulation-model/README.md) documents pinned
source-derived equations, and [runtime validation](dev-docs/simulation-validation/README.md)
documents how runtime evidence is collected and checked. The current B10 work
tracks how selected sources enter the pressure solve and affect stored state.
See the handoff for the latest run status and the
[regression matrix](dev-docs/plan/phase3.5-compatible-deflation/02-regression-matrix.md)
for outstanding gates. Legacy remains the default. Integrated A/B,
generalized R01, production admission and recovery, and selected source
accounting remain open. Phase D is NOT RUN and Phase 4 is BLOCKED.
