using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.IO;
using System.Linq;
using System.Text.Json;

namespace AtmosphereOverhaul.Simulation;

// Local preconditioned correction. The raw operator still owns the residual and flow.
internal static partial class GuardedPortBlock
{
    private sealed class InteriorSystem
    {
        private Input a;
        private readonly int[] grid, ports, portSlot;
        private readonly double[] gridRhs, portRhs;
        internal readonly InteriorKrylov Sparse;
        internal int Capped;
        internal readonly InteriorFactor Direct;
        private readonly int[] gridSlot;
        private readonly double[][] lift;
        private readonly double[,] schur;
        internal readonly int[] Exclude;
        internal readonly int[][] Rows;
        internal readonly bool Skew;

        internal InteriorSystem(Input input, DynamicOperatorEpoch.Topology topology = null, int seed = 0, bool direct = false)
        {
            a = input;
            RequireAffineResourceBudget(a);
            Need(a.Omega != null && a.AdditionalBlockCells == null && !a.AllowCertifiedExtendedBacktrack &&
                !a.DiscardPortStoreFloorTrial, "interior ordinary affine only");
            ports = ValidateRows(a, true, false, false, out portSlot, out Skew).Cells;
            if (seed == 0) RequireAffineSeed(a, false);
            else
            {
                Need(seed is 600 or 1600 or 4000 && a.FlowLimitQ == (seed == 4000 ? 40 : 20) &&
                    a.Ports.SequenceEqual(new[] {2578,2585}) && a.Pressure.SequenceEqual(a.Pn),
                    "detached R01 entry scope");
                var policy = seed == 4000 ? SeedPolicy.HighInitialCoarse : SeedPolicy.InitialCoarse;
                Need(DynamicGuardedSolve.SelectInitialCoarse(a,topology,policy,out bool high) &&
                    high == (seed == 4000), "R01 seed authority");
            }
            if (a.CoarseGroups != null) BuildCoarse(a, Skew); // Validate the original partition and pivots.
            var cells = new List<int>();
            Exclude = (int[])portSlot.Clone();
            for (int z = 1; z < a.Height-1; z++)
            for (int x = 1; x < a.Width-1; x++)
            {
                int c = z*a.Width+x;
                if (portSlot[c] >= 0 || a.Mask[c] <= 0 || a.Beta[c] != 0) continue;
                Exclude[c] = cells.Count;
                cells.Add(c);
            }
            grid = cells.ToArray();
            int m = ports.Length;

            Rows = grid.Concat(ports).Select(c => new[] {c}).ToArray();
            gradient = new double[Rows.Length];
            diagonal = Rows.Select(row => (double)Diag(a,row[0])).ToArray();
            for (int g = 0; g < a.Ports.Length; g++)
            for (int h = 0; h < a.Ports.Length; h++)
                if (a.Ports[g] == a.Ports[h]) diagonal[grid.Length + portSlot[a.Ports[g]]] += a.Y[g,h];
            Need(diagonal.All(d => Finite(d) && d > 0), "interior coordinate curvature");
            gridRhs = new double[grid.Length];
            portRhs = new double[m];
            if (!direct)
            {
                Sparse = new InteriorKrylov(a,grid,ports);
                return;
            }
            gridSlot = new int[a.Pressure.Length];
            Array.Fill(gridSlot,-1);
            for (int i = 0; i < grid.Length; i++) gridSlot[grid[i]] = i;
            Direct = new InteriorFactor(a,grid,gridSlot);
            lift = new double[m][];
            var block = new double[m,m];
            for (int j = 0; j < m; j++)
            {
                int c = ports[j];
                var col = new double[grid.Length];
                block[j,j] = Diag(a,c);
                for (int k = 0; k < 4; k++)
                {
                    int nb = Neighbour(c,a.Width,k);
                    if (gridSlot[nb] >= 0) col[gridSlot[nb]] += Face(a,c,k);
                    if (portSlot[nb] >= 0) block[j,portSlot[nb]] -= Face(a,c,k);
                }
                Direct.Solve(col);
                lift[j] = col;
            }
            for (int g = 0; g < a.Ports.Length; g++)
            for (int h = 0; h < a.Ports.Length; h++)
                block[portSlot[a.Ports[g]],portSlot[a.Ports[h]]] += a.Y[g,h];
            for (int i = 0; i < m; i++)
            for (int j = 0; j < m; j++)
                block[i,j] -= FromGrid(ports[i],lift[j]);
            // The represented equation and residual always retain raw Y.
            SymmetricPreconditioner(block);
            schur = CheckedPortFactor(block);
        }

