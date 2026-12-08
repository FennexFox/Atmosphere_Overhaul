# B03b nominal no-op Native controls (0037)

> Historical experiment record. For the final bounded B03b disposition and current commands, see [closure](43-b03b-closure.md) and [B04 handoff](45-b04-handoff.md). Earlier status, paths and next actions below are preserved as evidence, not current instructions.

Scope: the final bounded B03b projection-only control, not B04 or a production
solver change. Reuse the matched C save and normalized 1 Pa duct seed, but
reduce the lobe difference to 200 Pa (+100/-100 Pa) and restore the 0010
observed normal ambient 90883.6484375 Pa. Use the existing 1/200 seed pair
as the explicit nominal candidate discriminator; only coarse ON SOR24 and
WeightedJacobi23, no fault, no transport. The previous 1/1600 Pa low-pressure
pilot remains unchanged. All prior pressure/flow/energy guards remain.

Run two arms, with six real UpdateChoke calls and the restored terminal
probe. Require zero represented changes and multiplier drift, final epoch 1,
bitwise pressure/flow/final residual equality with a single unsplit fixed
GuardedPortBlock.Solve on the same initial Native input and observational
flow evaluator. The fixed solve is a control of windowing, not a new solver
or independent physical reference. Check all existing block/coarse energy,
residual, affine, Record and quarantine invariants; the weighted arm also
replays every full pressure boundary. Fixed topology/response digest is
predeclared from 0010/0020, with independently normalized pn/p and unit
initial choke; nominal initial RHS is checked finite and common between arms,
not asserted equal to a different seed condition. Compare reference raw array
digests to actual final binary arrays. Report existing quality screen without
changing its limits. No completed cycles or pending gas; no transport.

C# compilation and Native run pending. B03b closure only after review of
actual evidence. Phase C remains closed, Legacy default and Jacobi HOLD
unchanged; no source relocation, B04 or Phase 4 work in this increment.
