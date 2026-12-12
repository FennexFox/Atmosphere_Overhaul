using System;
using System.Diagnostics;
using System.IO;
using System.Linq;
using System.Runtime.InteropServices;
using System.Text.Json;
using AtmosphereOverhaul.Simulation;
using Block = AtmosphereOverhaul.Simulation.GuardedPortBlock;

internal static class CostReplay
{
    private const string ArchiveSha = "163b7c55b1a9bb7318aafbe69e4ace3ee2268cb6bb9026e106f5178fbfc9159f";
    private const string RunId = "20261210_151743_162_4f44cef7857f47beb90892612a95d9f2";
    private const int Warmups = 3;
    private const int Samples = 9;
    private static readonly int[] Ends = { 4, 8, 12, 16, 20, 23, 24 };
    private static readonly int[] Distributed = { 6, 6, 6, 6, 6, 3, 3 };
    private static readonly int[] AfterWarmStart = { 0, 6, 6, 6, 6, 6, 6 };

    private sealed record Schedule(string Name, int[] Steps, bool Balance = false, bool Sparse = false,
        bool WarmStart = false, bool Pcg = false);

    private static readonly Schedule[] Schedules = {
        new("sor24", new int[Ends.Length]),
        new("grid36Sor7", Distributed),
        new("denseBalanced36Sor7", Distributed, Balance: true),
        new("sparseBalanced36Sor7", Distributed, Balance: true, Sparse: true),
        new("sparseBalanced36Sor10", AfterWarmStart, Balance: true, Sparse: true, WarmStart: true)
    };

    private sealed record Window(float[] X, float[] Z, float[] Beta, float[] Rhs, float[] Pressure, double[] Flow)
    {
        internal void Refresh(DynamicGuardedSolve.Update update)
        {
            Array.Copy(X, update.X, X.Length);
            Array.Copy(Z, update.Z, Z.Length);
            Array.Copy(Beta, update.Beta, Beta.Length);
            Array.Copy(Rhs, update.Rhs, Rhs.Length);
        }
    }

    private sealed class Fixture
    {
        internal readonly Window[] Windows;
        internal readonly Block.Input Seed;
        internal readonly DynamicOperatorEpoch.Topology Topology;
        internal readonly int ActiveRows;

        internal Fixture(string path)
        {
            using var document = JsonDocument.Parse(File.ReadAllBytes(path));
            var raw = document.RootElement;
            T Read<T>(string key) => raw.GetProperty(key).Deserialize<T>();
            var windows = Read<JsonElement[]>("windows");
            Require(Read<string>("schema") == "ao.b10.changed-epoch-replay.v1" &&
                    Read<string>("runId") == RunId && Read<string>("archiveSha") == ArchiveSha &&
                    windows.Select(w => w.GetProperty("last").GetInt32()).SequenceEqual(Ends) &&
                    windows.Select(w => w.GetProperty("epoch").GetInt32()).SequenceEqual(Enumerable.Range(1, Ends.Length)),
                    "unexpected cost fixture identity or cadence");

            Windows = windows.Select(w => new Window(Field<float>(w, "x"), Field<float>(w, "z"),
                Field<float>(w, "beta"), Field<float>(w, "rhs"), Field<float>(w, "pressureOut"),
                Field<double>(w, "flowOut"))).ToArray();
            var packed = Read<double[]>("packedY");
            var ports = Read<int[]>("portCells");
            Require(ports.SequenceEqual(new[] { 2578, 2585 }) && packed.Length == 4, "unexpected fixture ports");
            Seed = new Block.Input {
                Width = Read<int>("width"), Height = Read<int>("height"), Sweeps = 24, Ports = ports,
                Mask = Read<float[]>("mask"), Alpha = Read<float[]>("alpha"), Pn = Read<float[]>("pn"),
                Omega = Read<float[]>("omega"), X = Windows[0].X, Z = Windows[0].Z,
                Beta = Windows[0].Beta, Rhs = Windows[0].Rhs, CoarseGroups = Read<int[][]>("groups"),
                Pressure = Field<float>(windows[0], "pressureIn"), InitialFlow = Field<double>(windows[0], "flowIn"),
                Y = new double[,] { { packed[0], packed[1] }, { packed[2], packed[3] } }, F0 = Read<double[]>("f0"),
                PaPerUnit = Read<double>("paPerUnit"), FPerQ = Read<double>("fPerQ"),
                PressureLimitPa = Read<double>("pressureLimitPa"), FlowLimitQ = Read<double>("flowLimitQ"),
                CertifyCombinedDominance = true
            };
            Topology = new DynamicOperatorEpoch.Topology {
                AirStamp = Read<int>("airStamp"), DuctPrepareSerial = Read<long>("generation"),
                GrilleOpen = Read<int[]>("open").Select(n => n == 1).ToArray(),
                GrilleComponents = Read<int[]>("components")
            };
            for (int y = 1; y < Seed.Height - 1; y++)
                for (int x = 1; x < Seed.Width - 1; x++)
                    if (Seed.Mask[y * Seed.Width + x] > 0f) ActiveRows++;
        }

