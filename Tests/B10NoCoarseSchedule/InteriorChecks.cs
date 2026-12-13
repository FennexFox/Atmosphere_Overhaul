using System;
using System.Collections.Generic;
using System.Linq;
using AtmosphereOverhaul.Simulation;
using Input = AtmosphereOverhaul.Simulation.GuardedPortBlock.Input;

internal static class InteriorChecks
{
    internal static int Run()
    {
        Check(Fixture(), "connected beta-zero", checkFactor: true);
        Check(Fixture(disconnected: true, mixedBeta: true), "disconnected mixed beta");
        Check(Fixture(portOnly: true), "port-only correction");
        Check(Fixture(width: 250, height: 250), "resource rejection", rejection: "interior factor budget");
        Console.WriteLine("Interior checks passed");
        return 0;
    }

    private static Input Fixture(int width = 8, int height = 5, bool disconnected = false, bool mixedBeta = false, bool portOnly = false)
    {
        int size = width * height;
        var a = new Input { Width = width, Height = height, Sweeps = 1,
            X = new float[size], Z = new float[size], Alpha = new float[size], Beta = new float[size],
            Mask = new float[size], Omega = new float[size], Pressure = new float[size], Pn = new float[size],
            Rhs = new float[size], Ports = new[] { width + 1, width + 1, 3 * width - 2 },
            Y = new double[,] { { .25, -.125, 0 }, { -.125, .375, disconnected ? 0 : -.125 },
                { 0, disconnected ? 0 : -.125, .25 } }, F0 = new[] { .01, -.02, .04 },
            PaPerUnit = 1, FPerQ = 1, CertifyCombinedDominance = true };
        for (int c = 0; c < size; c++)
        {
            int x = c % width, z = c / width;
            a.X[c] = disconnected && x == 3 ? 0 : .137f + .033f * (c % 5);
            a.Z[c] = .121f + .041f * (c % 7);
            a.Omega[c] = 1.35f;
            if (x == 0 || x == width - 1 || z == 0 || z == height - 1 || (x == 3 && z == 2)) continue;
            a.Mask[c] = 1;
            a.Alpha[c] = .071f + .013f * (c % 3);
            a.Pn[c] = .024f * ((c % 9) - 4);
            a.Pressure[c] = a.Pn[c];
            a.Rhs[c] = .015f * ((c % 7) - 2);
            if (portOnly || (mixedBeta && z == 1 && x >= 5)) a.Beta[c] = .307f;
        }
        a.InitialFlow = Flow(a, a.Pressure);
        return a;
    }

    private static void Check(Input a, string name, bool checkFactor = false, string rejection = null)
    {
        var topology = new DynamicOperatorEpoch.Topology { AirStamp = 1, DuctPrepareSerial = 1,
            GrilleComponents = new[] { 0, 0, a.Y[1, 2] == 0 ? 1 : 0 }, GrilleOpen = new[] { true, true, true } };
        var epoch = new DynamicOperatorEpoch();
        epoch.Observe(a, topology);
        var lease = epoch.Current;
        var pressure = (float[])a.Pressure.Clone();
        var flow = (double[])a.InitialFlow.Clone();
        GuardedPortBlock.Result Solve() => GuardedPortBlock.SolveInteriorWindow(a, epoch, lease, topology, sweeps: 1);
        if (rejection != null) Reject(() => Solve(), rejection);
        else
        {
            var expected = Reference(a, checkFactor);
            var actual = Solve();
            Need(actual.Frames.Count == 1 && actual.Pressure.SequenceEqual(expected), name + " pressure");
            Need(actual.Flow.SequenceEqual(Flow(a, actual.Pressure)), name + " flow from accepted pressure");
            epoch.RequireCurrent(lease, a, topology);
            topology.AirStamp++;
            epoch.Observe(a, topology);
            Reject(() => Solve(), "stale lease");
        }
        epoch.RequireCurrent(epoch.Current, a, topology);
        Need(a.Pressure.SequenceEqual(pressure) && a.InitialFlow.SequenceEqual(flow), name + " changed input");
    }

