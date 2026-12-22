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

**Testing the Fork Alpha?** Start with the [tester guide](ALPHA_TESTING.md).

**Enabling it.** Mod settings → *Duct Recovery solver (experimental)*. It is
on by default in fork development builds. Explicit settings are preserved.
With it off, every map uses the Legacy solver exactly as
before. When it is on, the player's home map requests Recovery when it loads.

**Build ID.** The mod settings and the startup log show the build ID (the
git commit, `-dirty` for local changes). Quote it with the log in reports.

**Limits.**

- **1x game speed only.** At 2x or 3x the map hands over to the Legacy
  solver without losing air or heat, and returns ten cuts (60 ticks) after
  the game is back at 1x, unless another blocker such as a tornado held the
  map after the speed change: then the hour of calm applies. Legacy can
  still cool small ducted rooms during fast play. The speed handover message appears once per game; the log
  records each one. If Recovery falls behind the game, the map returns after
  an in-game hour of calm at 1x; each further "fell behind" handover in a
  session doubles that wait, up to 16 hours.
- Orbital beams on or near a closed room with a grille, and some inputs
  from other mods (pressure changes, and
  sources of direct wind, pressure, mist or ground heat) hand the map over to
  Legacy the same way. A map with AO devices that Recovery does not support stays on Legacy.
- Keep grilles and cowls at least one cell from the map edge. There is no
  grille count limit. A map with more than 128 grilles and cowls, 1,024 ducts
  or fans, or a very large number or area of closed rooms hands over to Legacy, and can
  return once it is back within those sizes.
- Only the player's home map uses it; other maps stay on Legacy.
- A save made while Recovery runs needs this mod version to load the
  Recovery state. Keep a separate save before updating. Older builds can
  reject pending fan, mist or gas inputs on blocked cells even when the save
  uses the same R2 format. Reopen that save with the build that wrote it
  or restore the earlier copy before downgrading.
- Turning the setting off hands any running map back to
  Legacy, including one loaded from such a save.
