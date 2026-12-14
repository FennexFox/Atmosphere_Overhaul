using System;
using System.Collections.Generic;
using System.Linq;
using AtmosphereOverhaul.Simulation;
using Input = AtmosphereOverhaul.Simulation.GuardedPortBlock.Input;

internal static class InteriorChecks
{
    internal static int Run()
    {
#if AO_B10_BOUNDED && AO_B10_STRUCTURE
        Console.WriteLine($"Bounded exterior, hardware {System.Numerics.Vector.IsHardwareAccelerated}, float lanes {System.Numerics.Vector<float>.Count}");
#else
        Console.WriteLine("Scalar exterior build");
#endif
        foreach(int w in new[]{7,8,9,10,11,16,17,18,19,31,32,33,249,250,251})
        foreach(int density in new[]{0,1,50,95,100})
        {
            var a=Fixture(width:w,height:31);
            var random=new Random(708+w+density);
            for(int c=0;c<a.Mask.Length;c++)
            {
                a.Pressure[c]=c%7==0 ? -0f : random.NextSingle()*16-8;
                a.Mask[c]=random.Next(100)<density ? .25f : 0f;
                a.Beta[c]=c%13==0 ? 0f : .5f;
                a.Omega[c]=1+random.NextSingle()*.5f;
                a.Rhs[c]=random.NextSingle()-.5f;
                a.Pn[c]=random.NextSingle()*10-5;
                if(a.Mask[c]==0f) a.Alpha[c]=0f;
            }
            GuardedPortBlock.CheckExteriorColors(a);
        }
        Check(Fixture(), "connected beta-zero", checkFactor: true);
        Check(Fixture(disconnected: true, mixedBeta: true), "disconnected mixed beta");
        Check(Fixture(portOnly: true), "port-only correction");
        var roof = Fixture(width: 250, height: 250);
        int[] cells = Enumerable.Range(0,roof.Mask.Length).Where(c => roof.Mask[c] > 0).ToArray();
        var index = Enumerable.Repeat(-1,roof.Mask.Length).ToArray();
        for (int i = 0; i < cells.Length; i++) index[cells[i]] = i;
        Reject(() => new InteriorFactor(roof,cells,index), "interior factor budget");
        Need(!InteriorFactor.Fits(roof.Width,cells,2,out _,out _), "connected roof must stay iterative");
        Need(!InteriorFactor.Fits(8,Array.Empty<int>(),2,out _,out _), "port-only method");
        foreach (int width in new[] { 8, 17, 32, 61 })
        foreach (bool disconnected in new[] { false, true })
        {
            var sample = Fixture(width,15,disconnected);
            var subset = Enumerable.Range(0,sample.Mask.Length)
                .Where(c => sample.Mask[c] > 0 && c % 11 != 0 && !sample.Ports.Contains(c)).ToArray();
            int[] slots = Enumerable.Repeat(-1,sample.Mask.Length).ToArray();
            for (int i=0; i<subset.Length; i++) slots[subset[i]] = i;
            Need(InteriorFactor.Fits(width,subset,2,out long fill,out long work), "small factor rejected");
            var factor = new InteriorFactor(sample,subset,slots);
            Need(factor.Nonzeros-subset.Length <= fill && factor.Work <= work, "factor bound");
        }
        Rounding();
        RuntimeSchedule();
#if AO_B10_BOUNDED
        ScopedSchedule();
#endif
        ResidualReuse();
        Console.WriteLine("Interior checks passed");
        return 0;
    }

