using System;
using System.Diagnostics;
using System.IO;
using System.Linq;
using System.Text.Json;
using AtmosphereOverhaul.Simulation;
using Block = AtmosphereOverhaul.Simulation.GuardedPortBlock;

// Test-only left-preconditioned GMRES. One frozen, authenticated two-port
// witness. Nothing in the game can call this experiment or adopt its output.
internal sealed class FixedKrylov
{
    private readonly Block.Input input;
    private readonly int[] cells;
    private readonly double[] diagonal, pivot, left, down;
    private readonly int first, last, width;
    private readonly double edge;
    private readonly DynamicOperatorEpoch epoch = new();
    private readonly DynamicOperatorEpoch.Topology topology = new() {
        AirStamp = 1, DuctPrepareSerial = 1,
        GrilleOpen = new[] { true, true }, GrilleComponents = new[] { 0, 0 }
    };

    private static void Require(bool condition, string message)
    {
        if (!condition) throw new InvalidOperationException(message);
    }

    private FixedKrylov(Block.Input a)
    {
        Block.RequireAffineResourceBudget(a);
        Block.RequireAffineSeed(a, false);
        epoch.Observe(a, topology);
        input = a;
        width = a.Width;
        int n = a.Pressure.Length;
        first = a.Ports[0];
        last = a.Ports[1];
        int distance = Math.Abs(first % width - last % width) + Math.Abs(first / width - last / width);
        Require(first < last && distance > 1 && distance % 2 == 1, "need a nonlocal bipartite edge");
        cells = Enumerable.Range(0, n).Where(c => a.Mask[c] > 0 && c % width > 0 &&
            c % width < width - 1 && c / width > 0 && c / width < a.Height - 1).ToArray();
        diagonal = new double[n];
        pivot = new double[n];
        left = new double[n];
        down = new double[n];
        // On a bipartite graph two connected rows have no common lower
        // neighbour. IC(0) therefore needs only the pivot correction.
        foreach (int c in cells)
        {
            diagonal[c] = a.X[c-1] + a.X[c] + a.Z[c-width] + a.Z[c] + a.Alpha[c] + a.Beta[c];
            if (pivot[c-1] > 0) left[c] = -a.X[c-1] / pivot[c-1];
            if (pivot[c-width] > 0) down[c] = -a.Z[c-width] / pivot[c-width];
            double d = diagonal[c] - left[c]*left[c] - down[c]*down[c];
            if (c == first) d += a.Y[0,0];
            if (c == last)
            {
                edge = (a.Y[0,1] + a.Y[1,0]) * 0.5 / pivot[first];
                d += a.Y[1,1] - edge*edge;
            }
            Require(double.IsFinite(d) && d > 0, "IC pivot");
            pivot[c] = Math.Sqrt(d);
        }
        Require(pivot[first] > 0 && pivot[last] > 0, "inactive port");
    }

    private void Precondition(double[] v)
    {
        foreach (int c in cells)
        {
            if (c == last) v[c] -= edge*v[first];
            v[c] = (v[c] - left[c]*v[c-1] - down[c]*v[c-width])/pivot[c];
        }
        for (int row = cells.Length - 1; row >= 0; row--)
        {
            int c = cells[row];
            if (c == first) v[c] -= edge*v[last];
            v[c] = (v[c] - left[c+1]*v[c+1] - down[c+width]*v[c+width])/pivot[c];
        }
    }

    private double[] Apply(double[] x)
    {
        var a = input;
        var v = new double[x.Length];
        foreach (int c in cells)
            v[c] = diagonal[c]*x[c] - a.X[c-1]*x[c-1] - a.X[c]*x[c+1]
                - a.Z[c-width]*x[c-width] - a.Z[c]*x[c+width];
        v[first] += a.Y[0,0]*x[first] + a.Y[0,1]*x[last];
        v[last] += a.Y[1,0]*x[first] + a.Y[1,1]*x[last];
        return v;
    }

    private double Dot(double[] x, double[] y)
    {
        double sum = 0;
        foreach (int c in cells) sum += x[c]*y[c];
        return sum;
    }

