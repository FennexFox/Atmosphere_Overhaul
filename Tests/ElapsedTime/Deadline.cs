using System;
using System.Collections.Generic;
using System.Linq;
using System.Threading.Tasks;
using AtmosphereOverhaul.Simulation;

// Offline only. Run the real detached step at deterministic worker completion.
// The gas task is synthetic. Model the real FIFO payload without a live gas grid.
sealed partial class Trial
{
    sealed partial class Deadline
    {
        readonly Trial worker = new Trial();
        readonly AffineCycleFence fence = new AffineCycleFence();
        TaskCompletionSource<bool> local, gas;
        int start, reserved, committed, produced, deadline = 6;
        int completions, notifications, drains, queuedThrough;
        // Independent of task identity. A paused frame may dirty topology.
        int generation, reservedGeneration;
        bool pumping;
        float command = 1;
        readonly List<int> spans = new List<int>();
        readonly double[] drainedVolume = new double[4];
        bool Failed => fence.Failure != null;
        bool FaultVisible => (local != null && (local.Task.IsFaulted || local.Task.IsCanceled)) ||
            (gas != null && (gas.Task.IsFaulted || gas.Task.IsCanceled));
        bool Clean => !pumping && fence.Idle && local == null && gas == null &&
            queuedThrough == 0 && worker.net.PendingGas.Count == 0 && produced == committed;
        bool Permit(int next, bool mutation, bool overlap)
        {
            if (Failed || FaultVisible || pumping || next != produced + 1 || next > deadline) return false;
            if (mutation && !Clean) return false;
            return fence.Idle || (overlap && next < deadline);
        }

        void Produce(int next, float target, bool overlap)
        {
            Check(Permit(next, target != command, overlap), "unrepresentable tick");
            produced = next;
            command = target;
            if (next == deadline) Check(Reserve(),"missed reservation");
        }

        // A known command boundary can also close a supported short interval.
        // Never round an unknown or unsupported partial interval to 6 or 12.
        bool Reserve(bool exactTail=false)
        {
            int width = produced - committed;
            if (pumping || !fence.Idle || width<1 || width>12) return false;
            if (!exactTail && width!=6 && width!=12) return false;
            if (exactTail)
            {
                var parts=AtmosphereOverhaul.Simulation.Patches.TemporalPatchSubstepSchedule.Build(width,12);
                Check(parts.Length==1 && parts[0]==width,"invalid exact tail");
            }
            fence.BeginLaunch(completions);
            reservedGeneration = generation;
            start = committed;
            reserved = produced;
            deadline = reserved + 12;
            worker.net.FanSpeed[0] = command;
            local = new TaskCompletionSource<bool>();
            gas = new TaskCompletionSource<bool>();
            fence.Launched(local.Task);
            return true;
        }

        void Finish(bool failAfterQueue = false)
        {
            Check(worker.tick == start && queuedThrough == 0 && !local.Task.IsCompleted, "worker owner");
            worker.Step(reserved-start, reserved-start);
            Check(worker.tick == reserved && worker.net.Recorded, "detached Record/Finish");
            var n = worker.net;
            var payload = new DuctGasStep {
                ChainQ=(double[])n.ChainQ.Clone(), GrilleQ=(double[])n.GrilleQ.Clone(),
                Amount=(double[])n.NodeAmount.Clone(), Dt=n.LastDt,
                Substeps=n.Substeps(n.ChainQ,n.GrilleQ,n.NodeAmount,n.LastDt),
                PortAbs=worker.ports.Select(c=>(double)Math.Max(1000f,Ambient+worker.p[c])).ToArray()
            };
            lock(n.GasLock) n.PendingGas.Add(payload);
            queuedThrough = reserved;
            if (failAfterQueue) local.SetException(new InvalidOperationException("after queue"));
            else local.SetResult(true);
        }

        // Invoked independently of tick advance. Never run a producer here.
        bool Pump(bool failDrain = false)
        {
            if (pumping || Failed || fence.Idle) return false;
            pumping = true;
            try
            {
                bool settled = fence.Collect(local.Task, null, gas.Task, null, completions, () => {
                    Check(!Clean && !Pump() && !Reserve(), "reentrant save, pump or launch");
                    if(generation!=reservedGeneration)
                        throw new InvalidOperationException("topology changed before drain");
                    Check(queuedThrough == reserved && committed == start, "FIFO span");
                    var n=worker.net;
                    DuctGasStep payload;
                    lock(n.GasLock)
                    {
                        payload=n.PendingGas.Single();
                        n.PendingGas.Clear();
                    }
                    Check(payload.Dt==(reserved-start)/30f && payload.Substeps>0 &&
                        !ReferenceEquals(payload.GrilleQ,n.GrilleQ) && payload.GrilleQ.SequenceEqual(n.GrilleQ)
                        && payload.ChainQ.SequenceEqual(n.ChainQ) && payload.Amount.SequenceEqual(n.NodeAmount),
                        "Finish payload changed");
                    for(int i=0;i<drainedVolume.Length;i++)
                        drainedVolume[i]+=payload.Dt*payload.GrilleQ[i];
                    Check(drainedVolume.SequenceEqual(worker.volume),"transport time ledger");
                    drains++;
                    queuedThrough = 0;
                    if (failDrain) throw new InvalidOperationException("partial drain");
                    local = gas = null;
                    completions++;
                }, () => local == null && gas == null && queuedThrough == 0,
                   () => completions, () => true);
                if (!settled) return false;
                committed = reserved;
                spans.Add(committed-start);
                notifications++;
                Check(!Clean && !Pump(), "observer reentry");
                fence.Observed();
                return true;
            }
            finally { pumping = false; }
        }

