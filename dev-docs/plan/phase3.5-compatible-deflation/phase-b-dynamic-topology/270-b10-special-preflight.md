# B10-0152 — bounded pre-source admission

[0085](../03-decisions-and-backlog.md#prior-owner-decisions) excludes
special boundaries, including zero requests. A stopped CompPairedJet
may have no handle, so checking submitted air movers alone misses it.
The opt-in build tracks spawned instances per map, including load and
rotation. Deny the map for any of these, a registered cowl, a graph
sky or any registered, pending or prepared mover. Do not change power,
fuel, existing requests, special physics or historical Jet HOLD.

Independent review identified the callback gap. Recheck the captured
kind, handles, latch, graph, original grille IDs and cells, gas receiver,
queue and devices through StepPreparing, including inactive selection.
Block nested ticks and save entry during bounded preparation. Reserve
the active transport token after the callbacks and before source
consumption. The outer finally releases the launch guard, never the
ordinary failure latch. No switch or retry.

Run python -B Tests/ElapsedTime/MapAdmission/run.py. A temporary .NET
build links the owner checks, mover registration, spawn/despawn hooks,
save guard and callback segment of the launcher. Passive, inactive
and powered controls each reached the source sentinel once. Closed
and open cowl/sky, dormant jets, zero and positive registered movers,
staged movers, stale owners, handles, failed latch, changed grille,
pending queue and owner loss all rejected before the sentinel.
This uses detached engine, hardware and callback inputs. It does not
exercise actual Verse spawn order, selection on a live special map,
or the special solvers. Retain the historical exclusions and positive
controls. No new Native launches at this boundary.

Both RW1.7 Release configurations built with zero errors. Managed
RuntimeRegression 31/31, Transfer including RW1.7 Scribe and the old
B v4 save passed. Python discovery ran 1,170 with two skips.