    private static float[] Reference(Input a, bool checkFactor)
    {
        var p = (float[])a.Pressure.Clone();
        var cells = Enumerable.Range(0, p.Length).Where(c => a.Mask[c] > 0 && (a.Beta[c] == 0 || a.Ports.Contains(c))).ToArray();
        int n = cells.Length;
        var slot = Enumerable.Repeat(-1, p.Length).ToArray();
        for (int i = 0; i < n; i++) slot[cells[i]] = i;
        // Smooth the exterior in float before using those stores as boundary data.
        for (int color = 0; color < 2; color++)
        for (int c = 0; c < p.Length; c++)
        {
            if (a.Mask[c] <= 0 || slot[c] >= 0 || ((c / a.Width + c % a.Width) & 1) != color) continue;
            float rhs = a.Rhs[c] + a.Alpha[c] * a.Pn[c];
            foreach (var (neighbour, face) in Faces(a, c)) rhs += p[neighbour] * face;
            p[c] += a.Omega[c] * (rhs / Diagonal(a, c) - p[c]);
        }
        var matrix = new double[n, n + 1];
        for (int i = 0; i < n; i++)
        {
            int c = cells[i];
            matrix[i, i] = Diagonal(a, c);
            matrix[i, n] = a.Rhs[c] + (double)a.Alpha[c] * a.Pn[c];
            foreach (var (neighbour, face) in Faces(a, c))
                if (slot[neighbour] >= 0) matrix[i, slot[neighbour]] -= face;
                else matrix[i, n] += (double)face * p[neighbour];
        }
        if (checkFactor)
        {
            // Test a known solution of the atmospheric stencil before adding Y.
            var interior = cells.Where(c => !a.Ports.Contains(c)).ToArray();
            var index = Enumerable.Repeat(-1, p.Length).ToArray();
            for (int i = 0; i < interior.Length; i++) index[interior[i]] = i;
            var factor = new InteriorFactor(a, interior, index);
            var truth = interior.Select(c => Math.Sin(c + 1d)).ToArray();
            var rhs = interior.Select(c => interior.Sum(d => matrix[slot[c], slot[d]] * truth[index[d]])).ToArray();
            factor.Solve(rhs);
            Need(rhs.Zip(truth).All(pair => Math.Abs(pair.First - pair.Second) <= 1e-12), "atmospheric factor solution");
        }
        for (int g = 0; g < a.Ports.Length; g++)
        {
            int row = slot[a.Ports[g]];
            matrix[row, n] -= a.F0[g];
            for (int h = 0; h < a.Ports.Length; h++) matrix[row, slot[a.Ports[h]]] += a.Y[g, h];
        }
        for (int i = 0; i < n; i++)
        for (int j = i + 1; j < n; j++)
        {
            double multiplier = matrix[j, i] / matrix[i, i];
            for (int k = i + 1; k <= n; k++) matrix[j, k] -= multiplier * matrix[i, k];
        }
        var x = new double[n];
        for (int i = n - 1; i >= 0; i--)
        {
            double rhs = matrix[i, n];
            for (int j = i + 1; j < n; j++) rhs -= matrix[i, j] * x[j];
            p[cells[i]] = (float)(x[i] = rhs / matrix[i, i]);
        }
        return p;
    }

    private static float Diagonal(Input a, int c) => a.X[c - 1] + a.X[c] + a.Z[c - a.Width] + a.Z[c] + a.Alpha[c] + a.Beta[c];
    private static IEnumerable<(int, float)> Faces(Input a, int c)
    {
        yield return (c - 1, a.X[c - 1]); yield return (c + 1, a.X[c]);
        yield return (c - a.Width, a.Z[c - a.Width]); yield return (c + a.Width, a.Z[c]);
    }
    private static double[] Flow(Input a, float[] p) => a.F0.Select((f, g) =>
        a.Ports.Select((cell, h) => a.Y[g, h] * p[cell]).Aggregate(f, (sum, term) => sum + term)).ToArray();
    private static void Reject(Action solve, string reason)
    {
        try { solve(); }
        catch (InvalidOperationException ex) when (ex.Message.Contains(reason, StringComparison.Ordinal)) { return; }
        throw new InvalidOperationException("Missing expected interior rejection " + reason);
    }
    private static void Need(bool ok, string reason)
    { if (!ok) throw new InvalidOperationException("Interior checks: " + reason); }
}