        internal void Evaluate(float[] pressure, double[] flow)
        {
            for (int g = 0; g < Seed.Ports.Length; g++)
            {
                flow[g] = Seed.F0[g];
                for (int h = 0; h < Seed.Ports.Length; h++)
                    flow[g] += Seed.Y[g, h] * pressure[Seed.Ports[h]];
            }
        }
    }

    private sealed class Work
    {
        public int Epochs, Refreshes, Factors, Sweeps, ColorPasses, PortBlockSolves;
        public int CoarseOpportunities, CoarseApplied, CoarseSkipped, KrylovSteps, Restarts;
        public int TrueResidualProducts, FullProducts, GridSolves, DotProducts, AxpyUpdates;
        public int SetupProducts, ProjectionProducts, ProjectionRows, ProjectedSolves;
        public long SetupRowVisits, ProjectionRowVisits, FullProductRowVisits, SorActiveUpdates;
    }

    private readonly record struct Stamp(long Ticks, long Bytes)
    {
        internal static Stamp Now() => new(Stopwatch.GetTimestamp(), GC.GetAllocatedBytesForCurrentThread());
        public static Stamp operator -(Stamp a, Stamp b) => new(a.Ticks - b.Ticks, a.Bytes - b.Bytes);
        public static Stamp operator +(Stamp a, Stamp b) => new(a.Ticks + b.Ticks, a.Bytes + b.Bytes);
    }

    private sealed record Result(Block.Result[] Windows, Block.Input Final, Work Work,
        Stamp Total, Stamp Barriers, Stamp Factor, Stamp Gmres, Stamp Guard);

    private static T[] Field<T>(JsonElement element, string key) => element.GetProperty(key).Deserialize<T[]>();
    private static T[] Copy<T>(T[] array) => (T[])array.Clone();
    private static bool BitwiseEqual<T>(T[] a, T[] b) where T : unmanaged
        => MemoryMarshal.AsBytes(a.AsSpan()).SequenceEqual(MemoryMarshal.AsBytes(b.AsSpan()));

    private static void Require(bool ok, string message)
    {
        if (!ok) throw new InvalidOperationException("CostReplay: " + message);
    }