        private double FromGrid(int c, double[] x)
        {
            double sum = 0;
            for (int k = 0; k < 4; k++)
            {
                int j = gridSlot[Neighbour(c,a.Width,k)];
                if (j >= 0) sum += Face(a,c,k)*x[j];
            }
            return sum;
        }


        internal void Rebind(Input input)
        {
            // The lease covers coefficients, response and layout. Pressure,
            // flow, callback and per-call options remain the caller's inputs.
            RequireAffineResourceBudget(input);
            Need(input.Sweeps > 0 && input.Sweeps <= 64 && !input.AllowCertifiedExtendedBacktrack &&
                input.InitialFlow != null && input.InitialFlow.Length == input.Ports.Length,
                "interior window options");
            RequireAffineSeed(input,false);
            for (int z = 0; z < input.Height; z++)
            for (int x = 0; x < input.Width; x++)
            {
                int c = z*input.Width+x;
                if (z == 0 || z == input.Height-1 || x == 0 || x == input.Width-1 || input.Mask[c] <= 0)
                    Need(input.Pressure[c] == 0, "nonzero fixed cell");
            }
            a = input;
            CoordinateSweeps.Clear();
        }

        private double ResidualAt(int c, float[] p)
        {
            double r = a.Rhs[c] + (double)a.Alpha[c]*a.Pn[c] - (double)Diag(a,c)*p[c];
            for (int k = 0; k < 4; k++) r += (double)Face(a,c,k)*p[Neighbour(c,a.Width,k)];
            return r;
        }

        // Form the continuous direction before making ANY pressure store.
        // For the symmetric local block B <= 2D, rounding a true minimizer
        // by e costs at most e'De. Compare this with the predicted gain
        // r'd/2. This chooses a stencil, never certifies the accepted energy.
        internal readonly List<bool> CoordinateSweeps = new List<bool>();
        private readonly double[] gradient, diagonal;

        private bool CoordinateRegime(float[] p)
        {
            bool changes = false;
            double gain = 0, cost = 0;
            for (int i = 0; i < Rows.Length; i++)
            {
                int c = Rows[i][0];
                double d = i < grid.Length ? gridRhs[i] : portRhs[i-grid.Length];
                float stored = (float)(p[c] + d);
                changes |= stored != p[c];
                double error = ((double)stored - p[c]) - d;
                gain += gradient[i]*d;
                cost += diagonal[i]*error*error;
            }
            Need(Finite(gain) && Finite(cost), "interior update scale");
            return changes && gain <= 2d*cost;
        }

        // Minimize each scalar coordinate on the stored grid. The next row
        // consumes this value, so check changed ports before proceeding.
        private void Coordinate(float[] p, Frame frame)
        {
            for (int i = 0; i < Rows.Length; i++)
            {
                int c = Rows[i][0];
                double r = ResidualAt(c,p);
                for (int g = 0; g < a.Ports.Length; g++)
                {
                    if (a.Ports[g] != c) continue;
                    r -= a.F0[g];
                    for (int h = 0; h < a.Ports.Length; h++)
                        r -= a.Y[g,h]*p[a.Ports[h]];
                }
                float before = p[c];
                p[c] = (float)(before + r/diagonal[i]);
                Need(Math.Abs((double)p[c])*a.PaPerUnit <= a.PressureLimitPa, "coordinate pressure");
                if (portSlot[c] >= 0 && before != p[c])
                    Observe(a,p,ref frame.MaxPressurePa,ref frame.MaxFlowQ);
            }
        }

