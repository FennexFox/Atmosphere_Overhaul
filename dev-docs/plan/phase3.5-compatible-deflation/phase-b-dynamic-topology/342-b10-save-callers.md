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
