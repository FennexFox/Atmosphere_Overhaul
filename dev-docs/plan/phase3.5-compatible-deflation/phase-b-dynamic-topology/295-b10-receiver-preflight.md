# B10-0188 — check every active receiver before source consumption

An exterior grille could be blocked while the sealed support count
still passed [275](275-b10-support-preflight.md). A drain rejection
after mutation is too late. Check every original cell, including shut
grilles with outstanding debt, against the current finite positive mask,
native port bounds and key range before building groups, issuing the
token or draining inputs. Preserve inactive dispatch and collector checks.

Run python -B with Tests/ElapsedTime/Support/run.py (six groups),
Tests/ElapsedTime/MapAdmission/run.py and Tests/B10NoCoarseSchedule/MapMic/run.py.
Linked tests rejected blocked, negative, nonfinite, border and missing
receivers and invalid keys. Closed inactive control did not acquire
a token. Supported passive and powered controls reached the sentinel.
Direct and MIC positives retained exact manufactured stored pressure
and max row residual below 6.55e-7 Pa. RW1.7 opt-in Release 0 errors,
5 warnings. No launches. This cannot predict future operator values
or recover a mutated cycle.
