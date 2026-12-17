# B10-0253 — map-owned recovery clock

[338](338-b10-stopped-recovery.md) needed an isolated service to
choose the clock. Its first launch assumed tick six, completion
recorded physical launch spacing and the CSV hardcoded six. A
continuing map would also retain an unbounded text trace. Under
0237 and 0244 separate the clock and receipts at the existing
boundary. No cadence tuning, new scheduler, save fields or clients.

OptInNormalRecovery now checks a settled admitted map at a due tick.
It uses the previous synchronized input boundary or the initial
zero origin only for a first full interval. No inferred endpoint,
expanded FullFan profile or automatic activation. Require the
correct scaled timestep before reserving inputs. Failed service
setup after installing a graph is contained. The worker and
completion profile use the actual input end minus committed tick.
The isolated service and frame CSVs keep historical elapsed and
sourceTicks as physical launch gaps. Their represented ticks now
come from the completed recovery work. Step callbacks use a
separate launch clock and remain ineligible with recovery.

The ordinary map opt-in has no text builders or capture stopwatch.
Only explicit service and pending restoration request those receipts.
The separate compile-time amount witness stays outside timed builds.
Real reset, owner, delivery and finiteness checks remain in place.

MapAdmission linked the map, origin, stage, begin, duration and
retirement with stand-ins for worker and input production. With no
regression owner or observer, launch 103 followed anchor 97, delivery
blocked retirement until 113, then a ten-tick launch gap consumed
only 103–109. Completion 114. Wrong phase, unpaid gas, wrong scale,
speed, callbacks, unsupported profile and unknown prior time refused.
The separate linked Sources and Transfer tests passed with installed
Scribe, including 0251's six pending inputs and the old branch.
Default, interval, Normal and separate amount Release builds passed.
32 runtime groups and 1,289 Python tests with two skips. Independent
review found the post-opt-in containment and scale issues fixed above.

This is an explicit internal opt-in. Actual initiation and live edits
outside isolated clients, stock publication and reload, speed changes
and overload safety are still open. Preserve 338 on its own DLL.