    // The detached replay mirrors the source adapter's ownership copies. A window
    // borrows the accepted operator under its lease; its pressure stays solve-local.
    private static Block.Input Input(Block.Input a, int sweeps, bool coarse, Action<float[], double[]> evaluate,
        bool detach = false) => new() {
            Width = a.Width, Height = a.Height, Sweeps = sweeps, Pressure = detach ? Copy(a.Pressure) : a.Pressure,
            Mask = detach ? Copy(a.Mask) : a.Mask, Alpha = detach ? Copy(a.Alpha) : a.Alpha,
            Beta = detach ? Copy(a.Beta) : a.Beta, Pn = detach ? Copy(a.Pn) : a.Pn, Rhs = detach ? Copy(a.Rhs) : a.Rhs,
            X = detach ? Copy(a.X) : a.X, Z = detach ? Copy(a.Z) : a.Z, Omega = detach ? Copy(a.Omega) : a.Omega,
            Ports = detach ? Copy(a.Ports) : a.Ports, Y = detach ? (double[,])a.Y.Clone() : a.Y,
            F0 = detach ? Copy(a.F0) : a.F0, InitialFlow = detach ? Copy(a.InitialFlow) : a.InitialFlow,
            PaPerUnit = a.PaPerUnit, FPerQ = a.FPerQ, PressureLimitPa = a.PressureLimitPa, FlowLimitQ = a.FlowLimitQ,
            CertifyCombinedDominance = a.CertifyCombinedDominance, Evaluate = evaluate,
            CoarseGroups = !coarse ? null : detach ? Array.ConvertAll(a.CoarseGroups, Copy) : a.CoarseGroups
        };

