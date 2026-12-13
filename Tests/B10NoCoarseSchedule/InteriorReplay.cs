using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.IO;
using System.Linq;
using System.Text.Json;

namespace AtmosphereOverhaul.Simulation;

internal static partial class GuardedPortBlock
{
    private sealed partial class InteriorSystem
    {
        internal InteriorFactor Direct;
        private int[] gridSlot;
        private double[][] lift;
        private double[,] schur;

        private void BuildDirect()
        {
            int m = ports.Length;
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


        private void SolveDirect()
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

    private sealed record Trial(float[] Pressure, double[] Flow, object[] Frames, object Work);
    private static Trial FrozenInterior(Input a, double terminalQ, DynamicOperatorEpoch.Topology topology, int seed)
    {
        var system = new InteriorSystem(a,topology,seed,boundary:true);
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
        var work = new { sweeps = a.Sweeps, interiorRows = system.Rows.Count(row => a.Beta[row[0]] == 0 && !a.Ports.Contains(row[0])), micRows = system.Rows.Length,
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
