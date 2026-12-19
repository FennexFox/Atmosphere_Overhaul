# Stage 5 - events

Finished record, moved verbatim from the former dev-docs/README.md on 2026-12-20.
"Above" and "below" refer to that page. Next steps written here are historical.
Current rules and limits are in [ducts.md](../../ducts.md).

## Saves during a Legacy handoff

**Saves during a Legacy handoff (2026-12-20).** 71487b7 saves held blast
wind and pressure. 4d19cfc accepts a save six or more ticks after the
last cut while a handoff is pending. Such saves were refused before.
Source-linked checks cover 6, 40 and 571 ticks, repeated saves, damaged
records and older saves. Native, 4d19cfc, DLL SHA-256 9E5D342B8B3D, a
copy of Tiia: one bomb and one change to 2x, each saved eight ticks
after the last cut. Cuts, source clocks and blast inputs matched after
the load. Heat was read one tick later, so it is not an exact match.
Legacy took over 24 and 78 ticks after the load and ran 600 more ticks
without quarantine. MapModeFramework crashed two in-process loads, so
the 2x save was loaded in a new process. Still refused: holds for
other mods' air movers, and gravship hull air from six ticks on. Hull
air is not saved, so a save in the first five ticks can still lose it.
The moving acoustic wave is not saved, as in Legacy. Logs:
AO_DevTools/artifacts/explosion-hold.