    private static Result Execute(Fixture fixture, bool changed, Schedule schedule, bool reuseScratch = false)
    {
        Stamp start = Stamp.Now(), factorTime = default, gmresTime = default, guardTime = default;
        Block.RequireAffineSeed(fixture.Seed, false);
        var sourceTopology = fixture.Topology;
        var topology = new DynamicOperatorEpoch.Topology {
            AirStamp = sourceTopology.AirStamp, DuctPrepareSerial = sourceTopology.DuctPrepareSerial,
            GrilleOpen = Copy(sourceTopology.GrilleOpen), GrilleComponents = Copy(sourceTopology.GrilleComponents)
        };
        var a = Input(fixture.Seed, 24, true, fixture.Evaluate, detach: true);
        var epoch = new DynamicOperatorEpoch();
        Require(epoch.Observe(a, topology) == DynamicOperatorEpoch.Change.Initial, "initial epoch");
        var windows = new Block.Result[Ends.Length];
        var work = new Work();
        GridOnlyGmres factor = null;
        GridOnlyGmres.Scratch sharedScratch = null;
        int done = 0;
        for (int i = 0; i < Ends.Length; i++)
        {
            int end = Ends[i];
            bool coarse = end is 8 or 16 or 24;
            var lease = epoch.Current;
            epoch.RequireCurrent(lease, a, topology);
            int budget = schedule.Steps[i];
            if (budget > 0)
            {
                if (factor == null)
                {
                    Stamp beforeFactor = Stamp.Now();
                    if (reuseScratch && sharedScratch == null)
                        sharedScratch = new GridOnlyGmres.Scratch(a.Mask.Length);
                    factor = GridOnlyGmres.Create(a, epoch, lease, topology,
                        schedule.Balance, schedule.Sparse, sharedScratch, pcg:schedule.Pcg);
                    factorTime += Stamp.Now() - beforeFactor;
                    work.Factors++;
                    work.SetupProducts += factor.SetupProducts;
                    work.SetupRowVisits += (long)factor.SetupProducts * factor.ProjectionRows;
                    work.ProjectionRows = Math.Max(work.ProjectionRows, factor.ProjectionRows);
                }

                Stamp beforeGmres = Stamp.Now();
                var correction = factor.Correct(a, topology, budget);
                gmresTime += Stamp.Now() - beforeGmres;
                int lastStep = 0;
                foreach (var checkpoint in correction.Checkpoints)
                {
                    int steps = checkpoint.KrylovSteps - lastStep;
                    work.DotProducts += schedule.Pcg ? 2*steps : (steps + 1) * (steps + 1);
                    work.AxpyUpdates += schedule.Pcg ? 3*steps-1 : steps * (steps + 2);
                    lastStep = checkpoint.KrylovSteps;
                }
                work.KrylovSteps += lastStep;
                work.Restarts += correction.Checkpoints.Count;
                work.TrueResidualProducts += correction.Checkpoints.Count * 2;
                work.FullProducts += correction.MatrixProducts;
                work.FullProductRowVisits += (long)correction.MatrixProducts * fixture.ActiveRows;
                work.GridSolves += correction.PreconditionerApplications;
                work.ProjectionProducts += correction.ProjectionProducts;
                work.ProjectionRowVisits += (long)factor.ProjectionRows * correction.ProjectionProducts;
                work.ProjectedSolves += correction.ProjectionProducts;
            }

            int sweeps = budget == 0 ? end - done : 1;
            var guardInput = Input(a, sweeps, coarse, a.Evaluate);
            Stamp beforeGuard = Stamp.Now();
            var result = Block.SolveAffine(guardInput);
            guardTime += Stamp.Now() - beforeGuard;
            epoch.RequireCurrent(lease, a, topology);
            Require(result.Frames.Count == sweeps, "guarded sweep count");
            for (int j = 0; j < result.Frames.Count; j++)
            {
                var frame = result.Frames[j];
                Require((frame.CoarseRows != null) == (coarse && j == sweeps - 1), "coarse opportunity cadence");
                if (frame.CoarseRows == null) continue;
                work.CoarseOpportunities++;
                if (frame.CoarseSkippedEnergy) work.CoarseSkipped++;
                else work.CoarseApplied++;
            }
            work.Sweeps += sweeps;
            work.ColorPasses += 2 * sweeps;
            work.PortBlockSolves += sweeps;
            work.SorActiveUpdates += (long)sweeps * (fixture.ActiveRows - result.Cells.Length);
            windows[i] = result;
            a.Pressure = result.Pressure;
            a.InitialFlow = result.Flow;
            done = end;
            if (i + 1 == Ends.Length) continue;

            // The fixed arm still crosses all six callback boundaries, including
            // the final one, and pays the same detached ownership cost.
            var update = new DynamicGuardedSolve.Update(a, done, done == 23);
            if (changed) fixture.Windows[i + 1].Refresh(update);
            work.Refreshes++;
            a.X = Copy(update.X);
            a.Z = Copy(update.Z);
            a.Beta = Copy(update.Beta);
            a.Rhs = Copy(update.Rhs);
            var change = epoch.Observe(a, topology);
            Require(change == (changed ? DynamicOperatorEpoch.Change.Atmosphere : DynamicOperatorEpoch.Change.None),
                    "unexpected refresh change");
            if (change != DynamicOperatorEpoch.Change.None) factor = null;
        }
        epoch.RequireCurrent(epoch.Current, a, topology);
        work.Epochs = checked((int)epoch.Current.Version);
        var final = Input(a, 24, true, null, detach: true);
        Stamp total = Stamp.Now() - start;
        return new Result(windows, final, work, total, total - factorTime - gmresTime - guardTime,
            factorTime, gmresTime, guardTime);
    }

    private static void Validate(Fixture fixture, bool changed, Schedule schedule, Result result)
    {
        var work = result.Work;
        int restarts = schedule.Steps.Count(k => k > 0);
        Require(work.Refreshes == 6 && work.Epochs == (changed ? 7 : 1) &&
                work.Factors == (changed || restarts == 0 ? restarts : 1) &&
                work.Sweeps == (restarts == 0 ? 24 : schedule.WarmStart ? 10 : 7) &&
                work.CoarseOpportunities == 3, "replay work differs from its schedule");
        Require(work.KrylovSteps == schedule.Steps.Sum() && work.Restarts == restarts &&
                work.FullProducts == work.KrylovSteps + 2 * restarts &&
                work.GridSolves == work.KrylovSteps + (schedule.Pcg ? 0 : restarts) &&
                work.ProjectionProducts == (schedule.Balance ? 2 * work.GridSolves : 0) &&
                work.SetupProducts == (schedule.Balance ? fixture.Seed.CoarseGroups.Length * work.Factors : 0),
                "Krylov work differs from its schedule");
        Require(BitwiseEqual(result.Final.Pressure, result.Windows[^1].Pressure) &&
                BitwiseEqual(result.Final.InitialFlow, result.Windows[^1].Flow), "final detach state mismatch");
    }