        static void SameState(Trial x, Trial y)
        {
            Check(x.tick == y.tick && x.steps == y.steps && x.krylov == y.krylov &&
                x.net.RegressionFanSpin(0) == y.net.RegressionFanSpin(0) &&
                x.p.SequenceEqual(y.p) && x.t.SequenceEqual(y.t) && x.pending.SequenceEqual(y.pending) &&
                x.net.GrilleQ.SequenceEqual(y.net.GrilleQ) && x.volume.SequenceEqual(y.volume) &&
                x.gross.SequenceEqual(y.gross) && x.accepted.SequenceEqual(y.accepted) &&
                x.consumed == y.consumed && x.proposed == y.proposed, "source or transport divergence");
            Check(Math.Abs(x.proposed-x.consumed-x.pending.Sum(v=>Math.Abs((double)v)))<1e-12 &&
                x.peak<=2000 && x.peakQ<=40 && x.maxBalance<1e-10 && x.pressureErrorBound<.01,
                "detached source and pressure bounds");
        }

        static void Settle(Deadline map, Trial reference)
        {
            int width = map.reserved - map.start;
            // Independent scheduled command history, including the split at 24.
            reference.net.FanSpeed[0] = reference.tick<24 ? 1 : reference.tick<48 ? 0 : .5f;
            Check(map.start==reference.tick && map.command==reference.net.FanSpeed[0], "late fan sample");
            reference.Step(width,width);
            map.Finish();
            Check(!map.Pump() && !map.Clean, "gas still pending");
            map.gas.SetResult(true);
            Check(map.Pump() && !map.Pump(), "exactly one observation");
            SameState(map.worker,reference);
        }

        static void Timeline(bool overlap, bool delayed)
        {
            var map = new Deadline();
            var reference = new Trial();
            int held = 0;
            for (int tick=1; tick<=96; tick++)
            {
                float target = tick<=24 ? 1 : tick<=48 ? 0 : .5f;
                bool change = target != map.command;
                if (!map.Permit(tick,change,overlap))
                {
                    int before = map.produced;
                    if (!map.fence.Idle)
                    {
                        for (int i=0;i<5;i++) Check(!map.Pump() && !map.Clean, "stuck worker");
                        Settle(map,reference);
                        held++;
                    }
                    if (change && !map.Clean)
                    {
                        Check(map.Reserve(),"split before fan change");
                        Settle(map,reference);
                    }
                    Check(map.produced==before && map.Permit(tick,change,overlap),"producer advanced under hold");
                }
                map.Produce(tick,target,overlap);
                if (!map.fence.Idle && !delayed) Settle(map,reference);
            }
            if (!map.fence.Idle) Settle(map,reference);
            Check(map.Clean && map.committed==96 && map.spans.SequenceEqual(new[]{6,12,6,12,12,12,12,12,12})
                && map.completions==9 && map.drains==9 && map.notifications==9, "coverage");
            Console.WriteLine($"96 ticks overlap={overlap} delayed={delayed} holds={held} steps={map.worker.steps} Krylov={map.worker.krylov} spin={map.worker.net.RegressionFanSpin(0):R}");
        }

        static Deadline Started()
        {
            var m = new Deadline();
            for(int i=1;i<=6;i++) m.Produce(i,1,true);
            return m;
        }

        static void TwoMaps()
        {
            var a=Started();
            var b=Started();
            var maps=new[]{a,b};
            // Speed changes alter request frequency only. The global gate
            // asks all owners before any producer advances.
            a.Finish();
            a.gas.SetResult(true);
            Check(a.Pump() && !b.Pump(),"paused collection");
            foreach(int speed in new[]{60,360,180})
            {
                int end=speed==60 ? 10 : speed==360 ? 15 : 17;
                while(a.produced<end)
                {
                    int next=a.produced+1;
                    Check(maps.All(m=>m.Permit(next,false,true)),"safe overlap");
                    foreach(var m in maps) m.Produce(next,1,true);
                }
            }
            Check(!maps.All(m=>m.Permit(18,false,true)) && a.produced==b.produced,"slow map");
            Check(!a.Clean && !a.Reserve(),"partial save or unsupported split");
            b.gas.SetResult(true);
            Check(!b.Pump(),"gas first");
            b.Finish();
            Check(b.Pump() && maps.All(m=>m.Permit(18,false,true)), "resume");
            foreach(var m in maps)
            {
                m.Produce(18,1,true);
                Check(!m.Permit(19,true,true),"topology mutation while busy");
                m.Finish();
                m.gas.SetResult(true);
                Check(m.Pump() && m.Clean && m.Permit(19,true,true),"clean topology boundary");
            }
            SameState(a.worker,b.worker);
        }

