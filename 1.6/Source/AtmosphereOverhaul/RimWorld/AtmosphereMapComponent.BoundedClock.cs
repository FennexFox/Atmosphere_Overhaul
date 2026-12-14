#if AO_B10_BOUNDED && AO_B10_INTERVAL
using System;
using System.Diagnostics;
using System.Globalization;
using System.IO;
using System.Threading.Tasks;
using AtmosphereOverhaul.Simulation;
using Verse;

namespace AtmosphereOverhaul.RimWorld
{
    public sealed partial class AtmosphereMapComponent
    {
        private bool FrameClockRequest(RegressionRun r)
        {
            string flag = B07bRequest("B10_FRAME_CLOCK");
            if (flag == "") return false;
            if (flag == "Coast")
            {
                B07bNeed(r.Coast && CoastReplay && r.Window.MeasureTarget == 150 && r.Window.WarmupTarget == 0 &&
                    r.DirectAffine && r.InteriorMic && b10PoweredFan && !r.MicTimingOnly &&
                    (r.Gate == null || (r.MapOwner == "EndpointFan" && HeldCoastReplay)) &&
                    !b07bPaced && !regressionTemporalProbe && (!b10DeliveryRequested ||
                    (r.Gate != null && HeldCoastReplay && (r.Delivery == "CoastBridge" || CoastDeliveryCapture))), "coast clock scope");
                return true;
            }
            r.ElapsedVent = flag == "ElapsedVent";
            string requested = B07bRequest("B10_SPEED");
            if (requested != "")
            {
                B07bNeed(FasterVentClock, "invalid faster clock");
                r.FrameSpeed = requested == "Fast" ? TimeSpeed.Fast : TimeSpeed.Superfast;
            }
            B07bNeed((flag == "1" || (r.ElapsedVent && (r.Gate == null ||
                (r.MapOwner == "StoppedFan" && requested == "")))) && autoFixture?.Name == "B" && autoFixture.GeometryVersion == 4 &&
                autoFixture.Partitioned && fixtureScenario == "Default" && r.Profile == LocalAtmosphereProfileMode.Off &&
                r.Window.WarmupTarget == 0 && r.Window.MeasureTarget == (r.InteriorMic && ExtendedStoppedReplay ? 150 : 40) && !b07bPaced && !b10PoweredFan &&
                !b10BoundedSplit && !b10DeliveryRequested && !regressionTemporalProbe &&
                (r.InteriorMic && r.DirectAffine && b10FanCandidate &&
                    (r.MicTimingOnly || (r.ElapsedVent && r.MapOwner=="StoppedFan" &&
                     B07bRequest("B10_POWERED_SERVICE")=="StoppedFan" && r.Gate==null)) ||
                 r.Solver == ExperimentalDuctSolverMode.Legacy && !r.DirectAffine && r.Gate == null) &&
                B07bRequest("FAN_SCHEDULE") == "0:0" && B07bRequest("VENT_SCHEDULE") == "0:0,10:1,30:0" &&
                B07bRequest("DOOR_SCHEDULE") == "0:0" && B07bRequest("GRILLE_PORT") == "insideA" &&
                B07bRequest("GRILLE_SCHEDULE") == "0:1" && B07bRequest("DUCT_SCHEDULE") == "0:1" &&
                B07bRequest("BASE_SHA256").Equals(
                    "989309E065A88DE36D89A9541A23462A1734E7A93EC55BCCB15A4DA510A037DD",
                    StringComparison.OrdinalIgnoreCase), "unsupported frame clock request");
            return true;
        }

        // Observation only. Never wait, synchronize, or consume a handle in the prefix.
        private sealed class PlaybackClock
        {
            private struct Due
            {
                internal int Tick, Local, Patch, Gas;
                internal long When;
                internal bool Veto;
            }

            private struct Cycle
            {
                internal int Launch, Sync, Source, Represented, Pending;
                internal long Begin, End;
            }

            private readonly Cycle[] cycles;
            private readonly TimeSpeed speed;
            internal PlaybackClock(int count, TimeSpeed speed)
            {
                cycles = new Cycle[count];
                this.speed = speed;
            }
            private readonly Due[] attempts = new Due[65536];
            private readonly BoundedFrameRecorder frames = new BoundedFrameRecorder();
            private int dueCount, started, synced;
            private int ventRequested, ventApplied;
            private readonly string[] ventService = new string[2];

            // The pre-tick observer only timestamps requests. The existing world
            // edit still runs at a safe launch after collecting the last worker.
            internal int VentSlot(bool pendingService, int? inputEnd = null)
            {
                int tick = Find.TickManager.TicksGame;
                B07bNeed(!invalid && tick >= 6 && (tick % 6 == 0 || pendingService && started > 0) && started == synced &&
                    ventRequested == (tick < 66 ? 0 : tick < 186 ? 1 : 2) &&
                    ventRequested - ventApplied <= 1, "missing or superseded vent request");
                if (inputEnd.HasValue)
                    B07bNeed(inputEnd == (started + 1) * 6 && inputEnd <= tick, "unowned elapsed vent cut");
                return (inputEnd ?? tick) / 6 - 1;
            }

