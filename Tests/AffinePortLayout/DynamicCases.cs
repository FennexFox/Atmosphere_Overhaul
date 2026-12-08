using System;
using System.Linq;
using AtmosphereOverhaul.Simulation;
using Input = AtmosphereOverhaul.Simulation.GuardedPortBlock.Input;
using Response = AtmosphereOverhaul.Simulation.DuctPreparationIdentity.Response;
using Topology = AtmosphereOverhaul.Simulation.DynamicOperatorEpoch.Topology;
using Fault = AtmosphereOverhaul.Simulation.DynamicGuardedSolve.Fault;
using Change = AtmosphereOverhaul.Simulation.DynamicOperatorEpoch.Change;

internal static partial class Cases
{
    // Independent exact-dyadic targets for three coupled port cells and one
    // independent smoother row. The port RHS is formed by the existing dense
    // full-packed reference, never by the compact adapter or its factors.
    private static double[] Target(int stage) => new[]{.5+stage*.125,-.25-stage*.0625,.75+stage*.125,.5};
    private static void TargetRhs(Input a,Response s,int stage)
    {
        var b=Matrix(a,s);var t=Target(stage);
        for(int i=0;i<Cells.Length;i++)
        {
            double v=0;for(int j=0;j<Cells.Length;j++)v+=b[i,j]*t[j];
            for(int g=0;g<s.F0.Length;g++)if(s.PortCells[g]==Cells[i])v+=s.F0[g];
            a.Rhs[Cells[i]]=(float)v;
            Check(a.Rhs[Cells[i]]==v,"manufactured RHS not exact");
        }
    }
    private static Input DynamicGrid(Response s,bool sor,bool coarse)
    {
        var a=Grid(s,AffinePortLayout.Build(s,25),sor);
        a.Sweeps=sor?24:23;a.JacobiWeight=sor?1f:2f/3f;
        if(sor)a.Omega[11]=.5f;
        a.Z[6]=0; // independent smoother row, exact target .5
        if(coarse)a.CoarseGroups=new[]{new[]{6,7,8},new[]{11}};
        TargetRhs(a,s,0);
        a.Ports=null;a.Y=null;a.F0=null;a.InitialFlow=null;
        return a;
    }
    private sealed class Preparation
    {
        internal readonly object Graph=new object();
        internal readonly DuctPreparationIdentity Owner=new DuctPreparationIdentity();
        internal Response Response;
        internal DuctPreparationIdentity.Lease Lease;
        internal Preparation(Response s) { Publish(s); }
        internal void Publish(Response s)
        {
            Response=s;Lease=Owner.Publish(Owner.Begin(Graph),Graph,s);Owner.AcquireSolve(Lease,Graph,s);
        }
        internal void Require()=>Owner.RequireSolve(Lease,Graph,Response);
        internal void Evaluate(float[] p,double[] f)=>Array.Copy(NativeFlows(Response,p),f,f.Length);
        internal AffineDynamicSolve.Result Run(Input a,Action<DynamicGuardedSolve.Update> update=null,
            Action<float[],double[]> evaluator=null,Fault fault=Fault.None)
            => AffineDynamicSolve.Run(a,Lease.Generation,()=>Response,Require,NativeFlows(Response,a.Pressure),update,evaluator??new Action<float[],double[]>(Evaluate),fault);
        internal void Consume()
        {
            var receipt=Owner.MarkRecorded(Lease,Graph,Response);Owner.ConsumeFinish(receipt,Graph,Response);
        }
    }
    private static void VerifyWindows(bool sor,bool coarse,bool change,Preparation prep,Input a)
    {
        var s=prep.Response;var total=a.Sweeps;var oldP=(float[])a.Pressure.Clone();var oldX=(float[])a.X.Clone();var oldZ=(float[])a.Z.Clone();var oldB=(float[])a.Beta.Clone();var oldR=(float[])a.Rhs.Clone();
        var model=DynamicGrid(s,sor,coarse);int updateCount=0;
        var result=prep.Run(a,u=>{
            updateCount++;
            Check(u.CompletedSweeps==(updateCount==6?total-1:4*updateCount),"update cadence");
            Check(u.IsFinal==(updateCount==6),"final update before last sweep");
            if(!change)return;
            model.X[6]=updateCount%2==1?.5f:1f;
            model.Z[7]=updateCount%2==1?.25f:0f;
            model.Beta[8]=updateCount%2==1?.25f:.5f;
            TargetRhs(model,s,updateCount);
            Array.Copy(model.X,u.X,25);Array.Copy(model.Z,u.Z,25);Array.Copy(model.Beta,u.Beta,25);Array.Copy(model.Rhs,u.Rhs,25);
        });
        var solve=result.Solve;
        Check(result.Generation==prep.Lease.Generation && solve.Windows.Count==7 && updateCount==6,"generation/windows");
        Check(solve.FinalEpoch==(change?7:1),"terminal epoch");
        for(int k=0;k<6;k++)
        {
            var t=solve.Transitions[k];Check(t.CompletedSweeps==(k==5?total-1:4*(k+1)),"transition position");
            Check(t.Change==(change?Change.Atmosphere|Change.Rhs:Change.None),"transition kind");
            Check(t.BeforeEpoch==(change?k+1:1) && t.AfterEpoch==(change?k+2:1),"transition lease");
        }
        int done=0,coarseCount=0;float smooth=0;double[] last= new double[4];
        for(int k=0;k<solve.Windows.Count;k++)
        {
            var w=solve.Windows[k];var stage=change?k:0;var expected=Target(stage);
            Check(w.FirstSweep==done+1 && w.Epoch==(change?k+1:1),"window start/epoch");
            Check(w.Solve.Cells.SequenceEqual(new[]{6,7,8}),"unique block cells");
            foreach(var frame in w.Solve.Frames)
            {
                done++;
                // All active port cells are solved simultaneously. With the
                // disconnected smoother row, exact target is independent of it.
                for(int i=0;i<3;i++)
                {
                    Check(frame.Before[i]==last[i],"independent preblock pressure");
                    Check(frame.After[i]==expected[i],"exact dyadic block target");
                    last[i]=expected[i];
                }
                smooth=smooth+(sor?.5f:2f/3f)*(.5f-smooth);
                var p=new float[25];for(int i=0;i<3;i++)p[Cells[i]]=(float)last[i];p[11]=smooth;
                var layout=AffinePortLayout.Build(s,25);
                Check(layout.ExpandFlows(frame.Flow).SequenceEqual(NativeFlows(s,p)),"independent full frame flow");
                Check(frame.EnergyUpper<=0,"stored block energy");
                bool scheduled=coarse&&(done==8||done==16||done==total);
                Check((frame.CoarseRows!=null)==scheduled,"coarse cadence");
                if(scheduled)
                {
                    coarseCount++;Near(frame.CoarseShift[0],0,"port coarse no-op");Near(frame.CoarseShift[1],.5-smooth,"independent smoother coarse shift");
                    Check(frame.CoarseEnergyUpper<=0,"stored coarse energy");smooth=.5f;
                    p[11]=smooth;Check(layout.ExpandFlows(frame.CoarseFlow).SequenceEqual(NativeFlows(s,p)),"independent coarse full flow");
                }
            }
            Check(w.LastSweep==done && w.Solve.Pressure[11]==smooth,"window endpoint");
            for(int i=0;i<3;i++)Check(w.Solve.Pressure[Cells[i]]==expected[i],"window port endpoint");
            // Only the independent row has residual, measured in Pa/diag.
            double residual=Math.Abs(.5-smooth)*s.PaPerUnit;
            Near(w.Solve.FinalResidual[0],4,"active rows");Near(w.Solve.FinalResidual[1],residual/2,"independent RMS");Near(w.Solve.FinalResidual[2],residual,"independent max");
        }
        Check(done==total && coarseCount==(coarse?3:0),"total sweep/coarse count");
        Check(result.FullFlow.SequenceEqual(NativeFlows(s,solve.Final.Pressure)),"full terminal flow");
        for(int g=0;g<s.PortCells.Length;g++)Check(result.PortUnits[g]==solve.Final.Pressure[s.PortCells[g]],"original Record pressure order");
        Check(a.Pressure.SequenceEqual(oldP)&&a.X.SequenceEqual(oldX)&&a.Z.SequenceEqual(oldZ)&&a.Beta.SequenceEqual(oldB)&&a.Rhs.SequenceEqual(oldR),"caller arrays unchanged");
        prep.Require(); // adapter has not consumed actual Record or Finish
        if(!change)
        {
            var layout=AffinePortLayout.Build(s,25);var fixedInput=DynamicGrid(s,sor,coarse);
            fixedInput.Ports=layout.Ports;fixedInput.Y=layout.Y;fixedInput.F0=layout.F0;fixedInput.InitialFlow=layout.ProjectFlows(NativeFlows(s,fixedInput.Pressure));
            var fixedResult=GuardedPortBlock.SolveAffine(fixedInput);
            Check(fixedResult.Pressure.SequenceEqual(solve.Final.Pressure)&&fixedResult.Flow.SequenceEqual(solve.Final.InitialFlow),"fixed affine equivalence");
        }
    }
    private static void DynamicWindows(bool sor,bool coarse,bool change=true)
    {
        var prep=new Preparation(Fixture());VerifyWindows(sor,coarse,change,prep,DynamicGrid(prep.Response,sor,coarse));prep.Consume();
    }
    private static void DynamicReprepare()
    {
        var prep=new Preparation(Fixture());var old=prep.Lease;
        VerifyWindows(true,true,true,prep,DynamicGrid(prep.Response,true,true));prep.Consume();
        var next=Fixture();next.Order=new[]{3,2,0,4,1};next.PortCells[3]=7;next.AirStamp++;
        prep.Publish(next);Check(prep.Lease.Generation==old.Generation+1,"new preparation generation");
        Reject(()=>prep.Owner.RequireSolve(old,prep.Graph,next),"stale lease");
        VerifyWindows(false,true,true,prep,DynamicGrid(next,false,true));prep.Consume();
        // Closing a duplicate retains the atmospheric block cell and removes
        // the inactive grille response. Coarse selection is external.
        next=Fixture();next.Open[3]=false;next.F0[3]=0;next.Y[0]=next.Y[2]=next.Y[6]=next.Y[8]=0;
        prep.Publish(next);var closed=DynamicGrid(next,true,false);
        VerifyWindows(true,false,true,prep,closed);prep.Consume();
        prep.Publish(Fixture());Check(prep.Lease.Generation==4,"reopened generation");
        VerifyWindows(false,false,true,prep,DynamicGrid(prep.Response,false,false));prep.Consume();
    }
    private static void DynamicFaults()
    {
        foreach(var fault in new[]{Fault.AfterUpdate,Fault.AfterWindow,Fault.BeforeReturn})
        {
            var prep=new Preparation(Fixture());var a=DynamicGrid(prep.Response,true,true);
            var old=(float[])a.Pressure.Clone();var rhs=(float[])a.Rhs.Clone();
            Reject(()=>prep.Run(a,u=>{},null,fault),"injected");
            Check(a.Pressure.SequenceEqual(old)&&a.Rhs.SequenceEqual(rhs),"scratch rejection mutated caller");
            prep.Require();prep.Owner.Reject(prep.Lease);
        }
    }
    private static void DynamicEvaluatorGuards()
    {
        var prep=new Preparation(Fixture());var a=DynamicGrid(prep.Response,false,false);
        Reject(()=>prep.Run(a,u=>prep.Response.F0[0]+=1),"response changed");prep.Response.F0[0]-=1;
        Reject(()=>prep.Run(a,null,(p,f)=>{prep.Evaluate(p,f);f[2]=1;}),"inactive/full flow");
        Reject(()=>prep.Run(a,null,(p,f)=>{var v=NativeFlows(prep.Response,p);Array.Copy(v,f,f.Length-1);}),"inactive/full flow");
        Reject(()=>prep.Run(a,null,(p,f)=>{prep.Evaluate(p,f);p[6]+=1;}),"evaluator changed pressure");
        // 7 initial evaluations + 2 per Jacobi sweep + independent terminal.
        int calls=0;
        Reject(()=>prep.Run(a,null,(p,f)=>{prep.Evaluate(p,f);if(++calls==54)f[0]+=.125;}),"terminal full flow mismatch");
        Check(calls==54,"terminal evaluation count");prep.Owner.Reject(prep.Lease);
    }
    private static void DynamicPolicy()
    {
        var s=Fixture();var prep=new Preparation(s);var a=DynamicGrid(s,false,false);
        a.JacobiWeight=1;Reject(()=>prep.Run(a),"unsupported affine sweep method");
        a.JacobiWeight=2f/3f;a.Sweeps=24;Reject(()=>prep.Run(a),"unsupported affine sweep method");
        var l=AffinePortLayout.Build(s,25);var passive=Grid(s,l,true);passive.Sweeps=24;
        var t=new Topology{AirStamp=s.AirStamp,DuctPrepareSerial=prep.Lease.Generation,GrilleComponents=l.Components,GrilleOpen=new[]{true,true,true,true}};
        Reject(()=>DynamicGuardedSolve.Run(passive,t,null),"nonpassive affine source");
        prep.Owner.Reject(prep.Lease);
        s=Fixture();Array.Clear(s.Open,0,s.Open.Length);Array.Clear(s.Y,0,s.Y.Length);Array.Clear(s.F0,0,s.F0.Length);
        prep.Publish(s);a=DynamicGrid(s,true,false);Reject(()=>prep.Run(a),"inactive preparation");prep.Owner.Reject(prep.Lease);
    }
    private static void AdditionalBlockSupport()
    {
        var s=Fixture();var prep=new Preparation(s);var a=DynamicGrid(s,true,false);
        a.Z[6]=1;TargetRhs(a,s,0);a.AdditionalBlockCells=new[]{11};
        var answer=prep.Run(a);var target=Target(0);
        foreach(var window in answer.Solve.Windows)
        {
            Check(window.Solve.Cells.SequenceEqual(Cells),"extended block lost in window");
            foreach(var frame in window.Solve.Frames)for(int i=0;i<Cells.Length;i++)
                Check(frame.After[i]==target[i],"extended block exact dyadic solution");
        }
        Check(answer.FullFlow.SequenceEqual(NativeFlows(s,answer.Solve.Final.Pressure)),"extended block exact Record");
        a.AdditionalBlockCells=new[]{6};Reject(()=>prep.Run(a),"invalid additional block cell");
        prep.Owner.Reject(prep.Lease);
        var layout=AffinePortLayout.Build(s,25);var input=Grid(s,layout,true);
        var t=new Topology {AirStamp=s.AirStamp,DuctPrepareSerial=1,GrilleComponents=layout.Components,GrilleOpen=new[]{true,true,true,true}};
        var epoch=new DynamicOperatorEpoch();epoch.Observe(input,t);var lease=epoch.Current;
        input.AdditionalBlockCells=new[]{11};Reject(()=>epoch.RequireCurrent(lease,input,t),"unobserved operator change");
        Check(epoch.Observe(input,t)==Change.Support,"extended block support epoch");
        Reject(()=>GuardedPortBlock.Solve(input),"additional block support policy");
    }
    // Actual binary32 stores of a symmetric 2-cell principal block can
    // increase energy at the representation floor. The ordinary port-only
    // contract still rejects; the optional extended block discards the trial.
    private static void ExtendedBlockStoreFloor()
    {
        var a=new Input {Width=5,Height=5,Sweeps=1,Pressure=new float[25],Mask=new float[25],
            Alpha=new float[25],Beta=new float[25],Pn=new float[25],Rhs=new float[25],X=new float[25],Z=new float[25],
            Ports=new[]{6},AdditionalBlockCells=new[]{7},Y=new double[1,1],F0=new double[1],InitialFlow=new double[1],
            PaPerUnit=12,FPerQ=.101325,CertifyCombinedDominance=true};
        a.Pressure[6]=a.Pressure[7]=1f;a.Mask[6]=a.Mask[7]=1f;a.Alpha[6]=a.Alpha[7]=.001f;a.X[6]=1f;
        a.Rhs[6]=.0010000778129324317f;a.Rhs[7]=.0010000159963965416f;
        var answer=GuardedPortBlock.SolveAffine(a);var frame=answer.Frames[0];
        Check(frame.BlockSkippedEnergy&&frame.BlockSkippedEnergyUpper>0&&frame.EnergyUpper==0
            && frame.Before.SequenceEqual(frame.After)&&answer.Pressure.SequenceEqual(a.Pressure)
            && frame.BlockSkipResidualBefore<=frame.BlockSkipResidualFloor&&frame.BlockSkipResidualTrial<=frame.BlockSkipResidualFloor,
            "extended block store-floor no-op");
        a.AdditionalBlockCells=null;a.Ports=new[]{6,7};a.Y=new double[2,2];a.F0=new double[2];a.InitialFlow=new double[2];
        Reject(()=>GuardedPortBlock.SolveAffine(a),"uncertified stored block energy");
    }
    private static void DynamicCases()
    {
        DynamicWindows(false,false);Console.WriteLine("D01 PASS");
        DynamicWindows(false,true);Console.WriteLine("D02 PASS");
        DynamicWindows(true,false);Console.WriteLine("D03 PASS");
        DynamicWindows(true,true);Console.WriteLine("D04 PASS");
        DynamicWindows(false,true,false);DynamicWindows(true,true,false);Console.WriteLine("D05 PASS");
        DynamicReprepare();Console.WriteLine("D06 PASS");
        DynamicFaults();Console.WriteLine("D07 PASS");
        DynamicEvaluatorGuards();Console.WriteLine("D08 PASS");
        DynamicPolicy();Console.WriteLine("D09 PASS");
        Console.WriteLine("9/9 B04c affine dynamic cases passed");
        AdditionalBlockSupport();Console.WriteLine("B05 extended block support PASS");
        ExtendedBlockStoreFloor();Console.WriteLine("B05 extended block store-floor no-op PASS");
    }
}