    private static void RequireEquivalent(Block.Result a, Block.Result b)
    {
        Require(BitwiseEqual(a.Pressure, b.Pressure) && BitwiseEqual(a.Flow, b.Flow) &&
                a.Frames.Select(f => (f.CoarseRows != null, f.CoarseSkippedEnergy))
                    .SequenceEqual(b.Frames.Select(f => (f.CoarseRows != null, f.CoarseSkippedEnergy))),
                "pressure, flow or coarse decision mismatch");
    }

    private static void VerifySourceControl(Fixture fixture, bool changed, Result control)
    {
        int next = 0;
        var source = DynamicGuardedSolve.RunAffine(fixture.Seed, fixture.Topology, update => {
            Require(update.CompletedSweeps == Ends[next] && update.IsFinal == (next == 5), "source boundary mismatch");
            next++;
            if (changed) fixture.Windows[next].Refresh(update);
        }, fixture.Evaluate);
        Require(source.FinalEpoch == control.Work.Epochs && next == control.Work.Refreshes, "source epoch mismatch");
        for (int i = 0; i < Ends.Length; i++)
        {
            var window = source.Windows[i];
            Require(window.LastSweep == Ends[i], "source window mismatch");
            RequireEquivalent(window.Solve, control.Windows[i]);
            if (changed)
                Require(BitwiseEqual(window.Solve.Pressure, fixture.Windows[i].Pressure) &&
                        BitwiseEqual(window.Solve.Flow, fixture.Windows[i].Flow), "archived terminal state mismatch");
        }
    }

    private static object Bounds(Schedule schedule)
    {
        int[] lengths = schedule.Steps.Where(k => k > 0).ToArray();
        int factors = lengths.Length, steps = lengths.Sum();
        int gridSolves = steps + factors, fullProducts = steps + 2 * factors;
        int projectedSolves = schedule.Balance ? 2 * gridSolves : 0;
        int setupProducts = schedule.Balance ? factors * Block.MaxCoarseGroups : 0;
        int projectedRows = !schedule.Balance ? 0 : schedule.Sparse
            ? Math.Min(Block.MaxCells, 5 * Block.MaxCoarseCells + Block.MaxPorts) : Block.MaxCells;
        int sweeps = factors == 0 ? 24 : schedule.WarmStart ? 10 : 7;
        return new {
            refreshes = 6, guardedWindows = 7, coarseOpportunities = 3, factors, sweeps, colorPasses = 2 * sweeps,
            portBlockSolves = sweeps, sorActiveUpdates = (long)sweeps * Block.MaxCells, steps, fullProducts,
            gridSolves, projectedSolves, setupProducts, projectedRows,
            fullProductRowVisits = (long)fullProducts * Block.MaxCells,
            additionalProjectedRowVisits = (long)(projectedSolves + setupProducts) * projectedRows,
            dotProducts = lengths.Sum(k => (k + 1) * (k + 1)),
            axpyUpdates = lengths.Sum(k => k * (k + 2)),
            largestBasisPayloadBytes = factors == 0 ? 0 : (long)(lengths.Max() + 1) * Block.MaxCells * sizeof(double)
        };
    }