    private void Restart(int length)
    {
        var lease = epoch.Current;
        epoch.RequireCurrent(lease, input, topology);
        double[] x = Array.ConvertAll(input.Pressure, v => (double)v);
        var basis = new double[length+1][];
        var h = new double[length+1, length];
        var cosine = new double[length];
        var sine = new double[length];
        var g = new double[length+1];
        var r = Apply(x);
        foreach (int c in cells)
            r[c] = input.Rhs[c] + (double)input.Alpha[c]*input.Pn[c] - r[c];
        r[first] -= input.F0[0];
        r[last] -= input.F0[1];
        Precondition(r);
        g[0] = Math.Sqrt(Dot(r, r));
        if (g[0] == 0) return;
        foreach (int c in cells) r[c] /= g[0];
        basis[0] = r;
        for (int j = 0; j < length; j++)
        {
            var v = Apply(basis[j]);
            Precondition(v);
            for (int i = 0; i <= j; i++)
            {
                h[i,j] = Dot(v, basis[i]);
                foreach (int c in cells) v[c] -= h[i,j]*basis[i][c];
            }
            double norm = Math.Sqrt(Dot(v, v));
            Require(double.IsFinite(norm) && norm > 0, "Arnoldi breakdown");
            foreach (int c in cells) v[c] /= norm;
            basis[j+1] = v;
            for (int i = 0; i < j; i++)
            {
                double top = cosine[i]*h[i,j] + sine[i]*h[i+1,j];
                h[i+1,j] = -sine[i]*h[i,j] + cosine[i]*h[i+1,j];
                h[i,j] = top;
            }
            double scale = double.Hypot(h[j,j], norm);
            cosine[j] = h[j,j]/scale;
            sine[j] = norm/scale;
            h[j,j] = scale;
            g[j+1] = -sine[j]*g[j];
            g[j] *= cosine[j];
        }
        for (int i = length-1; i >= 0; i--)
        {
            for (int j = i+1; j < length; j++) g[i] -= h[i,j]*g[j];
            g[i] /= h[i,i];
            foreach (int c in cells) x[c] += g[i]*basis[i][c];
        }
        epoch.RequireCurrent(lease, input, topology);
        input.Pressure = Array.ConvertAll(x, v => (float)v);
        input.Evaluate(input.Pressure, input.InitialFlow);
        Block.RequireAffineSeed(input, false);
    }

    private void CheckInvalidation()
    {
        var old = input.Beta[first];
        input.Beta[first] = MathF.BitIncrement(old);
        try
        {
            Restart(1);
            throw new InvalidOperationException("changed coefficient reused the original factor");
        }
        catch (InvalidOperationException error) when (error.Message.Contains("unobserved operator change"))
        {
            // Expected before the first matrix-vector product.
        }
        finally { input.Beta[first] = old; }
    }

