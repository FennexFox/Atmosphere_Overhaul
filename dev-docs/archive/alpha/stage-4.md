# Stage 4 - remaining AO buildings

Finished record, moved verbatim from the former dev-docs/README.md on 2026-12-20.
"Above" and "below" refer to that page. Next steps written here are historical.
Current rules and limits are in [ducts.md](../../ducts.md).

## Stage 4A roof cowl

**Stage 4A roof cowl (2026-12-20).** Recovery accepts RoofVentCowl. Each
cut seals the roof state by building and uses that cut's outdoor state.
Only a network with an open cowl and an open port skips the zero net flow
check. Maps without a cowl keep the v2/v3 history bytes; maps with one use
v4. A cowl counts as a grille for the 16-port and edge limits. The Record
screen adds the flow the cowl's own head can drive, capped at the working
limit. Source-linked checks cover both flow signs, fans, edits, restore and
the gas batch. Native, DLL SHA-256 717CBC605E3F, a copy of Tiia: one cowl,
600 ticks, roof removed and restored, saved, removed. A new process loaded
the save and ran 900 ticks. No quarantine, and outdoor flow matched the net
grille flow. Limits: only exhaust was seen in Native. The trial replaced
rock roof over one cell. On the first reading after the load, cowl flow was
1.08 Q against 1.44 Q saved, then 1.50 Q after 900 ticks. Cause not
checked. Logs: AO_DevTools/artifacts/roof-cowl.
Rollback: builds before Stage 4A cannot read v4. Loading such a save there
stops Recovery, pauses the game and refuses to save; the file itself is not
changed. Keep a save from before the first cowl if you may go back. By code,
removing every cowl on a 4A build and saving again writes v2/v3. This path
has not been tried in game.