        internal void Correct(float[] p, double[] flow, Frame frame, bool initial)
        {
            for (int i = 0; i < grid.Length; i++) gridRhs[i] = ResidualAt(grid[i],p);
            for (int j = 0; j < ports.Length; j++) portRhs[j] = ResidualAt(ports[j],p);
            for (int g = 0; g < a.Ports.Length; g++) portRhs[portSlot[a.Ports[g]]] -= flow[g];
            Array.Copy(gridRhs,gradient,grid.Length);
            Array.Copy(portRhs,0,gradient,grid.Length,ports.Length);
            if (Direct == null)
            {
                Sparse.Solve(gridRhs,portRhs);
                if (!Sparse.Converged) Capped++;
            }
            else
            {
                Direct.Solve(gridRhs);
                for (int j = 0; j < ports.Length; j++) portRhs[j] += FromGrid(ports[j],gridRhs);
                var delta = SolveFactor(schur,portRhs);
                for (int j = 0; j < ports.Length; j++)
                {
                    portRhs[j] = delta[j];
                    for (int i = 0; i < grid.Length; i++) gridRhs[i] += delta[j]*lift[j][i];
                }
            }
            bool coordinate = !Skew && !initial && CoordinateRegime(p);
            frame.InteriorCoordinate = coordinate;
            CoordinateSweeps.Add(coordinate);
            if (coordinate) { Coordinate(p,frame); return; }
            for (int j = 0; j < ports.Length; j++) p[ports[j]] = (float)(p[ports[j]] + portRhs[j]);
            for (int i = 0; i < grid.Length; i++) p[grid[i]] = (float)(p[grid[i]] + gridRhs[i]);
        }
    }

    internal sealed class InteriorCache
    {
        private DynamicOperatorEpoch.Lease installed;
        private InteriorSystem system;
        internal int Builds { get; private set; }
        internal long BuildWork { get; private set; }
        internal int Nonzeros => system.Direct?.Nonzeros ?? 0;

        internal Result Run(Input input, DynamicOperatorEpoch epoch, DynamicOperatorEpoch.Lease lease,
            DynamicOperatorEpoch.Topology topology, int sweeps, List<bool> coordinates, bool direct = false,
            SeedPolicy entry = SeedPolicy.WorkingOnly)
        {
            epoch.RequireCurrent(lease,input,topology);
            Need(sweeps >= 1 && sweeps <= 4, "interior window length");
            BuildWork = 0;
            int seed = entry == SeedPolicy.WorkingOnly ? 0 :
                (int)Math.Round(input.Pressure.Max(x => Math.Abs((double)x))*input.PaPerUnit);
            if (!ReferenceEquals(lease,installed))
            {
                system = new InteriorSystem(input,topology,seed,direct);
                BuildWork = system.Direct?.Work ?? 0;
                installed = lease;
                Builds++;
            }
            else
            {
                Need((system.Direct != null) == direct && seed == 0, "changed interior method");
                system.Rebind(input);
            }
            var result = InteriorSweeps(input,system,sweeps,true,seed);
            epoch.RequireCurrent(lease,input,topology);
            if (coordinates != null) coordinates.AddRange(system.CoordinateSweeps);
            return result;
        }
    }

    internal static void ExteriorPairs(Input a, int pairs, ref double peakPa, ref double peakQ)
    {
        if (pairs == 0) return;
        var exclusion = new int[a.Pressure.Length];
        for (int c = 0; c < exclusion.Length; c++) exclusion[c] = a.Beta[c] == 0 ? 0 : -1;
        foreach (int c in a.Ports) exclusion[c] = 0;
        for (int k = 0; k < pairs; k++)
        for (int color = 0; color < 2; color++)
        {
            Smooth(a,a.Pressure,a.Pressure,exclusion,color);
            var flow = Observe(a,a.Pressure,ref peakPa,ref peakQ);
            Need(flow.SequenceEqual(a.InitialFlow), "exterior pair changed port flow");
        }
    }

    internal static Result SolveInteriorWindow(Input a, DynamicOperatorEpoch epoch, DynamicOperatorEpoch.Lease lease,
        DynamicOperatorEpoch.Topology topology, int sweeps, List<bool> coordinates = null,
        InteriorCache cache = null)
        => (cache ?? new InteriorCache()).Run(a,epoch,lease,topology,sweeps,coordinates);