        static void SaveDuringPause()
        {
            var m=Started();
            m.Produce(7,1,true);
            Check(!m.Clean && !m.Pump(),"premature save");
            m.Finish();
            m.gas.SetResult(true);
            Check(m.Pump() && !m.Clean && m.committed==6, "partial input still pending");
            // Paused, no more producer ticks. Test one exact tail before saving.
            Check(m.Reserve(true) && !m.Clean, "one tick save tail");
            m.Finish();
            m.gas.SetResult(true);
            Check(m.Pump() && m.Clean && m.committed==7 && m.notifications==2, "save boundary");
        }

        static void PartialInput()
        {
            var m=Started();
            var reference=new Trial();
            Settle(m,reference);
            m.Produce(7,1,true);
            // A request to stop at tick 8 cannot consume the uncommitted tick 7
            // under the tested 6/12 contract. Reject the request before mutation.
            Check(!m.Permit(8,true,true) && !m.Reserve() && !m.Clean && !m.Pump(), "partial mutation");
            Check(m.command==1 && m.committed==6 && m.produced==7, "unrepresented source");
            // Only a withdrawable request can take this path. A mandatory
            // world event would require a new policy before entering this mode.
            for(int t=8;t<=18;t++) m.Produce(t,1,true);
            Settle(m,reference);
            Check(m.Clean && m.committed==18,"withdrawn request");
        }

        // All possible strictly interior command positions in one 12-tick
        // interval. Bound the experiment to a single change after warm entry.
        static void SplitAt(int offset)
        {
            var m=Started();
            var reference=new Trial();
            Settle(m,reference);
            for(int tick=7;tick<=6+offset;tick++) m.Produce(tick,1,true);
            Check(!m.Permit(7+offset,true,true) && m.Reserve(true),"pre-event split");
            Settle(m,reference);
            Check(m.Clean && m.Permit(7+offset,true,true),"mutation boundary");
            for(int tick=7+offset;tick<=18;tick++) m.Produce(tick,0,true);
            Check(m.Reserve(true),"post-event split");
            reference.net.FanSpeed[0]=0;
            reference.Step(12-offset,12-offset);
            m.Finish();
            m.gas.SetResult(true);
            Check(m.Pump() && m.Clean && m.committed==18 && m.notifications==3 &&
                m.spans.SequenceEqual(new[]{6,offset,12-offset}), "split coverage");
            SameState(m.worker,reference);
            double spin=(1-Math.Exp(-(6+offset)/60d))*Math.Exp(-(12-offset)/60d);
            Check(Math.Abs(m.worker.net.RegressionFanSpin(0)-spin)<1e-7,"split spin");
            Console.WriteLine($"offset={offset} spin={spin:R} pressureBound={m.worker.pressureErrorBound:R}");
            if(offset==6)
            {
                // Distinguish deferring a player command from using the new
                // setting retroactively for the whole open interval.
                foreach(float target in new[]{0f,1f})
                {
                    var whole=new Trial();
                    whole.Step(6,6);
                    whole.net.FanSpeed[0]=target;
                    whole.Step(12,12);
                    double actual=whole.net.RegressionFanSpin(0);
                    double expected=target+(1-Math.Exp(-6/60d)-target)*Math.Exp(-12/60d);
                    Check(Math.Abs(actual-expected)<1e-7 && (target==0 ? actual<spin : actual>spin),
                        "command timing control");
                    Console.WriteLine($"whole target={target} spin={actual:R} split={spin:R}");
                }
            }
        }

        static void Fault(int site)
        {
            var m=Started();
            var error=new InvalidOperationException("injected");
            if(site==0) m.local.SetException(error);
            else m.Finish(site==1);
            if(site<2)
                Check(!m.Permit(7,false,true) && !m.Pump() && !m.Clean && !m.Failed,
                    "visible fault must hold while gas settles");
            if(site==4) m.generation++; // Simulate an external change despite the gate.
            if(site==2) m.gas.SetException(error);
            else m.gas.SetResult(true);
            try { m.Pump(site==3); }
            catch(InvalidOperationException ex)
            {
                Check(ReferenceEquals(ex,m.fence.Failure) && m.fence.Disposition(true)==
                    AffineCycleAdmission.Failure.ContainPartialCycle, "failure disposition");
            }
            Check(m.Failed && !m.Clean && !m.Permit(7,false,true) && !m.Reserve() && !m.Pump() &&
                m.committed==0 && m.notifications==0 && m.drains==(site==3 ? 1 : 0) &&
                m.worker.net.PendingGas.Count==((site==1 || site==2 || site==4) ? 1 : 0), "fault containment");
        }

        internal static void RunChecks()
        {
            Timeline(true,false);
            Timeline(true,true);
            Timeline(false,true);
            TwoMaps();
            PartialInput();
            SaveDuringPause();
            for(int i=1;i<12;i++) SplitAt(i);
            for(int i=0;i<5;i++) Fault(i);
            Console.WriteLine("PASS deadline, source spans, pause, save, two maps and five fault sites");
        }
    }
}
