# B10-0153 — paused source input cursor

## Isolated prototype under 0099

[228](228-b10-delivery-save.md) found that a save-driven subdivision
changes the trajectory. [262](262-b10-first-restored-step.md) and
[266](266-b10-branch-checkpoint.md) restored settled hardware but
their last and next launches were twelve ticks apart. A six-tick
source interval cannot account for that gap. Test a genuinely partial
interval with no missed deadline inside it. No adoption or schema
permission. Never reinterpret elapsed time as extra transport.

Run python -B Tests/ElapsedTime/Sources/run.py. The temporary project
links the bounded interval codec, real registration, queue, rate
change, drain and source methods, with stand-ins for map, mask,
committed field storage, patch and external producers. Two cells,
two sources. After committing tick 6, pause separately at ticks 7–11.
Include one-shot heat and moisture plus the previous-rate flush at
tick 9. Resume from the same committed baseline and rebound registry.
Both drains at 12 and 18 match uninterrupted binary32 fields,
pending arrays and cursors bit for bit. Duplicate application, stale
map, mask, owner, cell, key, rate and corrupted bytes reject without
modifying the target. Existing split-drain and blocked-cell failures
remain. The opt-in Release codec built with five warnings.

Independent review prompted a bounded UTF-8 reader and explicit
empty checks for mix, mist, ground heat, both wind axes, pressure,
oxygen and explosion queues. Restrict to non-patch input, unchanged
ordered identities and compatible mask. The detached test cannot
establish a real game cut, concurrent API safety, post-load ordering
or all-map success. No live save or Native trial in this record.
