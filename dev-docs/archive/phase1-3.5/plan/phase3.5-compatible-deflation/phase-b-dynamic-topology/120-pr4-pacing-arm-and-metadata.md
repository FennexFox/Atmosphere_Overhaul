# PR #4 — pacing arm and launch evidence consistency

Review-0003 local verification: manifest 864/864, Python 893 PASS / 2 SKIP, five Managed suites, old-core counterexample reproduced, new row-local cases pass, RW17 MVID `d1ef1ed3-841a-4e0b-b056-9d99ae3c1ca2`. R11Open 40/40 with two actual block discards; FanLong 350/350 with zero port discards. No physical acceptance. All eight original inline threads resolved; review-body findings still require disposition.

## Scope

Four non-inline findings in CodeRabbit review 6271829848:

- Reject simultaneous TemporalProbe and PreTick pacing before launcher setup and runtime fixture seeding. Preserve standalone admission conditions.
- Publish the Legacy Jet rate observer path only after header write succeeds; clear partial pacing state and disarm observer when bootstrap fails before ownership. Settled finish also retires the observer and accounting flags. Do not erase historical evidence or rearm/resume failed isolated trials. The existing quarantine/settlement checks remain authoritative.
- Capture the four ambient weather fields after synchronous preparation, immediately before the local worker is launched; leave timestep capture and actual numerical inputs unchanged. Historical launch rows remain observations of the old capture point, not re-certified applied input.
- Snapshot actual SelectedV1 accounting state in the armed run; export `b07bAccounting` independently of the RecordEnvelope protocol flag. Do not alter scope or authorization for either.

Validation: full Python and five Managed suites; structural wiring tests (not live fault injection). Reject the combined launcher flags before creating a run. Existing fresh C v1 200 Pa paced affine R10 SelectedV1 and Legacy R12Jet, 40 cycles each, compare every R10 launch row to its three actual accounting use receipts; require exact serialized float equality and matching run/launcher accounting metadata, preserve reference/regional checks. Verify Legacy rate witness coverage with no new physical threshold. A deliberately changed-weather replay and actual arm-progress I/O failure injection are not included; report distinct observed settings and do not claim injected coverage. No new production path, pressure exploration, policy widening, or commit/push. Evidence-file publication, queue ownership, other review-body reader findings remain open. Legacy default; integrated A/B and generalized R01 OPEN; physical HOLD; D NOT RUN; Phase 4 BLOCKED.

Review-0004 first attempt: patch applied, but four new structural tests failed during setup on Windows CP949 default decoding of UTF-8 source. No Managed, build, or Native execution occurred. Recovery 0004a specifies UTF-8 in all five source reads; no runtime code or acceptance criteria change. Re-run the original validation plan from the already-applied postimage.
