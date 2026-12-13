using System;
using System.Linq;
using AtmosphereOverhaul.Simulation;

sealed partial class Trial
{
    // Match the non-bridge, uncapped branch of MoveDuctGas on four distinct
    // cells. The queued flow is real. Room density reads and writes are local.
    static double Transfer(DuctNetwork graph, DuctGasStep step, float[] cells, bool report)
    {
        var source=new double[cells.Length];
        var received=new double[cells.Length];
        var field=new double[graph.NodeCount];
        var netVolume=new double[graph.KeyCount];
        double before=cells.Sum(v=>(double)v), taken=0, rounding=0;
        for(int i=0;i<cells.Length;i++)
        {
            double volume=step.GrilleQ[i]*step.Dt;
            netVolume[graph.GrilleKey[i]]+=volume;
            if(volume<=0) continue;
            double take=cells[i]*volume/DuctNetwork.CellVolume*DuctNetwork.Pstd/step.PortAbs[i];
            Check(take>0 && take<cells[i],"interior gas take");
            source[i]=take/volume;
            taken+=take;
            double after=cells[i]-take;
            cells[i]=(float)after;
            rounding+=cells[i]-after;
        }
        for(int i=0;i<graph.ChainCount;i++)
        {
            double volume=step.ChainQ[i]*step.Dt;
            netVolume[graph.ChainStart[i]]-=volume;
            netVolume[graph.ChainEnd[i]]+=volume;
        }
        Check(netVolume.All(v=>Math.Abs(v)<1e-10),"gas signed volume per key");
        graph.Advect(new[]{field},1,new[]{source},new[]{received},step.ChainQ,
            step.GrilleQ,step.Amount,step.Dt,step.Substeps);
        for(int i=0;i<cells.Length;i++)
        {
            Check(received[i]>=0 && (step.GrilleQ[i]<0 || received[i]==0),"gas direction");
            double after=cells[i]+received[i];
            Check(after<100,"gas cap excluded");
            cells[i]=(float)after;
            rounding+=cells[i]-after;
        }
        // Sum the implicit key mixing equations. Advect uses a 1e-6
        // concentration hold per key (initially clear here), not NodeAmount.
        double hold=graph.KeyNode.Sum(n=>1e-6*field[n]);
        double imbalance=graph.KeyNode.Select((n,k)=>netVolume[k]*field[n]).Sum();
        double given=received.Sum();
        double residual=cells.Sum(v=>(double)v)-before+hold+imbalance-rounding;
        Check(given>0 && hold>0 && Math.Abs(taken-given-hold-imbalance)<1e-12 &&
            Math.Abs(residual)<1e-12,"continuous gas budget");
        // TransferDuctState copies concentrations, including non-key samples.
        // Compare that storage convention with the actual mixing equation.
        double sampled=field.Zip(step.Amount,(c,v)=>c*v).Sum();
        Check(sampled>hold && Math.Abs(taken-given-sampled)>1e-6,"distinct storage conventions");
        if(report) Console.WriteLine($"node-weighted sample={sampled:R} gas take={taken:R} give={given:R} hold={hold:R} rounding={rounding:R} residual={residual:R}");
        return given;
    }

    static void BoundaryGas()
    {
        var x=new Trial();
        x.Step(6,6);
        var owner=x.net;
        var step=new DuctGasStep {
            ChainQ=(double[])owner.ChainQ.Clone(), GrilleQ=(double[])owner.GrilleQ.Clone(),
            Amount=(double[])owner.NodeAmount.Clone(), Dt=owner.LastDt,
            Substeps=owner.Substeps(owner.ChainQ,owner.GrilleQ,owner.NodeAmount,owner.LastDt),
            PortAbs=x.ports.Select(c=>(double)Math.Max(1000f,Ambient+x.p[c])).ToArray()
        };
        Check(step.GrilleQ.Min()<0 && step.GrilleQ.Max()>0 && Math.Abs(step.GrilleQ.Sum()*step.Dt)<1e-10,
            "bidirectional gas witness");
        lock(owner.GasLock) owner.PendingGas.Add(step);
        // Two independent orderings of the same emission and one Finish.
        // Read density from the sealed interval first. Apply later additions
        // to the drained state, never restore a stale copy over new inputs.
        var ordered=new float[]{20,15,10,5};
        var live=(float[])ordered.Clone();
        int inlet=Array.IndexOf(step.GrilleQ,step.GrilleQ.Max());
        live[inlet]+=8;
        DuctGasStep receipt;
        lock(owner.GasLock)
        {
            receipt=owner.PendingGas.Single();
            owner.PendingGas.Clear();
        }
        double timely=Transfer(owner,receipt,ordered,true);
        ordered[inlet]+=8;
        double early=Transfer(owner,receipt,live,false);
        Check(early>timely && !live.SequenceEqual(ordered),"late emission must expose live-read hazard");
        Console.WriteLine($"next-interval +8 at inlet {inlet}, excess gas delivered with live drain={early-timely:R}");
    }
}
