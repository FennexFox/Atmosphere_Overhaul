#if RW17
using System;
using System.Collections.Generic;
using System.Linq;
using AtmosphereOverhaul.Simulation;

internal static partial class Cases
{
    private static GuardedPortBlock.Input AdmissionGrid(int w, int h, Func<int,int,bool> air)
    {
        int size = w*h;
        var a = new GuardedPortBlock.Input { Width = w, Height = h, Pressure = new float[size], Mask = new float[size],
            Alpha = new float[size], Beta = new float[size], X = new float[size], Z = new float[size] };
        for (int z = 1; z < h-1; z++)
        for (int x = 1; x < w-1; x++)
        {
            int c = z*w+x;
            if (!air(x,z)) continue;
            a.Mask[c] = 1f; a.Alpha[c] = .25f;
        }
        for (int c = 0; c < size; c++)
        {
            if (a.Mask[c] <= 0) continue;
            if (a.Mask[c+1] > 0) a.X[c] = 1f;
            if (a.Mask[c+w] > 0) a.Z[c] = 1f;
        }
        return a;
    }

    // backend admission by the exact symbolic count.
    private static void InteriorExactAdmission()
    {
        // Tiia-shaped: 49 scattered 12x12 rooms on a 325-wide map. The row-window
        // bound assumes fill across the whole map row and rejects it.
        var a = AdmissionGrid(325,325,(x,z) => x%45 >= 10 && x%45 < 22 && z%45 >= 10 && z%45 < 22);
        int[] cells = Enumerable.Range(0,a.Mask.Length).Where(c => a.Mask[c] > 0).ToArray();
        Check(cells.Length == 49*144, "scattered fixture size");
        Check(!InteriorFactor.Fits(a.Width,cells,7,out _,out _), "old bound must reject the scattered fixture");
        Check(InteriorFactor.FitsExact(a,cells,7,false,out long fill,out long work), "exact count admits scattered rooms");
        var index = Enumerable.Repeat(-1,a.Mask.Length).ToArray();
        for (int i = 0; i < cells.Length; i++) index[cells[i]] = i;
        var factor = new InteriorFactor(a,cells,index);
        Check(factor.Nonzeros-cells.Length == fill && factor.Work == work, "exact count equals factor count");
        var rhs = cells.Select((c,i) => Math.Sin(i)).ToArray();
        var x0 = (double[])rhs.Clone();
        factor.Solve(x0);
        double residual = 0;
        for (int i = 0; i < cells.Length; i++)
        {
            int c = cells[i];
            double s = (a.X[c-1]+a.X[c]+a.Z[c-a.Width]+a.Z[c]+a.Alpha[c])*x0[i];
            int[] nb = { c-1, c+1, c-a.Width, c+a.Width };
            float[] face = { a.X[c-1], a.X[c], a.Z[c-a.Width], a.Z[c] };
            for (int k = 0; k < 4; k++) if (index[nb[k]] >= 0) s -= face[k]*x0[index[nb[k]]];
            residual = Math.Max(residual,Math.Abs(s-rhs[i]));
        }
        Check(residual < 1e-9, "scattered direct residual " + residual);

        // A connected roof stays iterative under the exact count too.
        var roof = AdmissionGrid(250,250,(x,z) => true);
        int[] roofCells = Enumerable.Range(0,roof.Mask.Length).Where(c => roof.Mask[c] > 0).ToArray();
        Check(!InteriorFactor.FitsExact(roof,roofCells,2,false,out _,out _), "connected roof must stay iterative");
        Check(!InteriorFactor.FitsExact(roof,new int[0],2,false,out _,out _), "port-only method");

        // The backend fixed on the all-open envelope cannot be outgrown by any
        // later subset of rows or faces (no "direct support changed" refusal).
        var random = new Random(20261215);
        long envelopeFill, envelopeWork;
        Check(InteriorFactor.FitsExact(a,cells,7,true,out envelopeFill,out envelopeWork), "envelope admitted");
        for (int trial = 0; trial < 40; trial++)
        {
            var b = AdmissionGrid(325,325,(x,z) => x%45 >= 10 && x%45 < 22 && z%45 >= 10 && z%45 < 22);
            for (int c = 0; c < b.X.Length; c++)
            {
                if (random.Next(4) == 0) b.X[c] = 0f;
                if (random.Next(4) == 0) b.Z[c] = 0f;
            }
            int[] subset = cells.Where(c => random.Next(5) != 0).ToArray();
            Check(InteriorFactor.FitsExact(b,subset,7,false,out long f,out long wk) && f <= envelopeFill && wk <= envelopeWork,
                "subset count exceeded the envelope");
        }
        // Ordering errors are refused rather than miscounted.
        bool refused = false;
        try { InteriorFactor.FitsExact(a,cells.Reverse().ToArray(),7,false,out _,out _); }
        catch (InvalidOperationException) { refused = true; }
        Check(refused, "unsorted rows refused");
    }

