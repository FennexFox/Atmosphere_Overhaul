using System;
using System.IO;
using System.Linq;
using System.Diagnostics;
using System.Runtime.InteropServices;
using System.Text.Json;
using AtmosphereOverhaul.Simulation;
using Block = AtmosphereOverhaul.Simulation.GuardedPortBlock;

// Compiled only inside the disposable source tree created by run.py.
internal static class Probe
{
    internal static bool Fast;
    internal static long ProjectionTicks,RefreshTicks;
    internal readonly struct SpanMeter : IDisposable
    {
        readonly long start;
        readonly bool projection;
        internal SpanMeter(bool project) { projection=project; start=Stopwatch.GetTimestamp(); }
        public void Dispose()
        {
            long ticks=Stopwatch.GetTimestamp()-start;
            if(projection) ProjectionTicks+=ticks;
            else RefreshTicks+=ticks;
        }
    }
    static void Need(bool ok,string label) { if(!ok) throw new InvalidDataException(label); }
    static bool Same<T>(T[] x,T[] y) where T:struct =>
        MemoryMarshal.AsBytes(x.AsSpan()).SequenceEqual(MemoryMarshal.AsBytes(y.AsSpan()));

    static void Replay(string file)
    {
        using var doc=JsonDocument.Parse(File.ReadAllBytes(file));
        var raw=doc.RootElement;
        T Read<T>(string key) => raw.GetProperty(key).Deserialize<T>();
        var cycle=Read<int>("solve");
        var pn=Read<float[]>("pn");
        var y=Read<double[]>("packedY");
        var a=new Block.Input {
            Width=250,Height=250,Mask=Read<float[]>("mask"),X=Read<float[]>("x"),Z=Read<float[]>("z"),
            Alpha=Read<float[]>("alpha"),Beta=Read<float[]>("beta"),Pn=pn,Pressure=(float[])pn.Clone(),
            Omega=Read<float[]>("omega"),Rhs=Read<float[]>("rhs"),Sweeps=24,Ports=Read<int[]>("portCells"),
            F0=Read<double[]>("f0"),Y=new double[4,4],CoarseGroups=Read<int[][]>("coarseGroups"),
            InitialFlow=new double[4],FPerQ=Read<double>("fPerQ"),PaPerUnit=Read<double>("paPerUnit"),
            PressureLimitPa=2000,FlowLimitQ=40,CertifyCombinedDominance=true,DiscardPortStoreFloorTrial=true
        };
        Need(Read<int[]>("order").SequenceEqual(new[]{0,1,2,3}),"port order");
        for(int i=0;i<16;i++) a.Y[i/4,i%4]=y[i];
        var topology=new DynamicOperatorEpoch.Topology {AirStamp=1,DuctPrepareSerial=cycle,
            GrilleComponents=Read<int[]>("components"),GrilleOpen=Read<int[]>("open").Select(i=>i==1).ToArray()};
        void Evaluate(float[] p,double[] f)
        {
            for(int i=0;i<4;i++) {
                double q=a.F0[i];
                for(int j=0;j<4;j++) q+=a.Y[i,j]*p[a.Ports[j]];
                f[i]=q;
            }
        }
        Evaluate(a.Pressure,a.InitialFlow);
        var initial=(double[])a.InitialFlow.Clone();
        var saved=Read<float[]>("pressure");
        var recorded=Read<double[]>("recordedFlow");
        var epoch=new DynamicOperatorEpoch();
        epoch.Observe(a,topology);
        var lease=epoch.Current;
        DynamicGuardedSolve.Result baseline=null;
        const int rounds=9;
        for(int round=-3;round<rounds;round++)
        for(int slot=0;slot<3;slot++)
        {
            string arm="BCD"[(round+3+slot)%3].ToString();
            Fast=arm=="D";
            int updates=0;
            FrozenMeter.Clear(); ProjectionTicks=RefreshTicks=0;
            long alloc=GC.GetAllocatedBytesForCurrentThread();
            long start=Stopwatch.GetTimestamp();
            var r=DynamicGuardedSolve.RunImmediate(a,topology,u=>updates++,Evaluate,
                timing:FrozenMeter.Sweep,poweredFloor:true);
            double ms=Stopwatch.GetElapsedTime(start).TotalMilliseconds;
            long bytes=GC.GetAllocatedBytesForCurrentThread()-alloc;
            var time=FrozenMeter.Times();
            epoch.RequireCurrent(lease,a,topology);
            Need(Same(pn,a.Pressure) && Same(initial,a.InitialFlow),"seed mutated");
            Need(r.KrylovSteps==36 && r.Windows.Count==7 && updates==6 && r.FactorBuilds==1 &&
                r.FinalEpoch==1 && r.Transitions.All(t=>t.Change==DynamicOperatorEpoch.Change.None),"work");
            Need(Same(saved,r.Final.Pressure),"Native pressure bits "+cycle+" max "+saved.Zip(r.Final.Pressure,(x,z)=>Math.Abs(x-z)).Max());
            Need(Same(recorded,r.Final.InitialFlow),"Native Record bits");
            var check=new double[4];
            Evaluate(r.Final.Pressure,check);
            Need(Same(check,recorded) && check.All(v=>Math.Abs(v/a.FPerQ)<=4),"flow");
            baseline??=r;
            for(int w=0;w<7;w++)
            {
                var x=r.Windows[w].Solve;
                var y0=baseline.Windows[w].Solve;
                Need(Same(x.Pressure,y0.Pressure) && Same(x.Flow,y0.Flow),"intermediate mismatch");
                var g=x.Frames.Single(); var h=y0.Frames.Single();
                Need(g.BlockSkippedEnergy==h.BlockSkippedEnergy && g.CoarseSkippedEnergy==h.CoarseSkippedEnergy &&
                    g.ResidualGuardUsed==h.ResidualGuardUsed &&
                    Same(new[]{g.EnergyUpper,g.CoarseEnergyUpper,g.BlockSkippedEnergyUpper,g.CoarseSkippedEnergyUpper},
                         new[]{h.EnergyUpper,h.CoarseEnergyUpper,h.BlockSkippedEnergyUpper,h.CoarseSkippedEnergyUpper}),
                    "guard mismatch");
            }
            double projection=1000d*ProjectionTicks/Stopwatch.Frequency;
            double refresh=1000d*RefreshTicks/Stopwatch.Frequency;
            if(round>=0) Console.WriteLine(JsonSerializer.Serialize(new {arm,cycle,round,ms,bytes,time,
                r.FullProducts,r.GridSolves,r.ProjectionProducts,projection,refresh}));
        }
    }
    public static void Main(string[] args)
    {
        Console.Error.WriteLine($"Vector hardware {System.Numerics.Vector.IsHardwareAccelerated}, doubles {System.Numerics.Vector<double>.Count}");
        foreach(string path in args) Replay(path);
    }
}
