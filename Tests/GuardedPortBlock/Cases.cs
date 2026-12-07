using System;
using System.Linq;
using AtmosphereOverhaul.Simulation;

// These are managed-core tests, not a substitute for executing the adapter in RimWorld.
internal static class Cases
{
    private static void Check(bool ok,string msg) { if(!ok)throw new Exception(msg); }
    private static GuardedPortBlock.Input Grid(bool sor, bool duplicate=false)
    {
        const int w=5, h=5, n=w*h;
        var a=new GuardedPortBlock.Input { Width=w,Height=h,Sweeps=sor?24:23,
            Pressure=new float[n],Mask=new float[n],Alpha=new float[n],Beta=new float[n],
            Pn=new float[n],Rhs=new float[n],X=new float[n],Z=new float[n],Omega=sor?new float[n]:null,
            Ports=duplicate?new[]{7,7,8}:new[]{7,8},PaPerUnit=12,FPerQ=1 };
        for(int z=1;z<h-1;z++)for(int x=1;x<w-1;x++)
        {
            int c=z*w+x; a.Mask[c]=a.Alpha[c]=1f; if(a.Omega!=null)a.Omega[c]=1.4f;
            if(x<w-2)a.X[c]=1; if(z<h-2)a.Z[c]=1;
        }
        a.Beta[13]=.5f;
        a.Pressure[7]=.25f;a.Pressure[8]=-.25f;a.Pressure[12]=.125f;
        a.Y=duplicate?new double[,]{{64,-32,-32},{-32,64,-32},{-32,-32,64}}:new double[,]{{128,-128},{-128,128}};
        a.F0=new double[a.Ports.Length];a.InitialFlow=new double[a.Ports.Length];
        for(int g=0;g<a.Ports.Length;g++)for(int j=0;j<a.Ports.Length;j++)a.InitialFlow[g]+=a.Y[g,j]*a.Pressure[a.Ports[j]];
        return a;
    }
    private static void Accepted(bool sor,bool duplicate=false)
    {
        var a=Grid(sor,duplicate);var p=(float[])a.Pressure.Clone();var f=(double[])a.InitialFlow.Clone();
        var v=GuardedPortBlock.Solve(a);
        Check(v.Cells.SequenceEqual(new[]{7,8}),"unique adjacent port cells");
        Check(v.Frames.Count==a.Sweeps&&v.Frames.All(k=>k.EnergyUpper<=0&&k.MaxPressurePa<=GuardedPortBlock.MaxPa&&k.MaxFlowQ<=GuardedPortBlock.MaxQ),"per-stage guards");
        Check(v.Frames.Any(k=>k.EnergyUpper<0),"actual stored descent");
        Check(v.Pressure.Max(x=>Math.Abs(x))<p.Max(x=>Math.Abs(x)),"bounded manufactured solution improves");
        for(int g=0;g<a.Ports.Length;g++) { double exact=0;for(int j=0;j<a.Ports.Length;j++)exact+=a.Y[g,j]*v.Pressure[a.Ports[j]];Check(v.Flow[g]==exact,"exact final flow"); }
        Check(a.Pressure.SequenceEqual(p)&&a.InitialFlow.SequenceEqual(f),"detached native input contract");
    }
    private static void Reject(Action<GuardedPortBlock.Input> alter,string reason,int fault=0)
    {
        var a=Grid(true);alter(a);var p=(float[])a.Pressure.Clone();var f=(double[])a.InitialFlow.Clone();
        try { GuardedPortBlock.Solve(a,fault);throw new Exception("invalid input accepted: "+reason); }
        catch(InvalidOperationException ex) { Check(ex.Message.Contains(reason),"unexpected rejection: "+ex.Message); }
        Check(a.Pressure.SequenceEqual(p)&&a.InitialFlow.SequenceEqual(f),"rejection altered caller state");
    }
    private static void FourPortCombined()
    {
        var a=Grid(false);a.Sweeps=1;a.Ports=new[]{7,8,12,13};a.Y=new double[4,4];
        a.F0=new double[4];a.InitialFlow=new double[4];a.CertifyCombinedDominance=true;
        for(int i=0;i<4;i++)for(int j=0;j<4;j++)a.Y[i,j]=i==j?95.999999999: -32;
        for(int g=0;g<4;g++)for(int j=0;j<4;j++)a.InitialFlow[g]+=a.Y[g,j]*a.Pressure[a.Ports[j]];
        var v=GuardedPortBlock.Solve(a);
        Check(v.Cells.Length==4&&v.Frames.Count==1&&v.Frames[0].EnergyUpper<=0,"four-port combined SPD");
        Check(v.InitialResidual.Length==3&&v.FinalResidual.Length==3,"whole-row residual diagnostics");
    }
    public static int Main()
    {
        Action[] tests={
            ()=>Accepted(true),()=>Accepted(false),()=>Accepted(true,true),()=>Accepted(false,true),()=>FourPortCombined(),
            ()=>Reject(a=>{a.CertifyCombinedDominance=true;a.Y[0,0]=0;},"combined operator"),
            ()=>Reject(a=>a.PressureLimitPa=1,"pressure envelope"),
            ()=>Reject(a=>a.FlowLimitQ=1,"working flow envelope"),
            ()=>Reject(a=>a.Y[0,1]=-127,"asymmetric"),
            ()=>Reject(a=>a.Y[0,0]=0,"PSD"),
            ()=>Reject(a=>a.Pressure[7]=float.NaN,"initial field"),
            ()=>Reject(a=>a.Pressure[7]=1000,"pressure envelope"),
            ()=>Reject(a=>a.FPerQ=.001,"working flow envelope"),
            ()=>Reject(a=>a.InitialFlow[0]+=1,"initial native flow mismatch"),
            ()=>Reject(a=>a.Omega[7]=2,"invalid omega"),
            ()=>Reject(a=>{},"injected rejection after scratch sweep",2),
            ()=>Reject(a=>a.Ports=Array.Empty<int>(),"port/sweep bounds"),
            ()=>Reject(a=>a.Evaluate=(p,f)=>{f[0]=0;f[1]=0;},"native affine disagreement")
        };
        int passed=0;for(int i=0;i<tests.Length;i++)try {tests[i]();passed++;Console.WriteLine("PASS "+(i+1));}
        catch(Exception ex){Console.Error.WriteLine("FAIL "+(i+1)+": "+ex);}
        Console.WriteLine(passed+"/"+tests.Length+" managed guarded-port cases passed");return passed==tests.Length?0:1;
    }
}