    // A jet changes only the right-hand side between windows. The kept factor
    // must give the same bits as a factor built again for every window, and a
    // changed coefficient must still build a new one.
    private static void InteriorFactorReuse()
    {
        foreach (int side in new[] { 24, 250 })
        {
            int size = side*side;
            var a = AdmissionGrid(side,side,(x,z) => x != side/2 || z == side/2);
            a.Sweeps = 24; a.Pn = new float[size]; a.Rhs = new float[size];
            a.Omega = Enumerable.Repeat(1f,size).ToArray();
            a.Ports = new[] { 5*side+5, (side-6)*side+side-6 };
            a.Y = new double[,] {{.5,-.5},{-.5,.5}}; a.F0 = new double[2]; a.InitialFlow = new double[2];
            a.CertifyCombinedDominance = true; a.PaPerUnit = 12; a.FPerQ = 1; a.PressureLimitPa = GuardedPortBlock.MaxPa; a.FlowLimitQ = GuardedPortBlock.MaxQ;
            var topology = new DynamicOperatorEpoch.Topology { GrilleComponents = new[] {0,0}, GrilleOpen = new[] {true,true} };
            var epoch = new DynamicOperatorEpoch();
            var kept = new GuardedPortBlock.InteriorCache(boundary:true);
            int steps = 0;
            for (int window = 0; window < 8; window++)
            {
                a.Rhs[a.Ports[0]+2] = 3f+window*.25f; a.Rhs[a.Ports[1]-3*side] = -2f-window*.125f;
                if (window == 6) a.X[a.Ports[0]+4] = .5f;
                var change = epoch.Observe(a,topology);
                Check(change == (window == 0 ? DynamicOperatorEpoch.Change.Initial : window == 6 ?
                    DynamicOperatorEpoch.Change.Atmosphere | DynamicOperatorEpoch.Change.Rhs : DynamicOperatorEpoch.Change.Rhs), "reuse change kind");
                var fresh = new GuardedPortBlock.InteriorCache(boundary:true);
                var again = fresh.Run(a,epoch,epoch.Current,topology,3);
                var result = kept.Run(a,epoch,epoch.Current,topology,3);
                Check(kept.Builds == (window < 6 ? 1 : 2) && kept.FactorEpoch == (window < 6 ? 1 : 7) && fresh.Builds == 1, "factor build count");
                Check(kept.LastSteps == fresh.LastSteps && kept.LastCapped == fresh.LastCapped, "reuse iteration count");
                Check(result.Pressure.Any(p => p != 0f) && result.Pressure.SequenceEqual(again.Pressure) &&
                    result.Flow.SequenceEqual(again.Flow) && result.FinalResidual.SequenceEqual(again.FinalResidual) &&
                    result.InitialResidual.SequenceEqual(again.InitialResidual), "reused factor changed the solve");
                steps += kept.LastSteps;
                a.Pressure = result.Pressure; a.InitialFlow = result.Flow;
            }
            Check((kept.Nonzeros != 0) == (side == 24) && (steps != 0) == (side == 250), "both backends covered");
        }
    }
}
#endif