    private static object Summarize(Result[] results, Func<Result, Stamp> phase)
    {
        var ticks = results.Select(r => phase(r).Ticks).Order().ToArray();
        var bytes = results.Select(r => phase(r).Bytes).Order().ToArray();
        double Ms(long stamp) => (double)stamp * 1000 / Stopwatch.Frequency;
        return new {
            minMs = Ms(ticks[0]), medianMs = Ms(ticks[Samples / 2]), maxMs = Ms(ticks[^1]),
            minAllocatedBytes = bytes[0], medianAllocatedBytes = bytes[Samples / 2], maxAllocatedBytes = bytes[^1]
        };
    }

    private static object CompareScratchReuse(Fixture fixture, bool changed, Schedule schedule)
    {
        // The paired arms differ only in whether
        // their managed Krylov scratch lives for one correction or the full run.
        var freshCheck = Execute(fixture, changed, schedule);
        var reusedCheck = Execute(fixture, changed, schedule, reuseScratch: true);
        Validate(fixture, changed, schedule, freshCheck);
        Validate(fixture, changed, schedule, reusedCheck);
        for (int w = 0; w < Ends.Length; w++)
            RequireEquivalent(freshCheck.Windows[w], reusedCheck.Windows[w]);

        var results = new[] { new Result[Samples], new Result[Samples] };
        for (int round = -Warmups; round < Samples; round++)
            for (int offset = 0; offset < 2; offset++)
            {
                int arm = (round + Warmups + offset) % 2;
                var result = Execute(fixture, changed, schedule, reuseScratch: arm == 1);
                if (round >= 0)
                    results[arm][round] = result with { Windows = null, Final = null, Work = null };
            }

        long[] freshBytes = results[0].Select(r => r.Total.Bytes).Order().ToArray();
        long[] reusedBytes = results[1].Select(r => r.Total.Bytes).Order().ToArray();
        return new {
            schedule = schedule.Name,
            windowsBitwiseEqual = true,
            freshPerCorrection = new {
                total = Summarize(results[0], r => r.Total),
                factor = Summarize(results[0], r => r.Factor),
                gmres = Summarize(results[0], r => r.Gmres)
            },
            sharedAcrossWindowsAndEpochs = new {
                total = Summarize(results[1], r => r.Total),
                factor = Summarize(results[1], r => r.Factor),
                gmres = Summarize(results[1], r => r.Gmres)
            },
            medianTotalAllocatedBytesSaved = freshBytes[Samples / 2] - reusedBytes[Samples / 2]
        };
    }

    private static object Compare(Fixture fixture, bool changed)
    {
        var checks = Schedules.Select(schedule => Execute(fixture, changed, schedule)).ToArray();
        for (int i = 0; i < Schedules.Length; i++) Validate(fixture, changed, Schedules[i], checks[i]);
        VerifySourceControl(fixture, changed, checks[0]);
        for (int w = 0; w < Ends.Length; w++) RequireEquivalent(checks[2].Windows[w], checks[3].Windows[w]);
        var work = checks.Select(r => r.Work).ToArray();

        // Rotate the order within each round. Retain only the stamps while
        // sampling so prior runs do not extend the lifetime of the solve state.
        var results = Schedules.Select(_ => new Result[Samples]).ToArray();
        for (int round = -Warmups; round < Samples; round++)
            for (int offset = 0; offset < Schedules.Length; offset++)
            {
                int i = (round + Warmups + offset) % Schedules.Length;
                var result = Execute(fixture, changed, Schedules[i]);
                if (round >= 0)
                    results[i][round] = result with { Windows = null, Final = null, Work = null };
            }