    private static void RuntimeSchedule()
    {
        var a = Fixture(mixedBeta:true);
        a.Sweeps = 24;
        var seed = (float[])a.Pressure.Clone();
        var edges = (float[])a.X.Clone();
        var flow = (double[])a.InitialFlow.Clone();
        var t = new DynamicOperatorEpoch.Topology { AirStamp = 1, DuctPrepareSerial = 1,
            GrilleComponents = new[] {0,0,0}, GrilleOpen = new[] {true,true,true} };
        DynamicGuardedSolve.Result Run(DynamicGuardedSolve.Fault fault = DynamicGuardedSolve.Fault.None,
            bool mutate = false)
        {
            try
            {
                var retained = new List<DynamicGuardedSolve.Update>();
                var result = DynamicGuardedSolve.RunAffine(a,t,u => {
                    if (mutate) u.X[9] += .002f;
                    retained.Add(u);
                }, (p,f) => Flow(a,p).CopyTo(f,0),fault,interiorMic:true);
                float expected = edges[9];
                foreach (var u in retained)
                {
                    if (mutate) expected += .002f;
                    Need(u.X[9] == expected, "overwritten callback");
                    u.X[9] = u.Z[9] = u.Beta[9] = u.Rhs[9] = float.NaN;
                }
                Need(result.Final.X[9] == expected && result.Final.Z[9] == a.Z[9] &&
                    result.Final.Beta[9] == a.Beta[9] && result.Final.Rhs[9] == a.Rhs[9],
                    "update alias escaped");
                return result;
            }
            finally
            {
                Need(a.Pressure.SequenceEqual(seed) && a.InitialFlow.SequenceEqual(flow) && a.X.SequenceEqual(edges),
                    "detached MIC changed caller");
            }
        }
        foreach (bool mutate in new[] {false,true})
        {
            var result = Run(mutate:mutate);
#if AO_B10_BOUNDED
            int gridRows = result.BoundedRows - a.Ports.Distinct().Count();
            Need(result.LiftVisits == 24L*2*gridRows &&
                result.TriangularVisits == (24L+2*result.BoundedBuilds)*(2*result.BoundedNonzeros-gridRows),
                "direct setup and application visits");
            Need(result.MicRows == 0 && result.BoundedBuilds == result.FactorBuilds && result.BoundedWork > 0 &&
                result.Windows.Sum(w => w.BoundedWork) == result.BoundedWork &&
                result.Windows.All(w => w.FactorEpoch == w.Epoch && w.BoundedBuilds == w.FactorBuilds && w.BoundedNonzeros > 0 &&
                    (w.BoundedWork > 0) == (mutate || w.FirstSweep == 1) && w.MicSteps == 0 &&
                    w.Solve.Frames.All(f => f.Before == null && f.After == null)), "bounded factor receipts");
#endif
            Need(result.Windows.Count == 7 && result.FactorBuilds == (mutate ? 7 : 1) &&
                result.FactorBuilds == result.FinalEpoch && result.Final.Sweeps == 24 &&
                result.Transitions.Select(u => u.CompletedSweeps).SequenceEqual(new[] {4,8,12,16,20,23}) &&
                result.Windows.SelectMany(w => w.Solve.Frames).Count() == 24 &&
                result.Final.InitialFlow.SequenceEqual(Flow(a,result.Final.Pressure)), "MIC schedule");
        }
        Reject(() => Run(DynamicGuardedSolve.Fault.AfterUpdate,true),"injected after update");
        Reject(() => Run(DynamicGuardedSolve.Fault.AfterWindow,true),"injected after window");
        Reject(() => Run(DynamicGuardedSolve.Fault.BeforeReturn,true),"injected before return");
        Reject(() => DynamicGuardedSolve.RunAffine(a,t,_ => {},(p,f) => {},immediate:true,interiorMic:true),
            "interior schedule scope");
    }

#if AO_B10_BOUNDED
    private static void ScopedSchedule()
    {
        var a = Fixture(250,250,portOnly:true);
        a.Sweeps = 24;
        for (int x=1;x<=8;x++) a.Beta[250+x]=0;
        var t = new DynamicOperatorEpoch.Topology { AirStamp=1, DuctPrepareSerial=1,
            GrilleComponents=new[]{0,0,0}, GrilleOpen=new[]{true,true,true} };
        var edges = (float[])a.X.Clone();
        void Change(DynamicGuardedSolve.ScopedUpdate u) => u.X[251]+=.002f;
        DynamicGuardedSolve.Result Run(bool scoped,out long bytes,
            DynamicGuardedSolve.Fault fault=DynamicGuardedSolve.Fault.None)
        {
            long start=GC.GetAllocatedBytesForCurrentThread();
            try
            {
                var result=DynamicGuardedSolve.RunAffine(a,t,scoped?null:u=>Change(u.Rows),
                    (p,f)=>Flow(a,p).CopyTo(f,0),fault,interiorMic:true,scopedUpdate:scoped?Change:null);
                bytes=GC.GetAllocatedBytesForCurrentThread()-start;
                return result;
            }
            finally { Need(a.X.SequenceEqual(edges),"scoped face write escaped"); }
        }
        Run(true,out _); Run(false,out _);
        var old=Run(false,out long before);
        var next=Run(true,out long after);
        Need(next.FactorBuilds==7 && next.FinalEpoch==7 && old.Final.X.SequenceEqual(next.Final.X) &&
            old.BoundedWork==next.BoundedWork && next.Windows.Count==7,"scoped face rebuilds");
        for(int i=0;i<7;i++)
        {
            var x=old.Windows[i].Solve; var y=next.Windows[i].Solve;
            Need(x.Pressure.SequenceEqual(y.Pressure) && x.Flow.SequenceEqual(y.Flow) &&
                x.InitialResidual.SequenceEqual(y.InitialResidual) && x.FinalResidual.SequenceEqual(y.FinalResidual) &&
                x.Frames.Select(f=>f.EnergyUpper).SequenceEqual(y.Frames.Select(f=>f.EnergyUpper)),
                "scoped face window");
        }
        var last=next.Windows[^1].Solve;
        var final=next.Final;
        Need(final.Pressure.SequenceEqual(last.Pressure) && final.InitialFlow.SequenceEqual(last.Flow) &&
            !ReferenceEquals(final.Pressure,last.Pressure) && !ReferenceEquals(final.InitialFlow,last.Flow),
            "terminal store must be independent of retained window");
        var sourceRows=new[]{a.X,a.Z,a.Beta,a.Rhs,a.Mask,a.Alpha,a.Pn,a.Omega,a.Pressure};
        foreach(var row in new[]{final.X,final.Z,final.Beta,final.Rhs,final.Mask,final.Alpha,final.Pn,final.Omega,final.Pressure})
            Need(!sourceRows.Contains(row),"terminal row borrowed from source");
        Need(!ReferenceEquals(final.Y,a.Y) && !ReferenceEquals(final.Ports,a.Ports) &&
            !ReferenceEquals(final.F0,a.F0) && !ReferenceEquals(final.InitialFlow,a.InitialFlow),
            "terminal response borrowed from source");
        Console.WriteLine($"Changing face, 250x250, detached {before}, scoped {after} bytes");
        // Whole solves also allocate runtime bookkeeping. Report the net change
        // separately from the exact 30 skipped array payloads.
        Need(after<before,"scoped row allocation regression");
        Reject(()=>Run(true,out _,DynamicGuardedSolve.Fault.AfterUpdate),"injected after update");
        Reject(()=>Run(true,out _,DynamicGuardedSolve.Fault.AfterWindow),"injected after window");
        Reject(()=>Run(true,out _,DynamicGuardedSolve.Fault.BeforeReturn),"injected before return");
    }
#endif

