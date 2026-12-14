#if AO_B10_BOUNDED
using System;
using System.Diagnostics;
using System.IO;
using System.Runtime.InteropServices;
using Verse;
using Waylith;

namespace AtmosphereOverhaul.RimWorld
{
    /// <summary>Records the Waylith main-thread work bracket for an isolated replay.</summary>
    internal sealed class BoundedFrameRecorder
    {
        private enum FramePhase { BeforeFirst, Open, WorkDone, Enqueued }

        private struct Snapshot
        {
            internal long Timestamp;
            internal ulong CpuCycles;
            internal int Tick;
            internal int Gen0;
            internal int Gen1;
            internal int Gen2;
        }

        private struct Frame
        {
            internal Snapshot Start;
            internal Snapshot End;
            internal bool RenderEnqueued;
        }

        private const int MaxFrames = 65536;
        private const string Header = "frame,osThreadId,tickStart,tickEnd,startTimestamp,endTimestamp,stopwatchFrequency,cpuCycles,gen0Collections,gen1Collections,gen2Collections,renderEnqueued";
        private readonly Frame[] frames;
        private readonly EngineApplication application;
        private readonly TickManager clock;
        private readonly uint osThreadId;
        private Snapshot frameStart;
        private FramePhase phase;
        private int frameCount;
        private bool sawEnqueue;
        private bool attached;
        private string failure;

        internal BoundedFrameRecorder()
        {
            if (!OperatingSystem.IsWindows())
                throw new PlatformNotSupportedException("The isolated B10 frame recorder requires Windows.");
            application = EngineApplication.Instance;
            clock = Find.TickManager;
            osThreadId = GetCurrentThreadId();
            if (application == null || clock == null || osThreadId == 0 ||
                !QueryThreadCycleTime(GetCurrentThread(), out _))
                throw new InvalidOperationException("Missing Waylith frame recorder inputs.");

            frames = new Frame[MaxFrames];
            application.PrePollEvents += BeginFrame;
            application.MainThreadWorkDone += EndFrameWork;
            application.FrameEnqueued += MarkEnqueued;
            attached = true;
        }

        private bool CanObserve(EngineApplication source)
        {
            if (!attached || failure != null) return false;
            if (ReferenceEquals(source, application) && GetCurrentThreadId() == osThreadId &&
                ReferenceEquals(Find.TickManager, clock)) return true;
            failure = "Waylith frame recorder changed application, thread or game clock.";
            return false;
        }

        private bool TrySnapshot(out Snapshot value)
        {
            value = new Snapshot
            {
                Tick = clock.TicksGame,
                Gen0 = GC.CollectionCount(0),
                Gen1 = GC.CollectionCount(1),
                Gen2 = GC.CollectionCount(2),
                Timestamp = Stopwatch.GetTimestamp()
            };
            if (value.Tick >= 0 && value.Timestamp > 0 &&
                QueryThreadCycleTime(GetCurrentThread(), out value.CpuCycles)) return true;
            failure = "Unable to read the game clock or the main thread cycle counter.";
            return false;
        }

        private void BeginFrame(EngineApplication source)
        {
            if (!CanObserve(source)) return;
            if (phase == FramePhase.Open || frameCount == frames.Length)
            {
                failure = "Unbalanced Waylith frame start or sample buffer exhausted.";
                return;
            }
            if (!TrySnapshot(out frameStart)) return;
            if (frameCount != 0)
            {
                Snapshot previous = frames[frameCount - 1].End;
                if (frameStart.Tick != previous.Tick || frameStart.Timestamp < previous.Timestamp ||
                    frameStart.CpuCycles < previous.CpuCycles || frameStart.Gen0 < previous.Gen0 ||
                    frameStart.Gen1 < previous.Gen1 || frameStart.Gen2 < previous.Gen2)
                {
                    failure = "Waylith frame starts are inconsistent with the previous frame.";
                    return;
                }
            }
            phase = FramePhase.Open;
        }