        return new {
            scenario = changed ? "sixArchivedChanges" : "fixedFirstOperator",
            baselineMatchesSource = true, denseSparseBitwiseWindows = true,
            scratchReuse = CompareScratchReuse(fixture, changed, Schedules[3]),
            predictorReuse = CompareScratchReuse(fixture, changed, Schedules[4]),
            schedules = Schedules.Select((schedule, i) => new {
                schedule.Name, stepsByWindow = schedule.Steps, work = work[i],
                total = Summarize(results[i], r => r.Total), ownershipAndBarriers = Summarize(results[i], r => r.Barriers),
                factor = Summarize(results[i], r => r.Factor), gmres = Summarize(results[i], r => r.Gmres),
                guardedSolve = Summarize(results[i], r => r.Guard),
                samplesMs = results[i].Select(r => (double)r.Total.Ticks * 1000 / Stopwatch.Frequency).ToArray()
            }).ToArray()
        };
    }

    internal static DynamicGuardedSolve.Result RunPredictor(string path,Action<DynamicGuardedSolve.Update> refresh)
    {
        var fixture=new Fixture(path);
        return DynamicGuardedSolve.RunPredictor(fixture.Seed,fixture.Topology,refresh,fixture.Evaluate);
    }

    internal static int CompareKrylov(string path,string output)
    {
        var fixture=new Fixture(path);
        var schedules=new[]{Schedules[0],Schedules[4],Schedules[4] with {Name="pcg36Sor10",Pcg=true},
            Schedules[4] with {Name="pcg42Sor10",Pcg=true,Steps=new[]{0,7,7,7,7,7,7}}};
        object RunPair(bool changed)
        {
            var checks=schedules.Select(s=>Execute(fixture,changed,s,true)).ToArray();
            VerifySourceControl(fixture,changed,checks[0]);
            for(int i=0;i<checks.Length;i++) Validate(fixture,changed,schedules[i],checks[i]);
            var results=schedules.Select(_=>new Result[Samples]).ToArray();
            for(int round=-Warmups;round<Samples;round++)
                for(int j=0;j<schedules.Length;j++)
                {
                    int i=(round+Warmups+j)%schedules.Length;
                    var r=Execute(fixture,changed,schedules[i],true);
                    for(int w=0;w<Ends.Length;w++) RequireEquivalent(r.Windows[w],checks[i].Windows[w]);
                    if(round>=0) results[i][round]=r with { Windows=null,Final=null,Work=null };
                }
            return schedules.Select((s,i)=>new {s.Name,checks[i].Work,
                total=Summarize(results[i],r=>r.Total),setup=Summarize(results[i],r=>r.Factor),
                correction=Summarize(results[i],r=>r.Gmres)}).ToArray();
        }
        File.WriteAllText(output,JsonSerializer.Serialize(new {RunId,ArchiveSha,Warmups,Samples,
            fixedRows=RunPair(false), sixChanges=RunPair(true)},new JsonSerializerOptions {IncludeFields=true}));
        return 0;
    }

    internal static int Run(string path, string output)
    {
        var fixture = new Fixture(path);
        var report = new {
            schema = "ao.b10.cost-replay.v1", runId = RunId, archiveSha = ArchiveSha,
            runtime = RuntimeInformation.FrameworkDescription, os = RuntimeInformation.OSDescription,
            architecture = RuntimeInformation.ProcessArchitecture.ToString(), warmups = Warmups, samples = Samples,
            tieredCompilation = Environment.GetEnvironmentVariable("DOTNET_TieredCompilation") ?? "runtimeDefault",
            gridCells = fixture.Seed.Mask.Length, activeRows = fixture.ActiveRows,
            coarseGroupSizes = fixture.Seed.CoarseGroups.Select(group => group.Length).ToArray(),
            refreshBoundaries = Ends[..^1], coarseBoundaries = new[] { 8, 16, 24 },
            scenarios = new[] { Compare(fixture, false), Compare(fixture, true) },
            scheduledWorkBounds = Schedules.Select(s => new { s.Name, bounds = Bounds(s) }).ToArray()
        };
        File.WriteAllText(output, JsonSerializer.Serialize(report,
            new JsonSerializerOptions { IncludeFields = true, WriteIndented = true, PropertyNamingPolicy = JsonNamingPolicy.CamelCase }));
        return 0;
    }
}
