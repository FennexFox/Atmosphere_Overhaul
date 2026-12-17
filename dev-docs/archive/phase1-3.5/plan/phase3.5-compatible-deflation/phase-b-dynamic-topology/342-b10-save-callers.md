# Save safety after 0255

## Fresh managed payments

[228](228-b10-delivery-save.md) limited settled payments to durable
float increases. Independent review found fresh deliveries still
paid a sub-threshold target, then lost that payment on serialization.
The bounded drain now applies the same PaymentTarget and retains
the remainder at the issuing port. BoundedOwnsTransport alone does
not select this path. An ordinary Legacy graph can own transport too.

The linked Transfer suite with installed RW1.7 and archived B v4
checked the actual drain, accumulation across the .001 cutoff,
an existing receiver, capacity clipping and unchanged Legacy
payment. Debit equals the representable increase. A subsequent
withdrawal or diffusion can still put density below the existing
save cutoff. No general claim about inherited scalar persistence.
No map-data or save format change. No Native launch.

## Stock caller effects

On RW1.7 1.7.5028 rev893 the manual dialog announces success before
the queued write. Autosaver zeroes its counter on enqueue. The two
permadeath exits and the faction rename rely on a void return before
discarding maps, scheduling shutdown or deleting the previous file.
See [279](279-b10-queued-save.md). A fresh receipt must belong to
the queued game, tick, components and file. Failure throws before
continuation. A failed rename restores the save name. Reject a
case-only alias. Report failures in the original game.

For a recovery owner, defer SavedAs and the timer reset. Preserve
stock filename rotation and the configured interval. Independent
review caught a potential pause every tick on a locked destination.
A failed or discarded attempt leaves elapsed time overdue and spaces
retries by one in-game hour or the configured interval if shorter.
This is an isolated implementation choice. No added tick hold.

Installed Harmony 3.0.0.0 bound the manual, timer, both long-event
overloads, SaveGame and SafeSaver patches in a disposable managed
process loading the opt-in DLL. Linked Transfer tested fresh vs reused
receipts, changed game, map, clock and manual path, a failed timer
write and name rollback with simulated effects. Four Release variants,
32 managed groups, map admission and 1,289 Python cases (two skipped)
checked across these changes. No live UI interaction, exit, file
deletion or ordinary multi-map save credit. Dirty edit rejection still
needs a playable path. No general save compatibility claim.
