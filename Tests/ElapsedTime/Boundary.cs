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

        internal static void Batched()
        {
            SameState(Replay(false),Replay(true));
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
