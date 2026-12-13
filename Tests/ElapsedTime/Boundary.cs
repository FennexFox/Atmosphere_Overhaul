using System;
using System.Linq;
using AtmosphereOverhaul.Simulation;

sealed partial class Trial
{
    sealed partial class Deadline
    {
        // Only the producer owns the requested value. Reserve copies the
        // interval command to the worker after the previous drain.
        void DrainBatch()
        {
            Check(!Clean && !Permit(produced+1,true,true),"replace during solve");
            Finish();
            Check(!Pump() && !Clean && !Permit(produced+1,true,true),"replace before gas");
            gas.SetResult(true);
            Check(!Clean && !Permit(produced+1,true,true),"completed handle still owned");
            Check(Pump() && !Pump(),"collect once");
        }

        static Trial Replay(bool delayed)
        {
            var m=new Deadline();
            var reference=new Trial();
            float requested=1;
            double spin=0;
            int tick=0;
            foreach(float expected in new[]{1f,1f,0f,0f,.5f})
            {
                int width=m.deadline-tick;
                m.command=requested;
                Check(m.command==expected,"interval start");
                for(int j=0;j<width;j++)
                {
                    tick++;
                    if(!m.Permit(tick,false,true)) m.DrainBatch();
                    if(tick==8 || tick==12 || tick==23) requested=0;
                    if(tick==9 || tick==21) requested=1;
                    if(tick==35) requested=.5f;
                    if(m.local!=null)
                        Check(m.worker.net.FanSpeed[0]==reference.net.FanSpeed[0],"old command changed");
                    m.Produce(tick,m.command,true);
                }
                reference.net.FanSpeed[0]=expected;
                reference.Step(width,width);
                spin=expected+(spin-expected)*Math.Exp(-width/60d);
                Check(Math.Abs(reference.net.RegressionFanSpin(0)-spin)<1e-7,"fan elapsed time");
                if(tick==18) Console.WriteLine($"delayed={delayed} spin18={reference.net.RegressionFanSpin(0):R}");
                if(!delayed || tick==54)
                {
                    m.DrainBatch();
                    SameState(m.worker,reference);
                }
            }
            Check(m.Clean && m.committed==54 && m.drains==5 && m.notifications==5 &&
                m.spans.SequenceEqual(new[]{6,12,12,12,12}),"span accounting");
            return m.worker;
        }

        // Same elapsed ticks, inputs and first solve. The only new event is
        // a save request at a strictly interior position in the warm interval.
        static void SaveTiming()
        {
            var continuous=new Trial();
            continuous.Step(6,6);
            continuous.Step(12,12);
            double maxP=0,maxQ=0,maxVolume=0;
            int at=0;
            for(int offset=1;offset<12;offset++)
            {
                var split=Started();
                split.DrainBatch();
                for(int t=7;t<=6+offset;t++) split.Produce(t,1,true);
                Check(!split.Clean && split.Reserve(true),"save close");
                split.DrainBatch();
                Check(split.Clean && split.committed==6+offset,"save tail ownership");
                for(int t=7+offset;t<=18;t++) split.Produce(t,1,true);
                Check(split.Reserve(true),"resume tail");
                split.DrainBatch();
                var w=split.worker;
                Check(split.Clean && w.tick==18 && w.steps==3 && w.krylov==108 &&
                    w.pressureErrorBound<.01 && w.maxBalance<1e-10 &&
                    Math.Abs(w.net.RegressionFanSpin(0)-continuous.net.RegressionFanSpin(0))<1e-7,
                    "same clock save split");
                double pressure=w.ports.Max(c=>Math.Abs((double)w.p[c]-continuous.p[c]));
                if(pressure>maxP) { maxP=pressure; at=offset; }
                maxQ=Math.Max(maxQ,w.net.GrilleQ.Zip(continuous.net.GrilleQ,(a,b)=>Math.Abs(a-b)).Max());
                maxVolume=Math.Max(maxVolume,w.volume.Zip(continuous.volume,(a,b)=>Math.Abs(a-b)).Max());
                if(offset==6) Console.WriteLine($"save midpoint pressure delta={pressure:R}");
            }
            Console.WriteLine($"save-only split peak Pa={maxP:R} at {at}, Q={maxQ:R}, volume={maxVolume:R}");
        }

        internal static void Batched()
        {
            SameState(Replay(false),Replay(true));
            SaveTiming();
            var x=new Trial();
            x.Step(6,6);
            const float dt=12/30f;
            foreach(float opening in new[]{0f,1f})
            {
                x.net.GrilleOpening[0]=opening;
                x.net.PrepareStep(x.p,Ambient,x.t,x.zero,x.zero,x.mask,dt,2*1.2f/dt,DuctNetwork.Pstd/Ambient/10);
                Check(x.net.GrilleIsOpen(0)==(opening>0) && x.net.GrilleIsOpen(1),"grille preparation");
            }
            Console.WriteLine("PASS batched settings, drain ownership and grille preparation");
        }
    }
}