    private static void ResidualReuse()
    {
        var a=Fixture(mixedBeta:true);
        var epoch=new DynamicOperatorEpoch();
        var t=new DynamicOperatorEpoch.Topology { AirStamp=1, DuctPrepareSerial=1,
            GrilleComponents=new[]{0,0,0},GrilleOpen=new[]{true,true,true} };
        var cache=new GuardedPortBlock.InteriorCache(boundary:true);
        a.Sweeps=24;
        for(int i=0;i<4;i++)
        {
            if(i==2) a.Pressure[10]+=.003f;
            if(i==3) a.Rhs[10]+=.001f;
            epoch.Observe(a,t);
            var fresh=new GuardedPortBlock.InteriorCache(boundary:true).Run(a,epoch,epoch.Current,t,1,null);
            var result=cache.Run(a,epoch,epoch.Current,t,1,null);
            Need(fresh.InitialResidual.SequenceEqual(result.InitialResidual) &&
                fresh.FinalResidual.SequenceEqual(result.FinalResidual) &&
                fresh.Pressure.SequenceEqual(result.Pressure) && fresh.Flow.SequenceEqual(result.Flow),
                "shared endpoint changed residual");
            result.FinalResidual[1]=double.NaN;
            a.Pressure=result.Pressure;
            a.InitialFlow=result.Flow;
        }
        Need(cache.Builds==2,"reuse after RHS change");
    }