            internal void VentServiced(bool open, int slot)
            {
                int eligible = slot < 10 ? 0 : slot < 30 ? 1 : 2;
                B07bNeed(ventApplied <= eligible && eligible <= ventRequested &&
                    open == (eligible == 1), "elapsed vent state mismatch");
                if (ventApplied == eligible) return;
                ventService[ventApplied++] = string.Format(CultureInfo.InvariantCulture,
                    "{0},{1},{2},{3}", open ? 66 : 186, Find.TickManager.TicksGame, started + 1, open ? 1 : 0);
            }
            private bool invalid;
            private static int State(Task handle) => handle == null ? 0 : handle.IsCompleted ? 2 : 1;

            internal int Observe(AtmosphereMapComponent owner, TickManager clock)
            {
                int next = clock.TicksGame + 1;
                if (next % 6 != 0) return -1;
                if (dueCount == attempts.Length || clock.CurTimeSpeed != speed || clock != Find.TickManager)
                {
                    invalid = true;
                    return -1;
                }
                if (owner.regressionRun.ElapsedVent && (next == 66 || next == 186))
                {
                    // A later prefix can veto even after the local gate releases.
                    // The unchanged tick identifies the still-pending command.
                    int prior = next == 66 ? 0 : 1;
                    bool retry = dueCount > 0 && attempts[dueCount - 1].Tick == next;
                    if (ventApplied != prior || ventRequested != prior + (retry ? 1 : 0)) invalid = true;
                    else if (!retry) ventRequested++;
                }
                attempts[dueCount] = new Due { Tick = next, When = Stopwatch.GetTimestamp(),
                    Local = State(owner.simulationTask), Patch = State(owner.patchSimulationTask),
                    Gas = State(owner.gasManager.B07bPendingTask) };
                return dueCount++;
            }

            internal void Veto(int i)
            {
                if (i < 0) invalid = true;
                else attempts[i].Veto = true;
            }

            internal void Launch(AtmosphereMapComponent owner)
            {
                int tick = Find.TickManager.TicksGame;
                bool pendingService = started > 0 && owner.regressionRun?.Service != null && owner.coarseSimulationPending;
                B07bNeed(started == synced && started < cycles.Length &&
                    (pendingService || ((started == 0 ? tick == 6 : tick % 6 == 0) && owner.map.IsHashIntervalTick(6))) &&
                    AtmosphereOverhaulSettings.SimulationIntervalTicks == 6 &&
                    owner.settings.TimeStep == .2f && owner.settings.PressureIterations == 24 &&
                    Find.TickManager.CurTimeSpeed == speed, "frame clock launch identity");
                cycles[started++] = new Cycle { Launch = tick, Begin = Stopwatch.GetTimestamp() };
            }

            internal void Sync(AtmosphereMapComponent owner)
            {
                long now = Stopwatch.GetTimestamp();
                B07bNeed((Find.TickManager.CurTimeSpeed == speed || (started == cycles.Length && owner.PausedCoastSync(this))) &&
                    started == synced + 1 && owner.lastSynchronizedSimulationTick == cycles[synced].Launch,
                    "frame clock synchronization owner");
                cycles[synced].End = now;
                cycles[synced].Sync = Find.TickManager.TicksGame;
                // The historical sourceTicks column is the physical launch gap.
                // A delayed worker can consume a different interval.
                cycles[synced].Source = cycles[synced].Launch - (synced == 0 ? 0 : cycles[synced - 1].Launch);
                cycles[synced].Represented = 6;
#if AO_B10_RECOVERY
                if (owner.recovery != null)
                    cycles[synced].Represented = owner.lastCompletedSimulationElapsedGameTicks;
                else
#endif
                    B07bNeed(cycles[synced].Source == owner.lastCompletedSimulationElapsedGameTicks, "clock launch spacing");
                cycles[synced].Pending = owner.gasManager.HasPendingDuctGas ? 1 : 0;
                synced++;
            }

            internal void Finish(string directory, bool completed)
            {
                frames.Finish(directory, completed);
                if (!completed) return;
                B07bNeed(!invalid && started == cycles.Length && synced == started, "frame clock evidence incomplete");
                if (ventRequested != 0)
                {
                    B07bNeed(ventApplied == 2, "incomplete elapsed vent edits");
                    File.WriteAllLines(Path.Combine(directory, "b10-vent-service.csv"),
                        new[] { "requestedTick,launchTick,cycle,open", ventService[0], ventService[1] });
                }
                using (var output = new StreamWriter(Path.Combine(directory,"b10-due.csv")))
                {
                    output.WriteLine("tick,timestamp,local,patch,gas,veto");
                    for (int i = 0; i < dueCount; i++)
                    {
                        var d = attempts[i];
                        output.WriteLine(string.Format(CultureInfo.InvariantCulture,"{0},{1},{2},{3},{4},{5}",
                            d.Tick,d.When,d.Local,d.Patch,d.Gas,d.Veto ? 1 : 0));
                    }
                }
                using (var output = new StreamWriter(Path.Combine(directory,"b10-clock-cycles.csv")))
                {
                    output.WriteLine("cycle,launchTick,syncTick,sourceTicks,representedTicks,launchTimestamp,syncTimestamp,pending");
                    for (int i = 0; i < synced; i++)
                    {
                        var c = cycles[i];
                        output.WriteLine(string.Format(CultureInfo.InvariantCulture,"{0},{1},{2},{3},{4},{5},{6},{7}",
                            i+1,c.Launch,c.Sync,c.Source,c.Represented,c.Begin,c.End,c.Pending));
                    }
                }
            }
        }
    }
}
#endif
