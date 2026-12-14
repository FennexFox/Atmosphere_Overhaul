using System;
using System.Diagnostics;
using System.Linq;
using System.Runtime.InteropServices;

namespace AtmosphereOverhaul.Simulation
{
    public sealed partial class LocalAtmosphereEngine
    {
        // Only the passive pair is assembled here. Unsupported branches must fail closed.
        internal sealed class LocalAtmosphereSettings
        {
            internal int PressureIterations = 24;
            internal float CompressibleSolver = 1, CompressibleAdaptive = 0;
            internal float TimeStep = .2f, PressureAccelerationScale = 2f, CompressibleSkyCoupling = .2f;
        }
        private bool FrozenPostSmoothActive => false;
        private int ChokeEvery => 4;
        private int DeflationEvery => 8;
        private sealed class RegressionSolveTrace
        {
            internal bool InteriorMic => throw new NotSupportedException();
            internal string ImmediateFault => throw new NotSupportedException();
        }
        private int[] PreparedJetBlock(DuctNetwork net, NozzlePump[] jets, int[][] groups) => throw new NotSupportedException();
        private int[] PreparedOpenBoundaryBlock(DuctNetwork net, int[][] groups) => throw new NotSupportedException();

        private sealed class WarmSample
        {
            internal bool Measure;
            internal float[] Pressure;
            internal double[] Flow;
            internal long Bytes, Ticks;
            internal int Steps;
        }

        private AffineDynamicSolve.Result MeasurePrepared(WarmSample sample, GuardedPortBlock.Input input, long serial,
            CoupledCoarseSystem basis, RestrictedAtmosphericSupport.Decision[] atmospheric, float h, float dt,
            float toSolver, float k, double[] initialFlow)
        {
            var settings = new LocalAtmosphereSettings();
            var scratch = new RestrictedAtmosphericSupport.Scratch(Size);
            var fixedInputs = new DynamicStateCheckpoint();
            CaptureAffineFixedInputs(fixedInputs, compAlpha, compPn, input.Omega);
            var selected = dispatch;
            Action require = () => {
                PreparationNeed(ReferenceEquals(RequireAffineDispatch(), selected) && ReferenceEquals(selected.Graph, Ducts)
                    && ProductionAffineScheduleEligible(settings), "prepared dispatch");
                RequireDynamicPreparation(Ducts);
                PreparationNeed(fixedInputs.Matches(), "fixed inputs");
            };
            require();
            long bytes = GC.GetAllocatedBytesForCurrentThread();
            long start = Stopwatch.GetTimestamp();
            var result = RunPreparedPassiveAffine(input, serial, Ducts, settings, basis, atmospheric,
                chokeBaseX, chokeBaseZ, compBeta, compRhs, h, dt, toSolver, k, require, initialFlow,
                null, null, null, null, null, null, bounded: true, supportScratch: scratch);
            sample.Ticks = Stopwatch.GetTimestamp() - start;
            sample.Bytes = GC.GetAllocatedBytesForCurrentThread() - bytes;
            require();
            return result;
        }

        private static void RunWarm()
        {
            const int warmups = 6, count = 16;
            Check(Environment.GetEnvironmentVariable("DOTNET_TieredCompilation") == "0", "unexpected JIT policy");
            foreach (int width in new[] { 13, 114 })
            {
                var samples = new WarmSample[count];
                // Unpacked independent control keeps all per-callback fixture assertions.
                var reference = new WarmSample();
                new LocalAtmosphereEngine(width, chokeRoom: true, benchmark: true).Run(
                    mic: width == 114, changeEpochs: false, haloOverBudget: width == 114, sample: reference);
                for (int i = -warmups; i < count; i++)
                {
                    var sample = new WarmSample { Measure = true };
                    var engine = new LocalAtmosphereEngine(width, chokeRoom: true, benchmark: true);
                    engine.Run(mic: width == 114, changeEpochs: false, haloOverBudget: width == 114, sample: sample);
                    Check(sample.Ticks > 0 && sample.Steps == reference.Steps &&
                        MemoryMarshal.AsBytes(sample.Pressure.AsSpan()).SequenceEqual(MemoryMarshal.AsBytes(reference.Pressure.AsSpan())) &&
                        MemoryMarshal.AsBytes(sample.Flow.AsSpan()).SequenceEqual(MemoryMarshal.AsBytes(reference.Flow.AsSpan())),
                        "nonrepeatable warm sample");
                    if (i >= 0) samples[i] = sample;
                }
                Console.WriteLine($"prepared 250x250 tiered=0 width={width} warmups={warmups} measured={count} " +
                    $"micSteps={reference.Steps} frequency={Stopwatch.Frequency}");
                Console.WriteLine("ticks=" + string.Join(",", samples.Select(s => s.Ticks)));
                Console.WriteLine("bytes=" + string.Join(",", samples.Select(s => s.Bytes)));
            }
        }
    }
}
