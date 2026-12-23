# Testing the Fork Alpha

This guide describes the fork-alpha-1 build (52ac2bd). Later builds leave Duct
Recovery off and correct the standard model instead. To test Recovery in one of
them, turn the setting on in step 5.

This build of Atmosphere Overhaul (AO) tries a new solver, **Duct Recovery**,
for floor ducts, grilles and duct fans. It should stop duct air from flipping
back and forth and from cooling rooms that ought to stay warm. RimWorld 1.7
only. It is a test build: expect faults, and keep copies of your saves.

## Install

1. **Copy your saves first.** A save made while Duct Recovery runs may not
   load in the original AO or in an older test build. Start from a copy.
2. Disable the original Atmosphere Overhaul. This build replaces it and uses
   the same mod ID, so never enable both. Harmony is still required.
3. Put the packaged test build in RimWorld's `Mods` folder. Do not use a ZIP
   of the source repository: the DLLs in it are old.
4. In the mod list, enable **Atmosphere Overhaul (Fork Alpha)** and restart.
5. In its mod settings, check that *Duct Recovery solver (experimental)* is
   on and note the **build ID** in gray below it.

To go back, remove this build, enable the original and load the copy from
step 1. Copy your save again before each update of the test build.

## What to expect

- **Duct Recovery works at 1x speed only.** At 2x and 3x the map uses the
  standard AO model, called Legacy, and Recovery returns shortly after you
  are back at 1x. Legacy can still cool small ducted rooms badly, so rooms
  that get cold during fast play are a known problem.
- **The first 1,200 ticks after a load (20 seconds at 1x) are slow.** A
  "behind" message there is normal if it stops afterwards.
- **Many grilles cost time.** On our one test map and PC, 32 grilles ran
  well, 64 were near the limit and 128 could not keep up. Your limit depends
  on your PC and map. When Recovery cannot keep up, the map switches to
  Legacy and tries again after an in-game hour or longer.
- **Some maps and events use Legacy.** Only your home map uses Recovery.
  More than 128 grilles and cowls and some effects of other mods also
  switch the map to Legacy. A message gives the reason.
- Keep grilles and roof cowls at least one cell from the map edge.

**If a letter says "Duct Recovery stopped"**, saving is blocked on purpose.
Do not force a save. Copy the log, then reload your last good save. Please
always report this one.

## What to report

- A "Duct Recovery stopped" letter, a crash, or a save that does not load.
- At 1x: duct air that keeps reversing, or a room that heats, cools, or loses
  or gains air with no visible reason.
- Repeated "behind" messages at 1x later than 1,200 ticks after a load.
- An AO building that does nothing, or that you cannot build.

Cold rooms after fast play need no report, unless they stay cold at 1x.

## How to report

Open a [new issue](https://github.com/FennexFox/Atmosphere_Overhaul/issues/new)
on this fork, one problem per issue, and paste the form below into it. Do not
report test build problems to the original mod.

If you can, turn on the summary line first: enable RimWorld's Development mode, then tick
*Recovery summary log (diagnostics)* in the AO settings. It adds one line to
the log every 2,500 ticks (about 42 seconds at 1x). Play on at 1x until at
least two lines are written after the problem starts.

Copy the log before you restart the game, because the next start replaces it.
On Windows it is
`%USERPROFILE%\AppData\LocalLow\Ludeon Studios\RimWorld by Ludeon Studios\Player.log`.

Copy this form and fill in what you know:

```text
Build ID:
What happened:
What I expected:
Last thing I did before it:
Game speed, and time since the last load:
Did it happen again after a reload?
About how many grilles and roof cowls on the map:
Duct Recovery setting (on/off) and other AO settings I changed:
DLCs:
Mod list:
CPU and memory:
Attached: Player.log / save copy / screenshot
Lines from the log with "Recovery summary map":
```

Drag the log and a ZIP of the save into the issue. If the ZIP is too large
for GitHub, put it on a file sharing site and add the link. Issues are public,
and the log can contain your Windows user name, so check it before you post.

The log and the save matter most. A save from just before the problem is
better than one from after it.
