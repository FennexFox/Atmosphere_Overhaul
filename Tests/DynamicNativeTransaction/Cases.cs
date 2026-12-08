using System;
using System.Linq;
using AtmosphereOverhaul.Simulation;
using Input=AtmosphereOverhaul.Simulation.GuardedPortBlock.Input;
using Topology=AtmosphereOverhaul.Simulation.DynamicOperatorEpoch.Topology;
using Fault=AtmosphereOverhaul.Simulation.DynamicGuardedSolve.Fault;

internal static class Cases
{
    private static void Check(bool ok,string reason){if(!ok)throw new Exception(reason);}
    private static void Reject(Action action,string reason)
    {
        try{action();}catch(InvalidOperationException e){Check(e.Message.Contains(reason),e.Message);return;}
        throw new Exception("unexpected acceptance: "+reason);
    }
    private sealed class State
    {
        internal float[] X={1f,-0f},Beta={0f,1f},Rhs={3f,-3f},Multiplier={1f,1f},P={0f,0f};
        internal double[] F={0d,0d},Recorded={-0d,0d};
        internal int[] Candidates={6,7};internal int Stamp=-1;internal bool Record;
        internal DynamicStateCheckpoint Snapshot()
        {
            var s=new DynamicStateCheckpoint();s.ArraySlot(()=>X);s.ArraySlot(()=>Beta);s.ArraySlot(()=>Rhs);s.ArraySlot(()=>Multiplier);
            s.ArraySlot(()=>P);s.ArraySlot(()=>F);s.ArraySlot(()=>Recorded);s.ArraySlot(()=>Candidates,v=>Candidates=v);
            s.Scalar(()=>Stamp,v=>Stamp=v);s.Scalar(()=>Record,v=>Record=v);return s;
        }
        internal void Update(){X[0]=.5f;Beta[0]=3;Rhs[0]=1.25f;Multiplier[0]=.5f;Candidates=new[]{8};Stamp=7;}
        internal void Commit(){P[0]=.15625f;F[0]=.3125;Recorded[0]=F[0];Record=true;}
    }
    private static void Rollback(string phase)
    {
        var s=new State();var originalCandidates=s.Candidates;var checkpoint=s.Snapshot();
        s.Update();if(phase=="Record")s.Commit();
        Check(!checkpoint.Matches(),"mutation not detected");checkpoint.Restore();
        Check(checkpoint.Matches()&&ReferenceEquals(originalCandidates,s.Candidates)&&!s.Record,"rollback state");
        Console.WriteLine("rollback "+phase+" PASS");
    }
    private static void Terminal()
    {
        var s=new State();s.Update();var accepted=s.Snapshot();s.X[0]=.25f;s.Multiplier[0]=.25f;s.Rhs[0]=.5f;
        Check(!accepted.Matches(),"terminal probe no mutation");accepted.Restore();
        Check(accepted.Matches()&&s.X[0]==.5f&&s.Rhs[0]==1.25f,"terminal probe did not retain accepted state");
        Console.WriteLine("terminal restore PASS");
    }
    private static Input Grid(bool sor)
    {
        var a=new Input{Width=5,Height=5,Sweeps=sor?24:23,Pressure=new float[25],Mask=new float[25],
            X=new float[25],Z=new float[25],Alpha=new float[25],Beta=new float[25],Pn=new float[25],Rhs=new float[25],
            Omega=sor?new float[25]:null,Ports=new[]{6,7},Y=new double[,]{{1,-1},{-1,1}},F0=new double[2],InitialFlow=new double[2],
            PaPerUnit=12,FPerQ=1,CoarseGroups=new[]{new[]{6,7},new[]{16}}};
        foreach(int c in new[]{6,7,16}){a.Mask[c]=1;a.Alpha[c]=2;if(sor)a.Omega[c]=.5f;}
        a.X[6]=1;a.Rhs[6]=3;a.Rhs[7]=-3;a.Rhs[16]=1;return a;
    }
    private static Topology Meta()=>new Topology{AirStamp=3,DuctPrepareSerial=1,GrilleComponents=new[]{0,0},GrilleOpen=new[]{true,true}};
    private static void Evaluator(float[] p,double[] f){f[0]=(double)p[6]-p[7];f[1]=(double)p[7]-p[6];}
    private static void NativeEvaluate(bool sor)
    {
        var a=Grid(sor);var m=Meta();var cp=new DynamicStateCheckpoint();cp.ArraySlot(()=>a.Pressure);cp.ArraySlot(()=>a.InitialFlow);cp.ArraySlot(()=>a.X);cp.ArraySlot(()=>a.Rhs);cp.ArraySlot(()=>a.Beta);
        Action<DynamicGuardedSolve.Update> update=u=>{if(u.CompletedSweeps==4){u.X[6]=.5f;u.Rhs[6]=1.25f;u.Rhs[7]=-1.25f;}if(u.IsFinal)u.Beta[6]=u.Beta[7]=3;};
        var reference=DynamicGuardedSolve.Run(a,m,update);int calls=0;
        var result=DynamicGuardedSolve.RunNative(a,m,update,(p,f)=>{Evaluator(p,f);calls++;});
        // Each window initial observation, pre/post block per sweep, one extra
        // red half observation per SOR sweep, and three coarse observations.
        int expected=7+a.Sweeps*(sor?3:2)+3;
        Check(calls==expected,"native evaluation count "+calls+" expected "+expected);
        Check(cp.Matches()&&result.FinalEpoch==3,"caller mutation/epoch");
        Check(DynamicStateCheckpoint.Equal(result.Final.Pressure,reference.Final.Pressure)&&DynamicStateCheckpoint.Equal(result.Final.InitialFlow,reference.Final.InitialFlow),"native/reference mismatch");
        Check(result.Final.Pressure[6]==.15625f&&result.Final.InitialFlow[0]==.3125,"independent exact answer");
        Console.WriteLine("evaluator "+(sor?"SOR24":"Jacobi23")+" calls="+calls+" PASS");
    }
    private static void AffineRejection()
    {
        var a=Grid(false);int calls=0;var cp=new DynamicStateCheckpoint();cp.ArraySlot(()=>a.Pressure);cp.ArraySlot(()=>a.InitialFlow);
        Reject(()=>DynamicGuardedSolve.RunNative(a,Meta(),null,(p,f)=>{Evaluator(p,f);if(++calls>4)f[0]+=.125;}),"native affine disagreement");
        Check(cp.Matches(),"failed evaluator published scratch");
        Console.WriteLine("affine rejection PASS");
    }
    private static void Reset()
    {
        float[] basis={1f,.5f}, multiplier={.25f,.5f}, represented={.25f,.25f};
        DynamicOperatorEpoch.RequireChokeRepresentation(basis,multiplier,represented);
        var cp=new DynamicStateCheckpoint();cp.ArraySlot(()=>multiplier);cp.ArraySlot(()=>represented);
        multiplier[0]=multiplier[1]=1;Reject(()=>DynamicOperatorEpoch.RequireChokeRepresentation(basis,multiplier,represented),"choke representation mismatch");
        cp.Restore();Check(cp.Matches(),"reset rollback");
        Console.WriteLine("reset rejection PASS");
    }
    public static void Main()
    {
        Rollback("Update");Rollback("Record");Terminal();NativeEvaluate(false);NativeEvaluate(true);AffineRejection();Reset();
        Console.WriteLine("7/7 B03b transaction/evaluator cases passed");
    }
}