    internal static int Run(string path, string output)
    {
        using var doc = JsonDocument.Parse(File.ReadAllBytes(path));
        var raw = doc.RootElement;
        var window = raw.GetProperty("windowWitness")[0];
        Require(raw.GetProperty("schema").GetString() == "ao.b10.direct-terminal.v1" &&
            raw.GetProperty("coarseGroups").GetArrayLength() == 0 &&
            raw.GetProperty("ductGroups").GetArrayLength() == 0 &&
            raw.GetProperty("order").Deserialize<int[]>().SequenceEqual(new[] {0, 1}) &&
            raw.GetProperty("open").Deserialize<int[]>().SequenceEqual(new[] {1, 1}) &&
            raw.GetProperty("windowWitness").GetArrayLength() == 7 &&
            raw.GetProperty("epochTransitions").GetArrayLength() == 6, "unsupported witness");
        Require(raw.GetProperty("epochTransitions").EnumerateArray().All(t => t.GetProperty("change").GetInt32() == 0),
            "changed epoch requires new factor and restart");
        float[] Field(string name) => raw.GetProperty(name).Deserialize<float[]>();
        var y = raw.GetProperty("packedY").Deserialize<double[]>();
        var a = new Block.Input {
            Width = raw.GetProperty("width").GetInt32(), Height = raw.GetProperty("height").GetInt32(),
            Mask = Field("mask"), Alpha = Field("alpha"), Beta = Field("beta"), Pn = Field("pn"),
            X = Field("x"), Z = Field("z"), Rhs = Field("rhs"), Omega = Field("omega"),
            Ports = raw.GetProperty("portCells").Deserialize<int[]>(),
            F0 = raw.GetProperty("f0").Deserialize<double[]>(), Y = new double[,] {{y[0], y[1]}, {y[2], y[3]}},
            PaPerUnit = raw.GetProperty("paPerUnit").GetDouble(), FPerQ = raw.GetProperty("fPerQ").GetDouble(),
            PressureLimitPa = 2000, FlowLimitQ = 20, CertifyCombinedDominance = true, Sweeps = 1
        };
        void Evaluate(float[] p, double[] flow)
        {
            for (int i = 0; i < 2; i++)
                flow[i] = a.F0[i] + a.Y[i,0]*p[a.Ports[0]] + a.Y[i,1]*p[a.Ports[1]];
        }
        var results = new System.Collections.Generic.List<object>();
        void Reset()
        {
            a.Pressure = window.GetProperty("pressureIn").Deserialize<float[]>();
            a.InitialFlow = window.GetProperty("flowIn").Deserialize<double[]>();
        }
        Reset();
        a.Sweeps = 24;
        var topology = new DynamicOperatorEpoch.Topology {
            AirStamp = 1, DuctPrepareSerial = 1, GrilleOpen = new[] { true, true },
            GrilleComponents = new[] { 0, 0 }
        };
        DynamicGuardedSolve.RunAffine(a, topology, null, Evaluate);
        var baselineTimer = Stopwatch.StartNew();
        var control = DynamicGuardedSolve.RunAffine(a, topology, null, Evaluate);
        baselineTimer.Stop();
        a.Evaluate = Evaluate;
        a.Sweeps = 1;
        var warmup = new FixedKrylov(a);
        warmup.CheckInvalidation();
        warmup.Restart(12);
        var expected = Field("pressure");
        var maxDeltaPa = control.Final.Pressure.Zip(expected, (p,q) => Math.Abs((double)p-q)*a.PaPerUnit).Max();
        Require(maxDeltaPa <= 1e-4, "SOR24 reconstruction");
        foreach (var lengths in new[] { new[] {12}, new[] {12,12}, new[] {12,12,12}, new[] {4,4,4,4,4,3,1} })
        {
            Reset();
            var timer = Stopwatch.StartNew();
            var experiment = new FixedKrylov(a);
            foreach (int n in lengths) experiment.Restart(n);
            double elapsedMs = timer.Elapsed.TotalMilliseconds;
            if (lengths[0] == 12)
            {
                a.Sweeps = 24;
                a.Evaluate = null;
                var warm = DynamicGuardedSolve.RunAffine(a, topology, null, Evaluate);
                results.Add(new { lengths, warmSor24 = true, elapsedMs = timer.Elapsed.TotalMilliseconds,
                    pressure = warm.Final.Pressure, exactFlow = warm.Final.InitialFlow });
                a.Evaluate = Evaluate;
                a.Sweeps = 1;
            }
            // Separate, additional production block trial on the rounded iterate.
            // Preserve any rejection, and never publish this offline candidate.
            string rejection = null;
            double[] residual = null;
            timer.Restart();
            try { residual = Block.SolveAffine(a).InitialResidual; }
            catch (InvalidOperationException error) { rejection = error.Message; }
            results.Add(new { lengths, elapsedMs, withBlockMs = elapsedMs + timer.Elapsed.TotalMilliseconds,
                maxDeltaPa, sorMs = baselineTimer.Elapsed.TotalMilliseconds,
                pressure = a.Pressure, exactFlow = a.InitialFlow, residual, rejection });
        }
        File.WriteAllText(output, JsonSerializer.Serialize(results));
        return 0;
    }
}
