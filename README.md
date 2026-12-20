# Atmpsphere Overhaul

**Contributing to this fork?** See the [branch and PR guide](CONTRIBUTING.md) before starting work.

I really want to write something about my development experience over the half year, but currently i dont have that much time. 

but on the other hand, AO's approach is definitely not a best engineering practice by far, especially the choice of webgpu(that is because i am more familiar with wgsl). So, some further update with the help of AI is definitely on my plan. I lost all my ego seeing AI could write flawless shaders and engines by september, while in May they still struggled writing good multithread computation without blocking everything pointlessly with thread locks. 
Yeah, what a time to be alive. 

## Experimental: Duct Recovery solver (RimWorld 1.7)

When a floor duct connects indoor rooms to the outdoors and those rooms are
joined by an ordinary vent, opening the vent can make the regular (Legacy)
solver flip the duct airflow back and forth violently, even with the duct
fan off, and cool rooms that should hold their temperature.
The Duct Recovery solver computes the rooms and the duct network (grilles,
duct fans, closable floor and wall grilles) together, which keeps duct flow and room
pressure steady.

**Enabling it.** Mod settings → *Duct Recovery solver (experimental)*. It is
on by default in fork development builds. Explicit settings are preserved.
With it off, every map uses the Legacy solver exactly as
before. When it is on, the player's home map requests Recovery when it loads.

**Limits.**

- **1x game speed only.** At 2x or 3x, or if Recovery falls behind the game,
  the map hands over to the Legacy solver without losing air or heat, and
  returns after an in-game hour of calm at 1x. Each further "fell behind"
  handover in a session doubles that wait, up to 16 hours.
- Orbital beams on or near a closed room with a grille, and some inputs
  from other mods (air movers, atmosphere listeners, pressure changes, and
  sources of direct wind, pressure, mist or ground heat) hand the map over to
  Legacy the same way. A map with AO devices that Recovery does not support stays on Legacy.
- Floor grilles, wall grilles and roof cowls share a limit of 16 per map.
  Blueprints and construction frames reserve slots. Keep the grille tile
  at least one cell from the map edge. To build beyond these limits,
  turn Recovery off and wait for the map to finish switching to Legacy.
  The grilles and cowls of a landing gravship count too. If they exceed the
  limit, the map hands over to Legacy and can return once enough are removed.
- Only the player's home map uses it; other maps stay on Legacy.
- A save made while Recovery runs needs this mod version to load the
  Recovery state. Keep a separate save before updating. Older builds can
  reject pending fan, mist or gas inputs on blocked cells even when the save
  uses the same R2 format. Reopen that save with the build that wrote it
  or restore the earlier copy before downgrading.
- Turning the setting off hands any running map back to
  Legacy, including one loaded from such a save.