    private static Result InteriorSweeps(Input a, InteriorSystem system, int sweeps, bool diagnostics, int seed = 0)
    {
        var result = new Result();
        var p = (float[])a.Pressure.Clone();
        var old = new float[p.Length];
        var flow = Observe(a,p,ref result.InitialMaxPa,ref result.InitialMaxQ,seed != 0,seed == 4000);
        Need(flow.SequenceEqual(a.InitialFlow), "interior entry flow");
        if (diagnostics) result.InitialResidual = InteriorResidual(a,p,flow,system.Exclude);
        for (int sweep = seed == 0 ? 1 : 0; sweep <= sweeps; sweep++)
        {
            var frame = new Frame { ResidualGuardUsed = system.Skew };
            // Each exterior row changes once. Ports remain fixed over both colors.
            if (sweep > 0)
            {
                Smooth(a,p,p,system.Exclude,0);
                Observe(a,p,ref frame.MaxPressurePa,ref frame.MaxFlowQ);
                Smooth(a,p,p,system.Exclude,1);
                Observe(a,p,ref frame.MaxPressurePa,ref frame.MaxFlowQ);
            }
            Array.Copy(p,old,p.Length);
            system.Correct(p,flow,frame,sweep == 0);
            flow = Observe(a,p,ref frame.MaxPressurePa,ref frame.MaxFlowQ);
            frame.Flow = flow;
            if (system.Skew)
            {
                CheckStoredResidual(a,system.Rows,old,p,out frame.BlockResidualBefore,
                    out frame.BlockResidualAfter,out frame.BlockResidualLimit);
                frame.EnergyUpper = double.NaN;
            }
            else
            {
                double upper = StoredUpper(a,system.Rows,old,p);
                if (!Finite(upper) || upper > 0)
                    throw new InvalidOperationException($"interior energy sweep {sweep}, upper={upper:R}");
                frame.EnergyUpper = upper;
            }
            result.Frames.Add(frame);
        }
        result.Pressure = p;
        result.Flow = flow;
        if (diagnostics) result.FinalResidual = InteriorResidual(a,p,flow,system.Exclude);
        return result;
    }

    private static double[] InteriorResidual(Input a,float[] p,double[] flow,int[] slots)
    {
#if AO_B10_STRUCTURE
        return Residual(a,p,flow,slots);
#else
        return Residual(a,p,flow);
#endif
    }

    private sealed record Trial(float[] Pressure, double[] Flow, object[] Frames, object Work);
    private static Trial FrozenInterior(Input a, double terminalQ, DynamicOperatorEpoch.Topology topology, int seed)
    {
        var system = new InteriorSystem(a,topology,seed);
        var result = InteriorSweeps(a,system,a.Sweeps,false,seed);
        var frames = result.Frames.Select((f,i) => (object)new {
            sweep = seed == 0 ? i+1 : i, maxPa = f.MaxPressurePa,
            maxQ = f.MaxFlowQ, residualGuard = system.Skew,
            coordinate = system.CoordinateSweeps[i],
            energyUpper = system.Skew ? (double?)null : f.EnergyUpper,
            residualAfter = system.Skew ? f.BlockResidualAfter : (double?)null,
            residualLimit = system.Skew ? f.BlockResidualLimit : (double?)null
        }).ToArray();
        Need(terminalQ > 0 && terminalQ <= a.FlowLimitQ &&
            result.Flow.All(f => Math.Abs(f)/a.FPerQ <= terminalQ), "interior terminal flow");
        var ports = a.Ports.Distinct().Count();
        var work = new { sweeps = a.Sweeps, interiorRows = system.Rows.Length - ports,
            ports, steps = system.Sparse.Steps, reuses = system.Sparse.Reuses, capped = system.Capped, factorNonzeros = system.Sparse.Nonzeros, factorWork = system.Sparse.Work };
        return new Trial(result.Pressure,result.Flow,frames,work);
    }

    internal static int InteriorReplay(Input a, double terminalQ, string output,
        DynamicOperatorEpoch.Topology topology, int seed)
    {
        object answer;
        try
        {
            var sample = FrozenInterior(a,terminalQ,topology,seed);
            var times = new double[3];
            var bytes = new long[3];
            for (int i = 0; i < times.Length; i++)
            {
                long memory = GC.GetAllocatedBytesForCurrentThread();
                long start = Stopwatch.GetTimestamp();
                var other = FrozenInterior(a,terminalQ,topology,seed);
                times[i] = Stopwatch.GetElapsedTime(start).TotalMilliseconds;
                bytes[i] = GC.GetAllocatedBytesForCurrentThread() - memory;
                if (!sample.Pressure.SequenceEqual(other.Pressure) || !sample.Flow.SequenceEqual(other.Flow))
                    throw new InvalidDataException("interior repeat mismatch");
            }
            answer = new { sample.Pressure, sample.Flow, sample.Frames, sample.Work,
                elapsedMs = times.Order().ElementAt(1), allocatedBytes = bytes.Order().ElementAt(1) };
        }
        catch (InvalidOperationException ex)
        {
            answer = new { rejection = ex.Message };
        }
        File.WriteAllText(output,JsonSerializer.Serialize(answer,
            new JsonSerializerOptions { PropertyNamingPolicy = JsonNamingPolicy.CamelCase }));
        return 0;
    }
}
