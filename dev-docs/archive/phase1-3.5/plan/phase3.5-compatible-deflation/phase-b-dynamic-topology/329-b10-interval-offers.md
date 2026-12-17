# B10-0239 — transfer accepted offers before a missed boundary

Zero launches. Under 0099 and 0237 extend [328](328-b10-normal-recovery.md)
to actual input channels. Require the same receipt order and stored
source results as timely drains. Stop on changed producer cursors,
lost or repeated offers, or receiver writes during reservation. Limit
this test to two cuts, fixed generation and the channels checked by
AdditiveRefusal with ambient releases allowed.

The isolated component now reserves sparse impulses, mist, heat mix,
oxygen, points in intake order and rates in registry order under the
existing locks. It allocates the cut before transferring any accepted
data. A new offer belongs to the next interval. Materialization needs
the previous field and a matching generation. Claim only once, after
receiver checks. The trial still excludes wind commands, ground,
explosion and pressure impulses. Do not infer a narrower support policy.

Run python -B Tests/ElapsedTime/Sources/run.py --paused-branch with
[323](323-b10-resume-series.md)'s ao-b10-checkpoint.rws. The same
linked implementation now runs 313 and 328. At 906 and 912 reserve
five then six rate ticks. Stage the first at 913. Compared with
ordinary 906, both pending arrays, thermal mix, mist, ordered point
cells and amounts, 62,500 oxygen bytes and residuals matched by bits.
No first offer replayed at 912. The initial missing mist receiver
refused before application. Keep a negative test. The detached engine
uses unclamped heat and synthetic mist state. No atmospheric evolution
or save with outstanding intervals is credited.

Separate paired cases exercise two plant batch enqueues, oxygen
21 + .375 + .25 → 22 with −.375 residual, mist clamping, point order,
subsequent untouched (7,8) and volume 9, invalid mix and reused claim.
Independent review identified lazy first buffers and risk of draining
the next points or rates again in normal preparation. Empty and
heat-only starts now pass. A live experiment must bypass the second
drain. No change to ordinary scheduling. Both RW1.7 Release builds,
32 regression groups, map admission and 1,263 Python cases (two skips)
passed before the lazy-buffer follow-up. Rebuilt both releases and
reran the linked archive after it.