        private void EndFrameWork(EngineApplication source)
        {
            if (!CanObserve(source) || phase == FramePhase.BeforeFirst) return;
            if (phase != FramePhase.Open)
            {
                failure = "Waylith completed frame work without a matching start.";
                return;
            }
            if (!TrySnapshot(out Snapshot end)) return;
            if (end.Tick < frameStart.Tick || end.Timestamp <= frameStart.Timestamp ||
                end.CpuCycles <= frameStart.CpuCycles || end.Gen0 < frameStart.Gen0 ||
                end.Gen1 < frameStart.Gen1 || end.Gen2 < frameStart.Gen2)
            {
                failure = "Waylith frame counters did not advance consistently.";
                return;
            }
            frames[frameCount++] = new Frame { Start = frameStart, End = end };
            phase = FramePhase.WorkDone;
        }

        private void MarkEnqueued(EngineApplication source)
        {
            if (!CanObserve(source) || phase == FramePhase.BeforeFirst) return;
            if (phase != FramePhase.WorkDone)
            {
                failure = "Waylith enqueued a frame without a matching work completion.";
                return;
            }
            frames[frameCount - 1].RenderEnqueued = true;
            sawEnqueue = true;
            phase = FramePhase.Enqueued;
        }

        internal void Finish(string directory, bool completed)
        {
            if (!attached)
            {
                if (completed) throw new InvalidOperationException("Waylith frame recorder already detached.");
                return;
            }
            attached = false;
            application.PrePollEvents -= BeginFrame;
            application.MainThreadWorkDone -= EndFrameWork;
            application.FrameEnqueued -= MarkEnqueued;
            if (!completed) return;

            // A finish during game update leaves the terminal frame open. A finish
            // during the work-done callback cannot yet establish its enqueue status.
            int completeFrames = phase == FramePhase.WorkDone ? frameCount - 1 : frameCount;
            if (failure != null || completeFrames == 0 || !sawEnqueue ||
                GetCurrentThreadId() != osThreadId || !ReferenceEquals(Find.TickManager, clock))
                throw new InvalidOperationException(failure ?? "Incomplete Waylith frame capture.");

            string path = Path.Combine(directory, "b10-frames.csv");
            string temporary = path + ".tmp";
            bool ownsTemporary = false;
            try
            {
                using (var stream = new FileStream(temporary, FileMode.CreateNew, FileAccess.Write, FileShare.None))
                {
                    ownsTemporary = true;
                    using (var writer = new StreamWriter(stream))
                    {
                        writer.WriteLine(Header);
                        for (int i = 0; i < completeFrames; i++)
                        {
                            Frame frame = frames[i];
                            Snapshot start = frame.Start;
                            Snapshot end = frame.End;
                            writer.WriteLine(FormattableString.Invariant(
                                $"{i},{osThreadId},{start.Tick},{end.Tick},{start.Timestamp},{end.Timestamp},{Stopwatch.Frequency},{end.CpuCycles - start.CpuCycles},{end.Gen0 - start.Gen0},{end.Gen1 - start.Gen1},{end.Gen2 - start.Gen2},{(frame.RenderEnqueued ? 1 : 0)}"));
                        }
                    }
                }
                File.Move(temporary, path);
                ownsTemporary = false;
            }
            catch
            {
                if (ownsTemporary)
                {
                    try { File.Delete(temporary); }
                    catch { /* Preserve the write or move failure. */ }
                }
                throw;
            }
        }

        [DllImport("kernel32.dll", ExactSpelling = true)]
        private static extern IntPtr GetCurrentThread();

        [DllImport("kernel32.dll", ExactSpelling = true)]
        private static extern uint GetCurrentThreadId();

        [DllImport("kernel32.dll", ExactSpelling = true, SetLastError = true)]
        [return: MarshalAs(UnmanagedType.Bool)]
        private static extern bool QueryThreadCycleTime(IntPtr thread, out ulong cycles);
    }
}
#endif