    private static void Rounding()
    {
        const float ulp = 1f / 8388608;
        Input Pair()
        {
            var a = Fixture();
            foreach (float[] field in new[] {a.X,a.Z,a.Alpha,a.Mask,a.Pn,a.Pressure,a.Rhs})
                Array.Clear(field);
            a.Ports = new[] { 9,10 };
            a.Y = new double[2,2];
            a.F0 = new double[2];
            foreach (int c in a.Ports) a.Mask[c] = a.Pressure[c] = a.Pn[c] = a.Alpha[c] = 1;
            return a;
        }
        var t = new DynamicOperatorEpoch.Topology { AirStamp = 1, DuctPrepareSerial = 1,
            GrilleComponents = new[] {0,0}, GrilleOpen = new[] {true,true} };
        GuardedPortBlock.Result Step(Input a)
        {
            a.InitialFlow = Flow(a,a.Pressure);
            var p = (float[])a.Pressure.Clone();
            var epoch = new DynamicOperatorEpoch();
            epoch.Observe(a,t);
            try { return GuardedPortBlock.SolveInteriorWindow(a,epoch,epoch.Current,t,1); }
            finally
            {
                Need(a.Pressure.SequenceEqual(p) && Flow(a,p).SequenceEqual(a.InitialFlow),
                    "rounding trial mutated caller");
            }
        }

        // Small residuals can hide a common mode a scalar sweep cannot move.
        var weak = Pair();
        weak.X[9] = 1;
        weak.Alpha[9] = weak.Alpha[10] = ulp;
        weak.Rhs[9] = weak.Rhs[10] = ulp/4;
        weak.PaPerUnit = 1000;
        var solved = Step(weak);
        Need(solved.Pressure[9] == 1.25f && solved.Pressure[10] == 1.25f, "weak common mode");

        // A double midpoint followed by ties-to-even can round up in energy.
        var tie = Pair();
        tie.Pressure[9] = tie.Pn[9] = 1 + ulp;
        tie.F0[0] = ulp/2 - Math.ScaleB(1d,-55);
        Reject(() => Step(tie), "interior energy");

        // The outside scalar is close to its own storage midpoint. This puts
        // the entire block in the coordinate regime. The second port would
        // cancel a first-port excursion if only final flows were observed.
        var mixed = Pair();
        mixed.Mask[11] = mixed.Alpha[11] = 1;
        mixed.Pressure[11] = mixed.Pn[11] = 16;
        mixed.Rhs[11] = 8*ulp;
        mixed.Y = new double[,] { {1,-1}, {-1,1} };
        mixed.F0 = new[] {1d - ulp/2, -1d + ulp/2};
        mixed.Rhs[9] = 1 + ulp;
        mixed.Rhs[10] = -1 + ulp;
        mixed.FlowLimitQ = 1;
        Reject(() => Step(mixed), "working flow envelope");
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
