# Fork development notes

Start with the [contribution guide](../CONTRIBUTING.md). This page is the index
and current status. Details belong in the linked pages.

## Goal: Playtest Alpha

Build on [Stage 1 / PR #10](https://github.com/h7lu/Atmosphere_Overhaul/pull/10)
to let players build an ordinary RW1.7 colony, fight, save and report problems
without abandoning Duct Recovery to use AO buildings. The later milestones,
a stable release beside Legacy, replacing Legacy and real time above 1x, are
in [alpha-plan.md](alpha-plan.md#milestones). Alpha is a fork milestone. Keep
the submitted branch stable and the fork default out of it.

## Status

| Work | State |
| --- | --- |
| Stages 2 and 3, devices, wall grilles, hidden ducts | Merged (fork PRs #8 to #12) |
| Stage 4A, roof cowl | Merged (fork PR #15) |
| Saves during a Legacy handoff | On develop (71487b7, 4d19cfc) |
| Stage 4B, ventilation shaft | Implemented, [limits](devices.md#ventilation-shaft) |
| Stage 4C, turbojet | Implemented, [limits](devices.md#turbojet) |
| Stage 4D, heated floor mat and fires | Implemented, [limits](devices.md#heated-floor-mat-and-fires) |
| Stage 4E, inputs from other mods | Implemented, [record](archive/alpha/stage-4.md#stage-4e-source-api-boundary) |
| Stage 5A, explosions | Implemented, [limits](ducts.md#explosions) |
| Stage 5B, tornadoes | Implemented, [limits](ducts.md#tornadoes) |
| Stage 5C, orbital beam | Implemented, [limits](ducts.md#orbital-beams) |
| Stage 5D, gravship hull air | Implemented, [limits](ducts.md#gravship-landings) |
| Stage 5E, air movers and listeners of other mods | Implemented, [limits](devices.md#air-movers-and-step-listeners-of-other-mods) |
| Pressure and flow limits | Removed; grille loss refined, also for Legacy; events checked in game |
| Stage 6 | S6-0 to S6-3 and the [tester guide](../ALPHA_TESTING.md) merged, [M1 minimum exit passed](archive/alpha/stage-6.md#s6-6-m1-verdict) on 52ac2bd, and so have [five M2 checks](archive/alpha/stage-6.md#m2-checks-moved-from-m1); a fork pre-release is drafted but held: no licence, and the original author has not been reached (owner, 2026-12-23) |

## Open risks

- The pressure and flow limits are [removed](ducts.md#solver-checks). Nothing
  confirms that a solve converged, as in Legacy. Joins up to 2,194 Pa ran in
  game, with explosions, a tornado, a jet and a beam on a duct room; none
  quarantined.
- The [corrected Legacy](ducts.md#legacy-room-correction) is the default since 2026-12-23, compared on [one colony](archive/alpha/stage-6.md#legacy-correction-game-comparison) without vacuum. With Recovery on, a long backlog hands over to it at 1x. Cuts run slowest in the [first 900 ticks after a load](archive/alpha/stage-4.md#stage-4d-heated-floor-mat).
- Builds before Stage 4A cannot load a save that contains a [roof cowl](ducts.md#saves).

## Pages

| Page | Contents |
| --- | --- |
| [alpha-plan.md](alpha-plan.md) | Milestones, remaining stages and Alpha exit checks |
| [ducts.md](ducts.md) | Ducts, grilles, saves and the Legacy handoff |
| [devices.md](devices.md) | Fans, humidity, condensate, gas devices and pumps |
| [conservation.md](conservation.md) | Accepted losses and later conservation work |
| [upstream.md](upstream.md) | Upstream issues, PRs and parked dependencies |
| archive/alpha | Finished records: [setup](archive/alpha/fork-setup.md), [2](archive/alpha/stage-2.md), [3](archive/alpha/stage-3.md), [4](archive/alpha/stage-4.md), [5](archive/alpha/stage-5.md), [6 (running)](archive/alpha/stage-6.md) |
| [Phase 1-3.5 index](https://github.com/FennexFox/Atmosphere_Overhaul/blob/3799027c5ddc3d13b507646a1e7eb750652c1e4f/dev-docs/README.md) | Earlier research on `archive/phase35-trial-final`. Its instructions apply only there. |

## Keeping these pages short

- Edit the page for your topic. Here, change only your own status or risk line.
- Keep this page within 60 lines.
- Record the revision, scenario, result, limits and next decision once, in the
  archive file for that stage. Do not add a file per experiment.
