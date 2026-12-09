using System;
using AtmosphereOverhaul.Simulation;

namespace AtmosphereOverhaul.Simulation
{
    // Only the types/fields used by the source-linked bridge are doubled.
    // Native PrepareStep, factorization, pressure transaction and transport are not executed.
    internal sealed class DuctNetwork
    {
        internal struct GrilleSpec { internal int Id, Port; }
        internal GrilleSpec[] Grilles = { new GrilleSpec { Id=1, Port=6 }, new GrilleSpec { Id=2, Port=7 } };
        internal int[] GrilleComponent = {0,0}, ComponentGrilles = {0,1}, ComponentGrilleCount = {2},
            ComponentGrilleStart = {0}, ComponentYOffset = {0};
        internal bool[] Open = {true,true};
        internal double[] Ys = {1,-1,-1,1}, F0s = {0,0};
        internal double PaPerUnit=1, FPerQ=1;
        internal bool Prepared, Recorded;
        internal bool GrilleIsOpen(int g) => Open[g];
    }
    public sealed partial class LocalAtmosphereEngine
    {
        private DuctNetwork Ducts;
        private bool DynamicGuardedRequested = true, airMoverConnectivityDirty;
        // B04 adapter request is a test double, not a second runtime dispatcher.
        private bool B04ActiveRequested, B05Requested, B06Requested;
        private int enclosureStamp=1, airMoverConnectivityStamp=1;
        private static void Check(bool ok, string label) { if (!ok) throw new Exception(label); }
        private static void Reject(Action a, string label)
        {
            try { a(); } catch (InvalidOperationException ex) { Check(ex.Message.Contains(label), ex.Message); return; }
            throw new Exception("unexpected success: " + label);
        }
        private bool Prepare(DuctNetwork n) => PrepareDynamicDucts(n, () => {
            Ducts=n; n.Prepared=true; n.Recorded=false; return true;
        });
        private void Record(DuctNetwork n) { RequireDynamicPreparation(n); n.Recorded=true; MarkDynamicRecorded(n); }
        private void Finish(DuctNetwork n) { Ducts=null; ConsumeDynamicFinish(n); n.Prepared=false; }
        private void Normal()
        {
            var n=new DuctNetwork(); Check(Prepare(n),"prepare"); Check(AcquireDynamicPreparation(n)==1,"first generation");
            RequireDynamicPreparation(n); Record(n); Finish(n);
            Check(Prepare(n),"repeat"); Check(AcquireDynamicPreparation(n)==2,"second generation"); Record(n); Finish(n);
            Reject(()=>ConsumeDynamicFinish(n),"without Record receipt");
        }
        private void PrepareFailure()
        {
            var n=new DuctNetwork(); Prepare(n);
            Check(!PrepareDynamicDucts(n,()=>{Ducts=null;return false;}),"failed prepare");
            Reject(()=>AcquireDynamicPreparation(n),"missing current solve lease");
            Reject(()=>PrepareDynamicDucts(n,()=>{throw new InvalidOperationException("injected prepare");}),"injected prepare");
            Check(Ducts==null,"failed publication engine reference");
            Prepare(n);Check(AcquireDynamicPreparation(n)==2,"failure consumed generation");AbandonDynamicPreparation();
        }
        private void IdentityChange()
        {
            var n=new DuctNetwork(); Prepare(n); AcquireDynamicPreparation(n);
            n.Grilles[0].Id=8; Reject(()=>RequireDynamicPreparation(n),"response changed"); n.Grilles[0].Id=1;
            n.Open[0]=false; Reject(()=>RequireDynamicPreparation(n),"response changed"); n.Open[0]=true;
            n.F0s[0]=.5; Reject(()=>RequireDynamicPreparation(n),"response changed"); n.F0s[0]=0;
            airMoverConnectivityStamp++; enclosureStamp++; Reject(()=>RequireDynamicPreparation(n),"response changed");
            AbandonDynamicPreparation(); Prepare(n); Check(AcquireDynamicPreparation(n)==2,"new air stamp");
            airMoverConnectivityDirty=true; Reject(()=>RequireDynamicPreparation(n),"stale air topology"); AbandonDynamicPreparation();
        }
        private void ActiveAndRecord()
        {
            var n=new DuctNetwork(); Prepare(n); AcquireDynamicPreparation(n); bool called=false;
            Reject(()=>PrepareDynamicDucts(new DuctNetwork(),()=>{called=true;return true;}),"active transaction");
            Check(!called,"prepare mutated before rejection");
            Reject(()=>MarkDynamicRecorded(n),"missing Native Record"); Record(n);
            Reject(()=>RequireDynamicPreparation(n),"invalid solve owner");
            Reject(()=>PrepareDynamicDucts(n,()=>{called=true;return true;}),"active transaction"); Check(!called,"record replacement");
            // Models the outer rejection/quarantine after Record; no Finish permitted.
            AbandonDynamicPreparation(); Reject(()=>ConsumeDynamicFinish(n),"without Record receipt");
            Prepare(n); AcquireDynamicPreparation(n); Record(n); Finish(n);
        }
        private void FinishMismatch()
        {
            var n=new DuctNetwork(); Prepare(n); AcquireDynamicPreparation(n); Record(n);
            var other=new DuctNetwork { Prepared=true, Recorded=true }; Ducts=null;
            Reject(()=>ConsumeDynamicFinish(other),"graph mismatch");
            Reject(()=>ConsumeDynamicFinish(n),"without Record receipt");
            Prepare(n); AcquireDynamicPreparation(n); Record(n); n.Ys[0]=2;
            Reject(()=>ConsumeDynamicFinish(n),"response changed");
            Check(dynamicPreparationLease==null,"rejected receipt retained");
        }
        private void LegacyNoop()
        {
            DynamicGuardedRequested=false; var n=new DuctNetwork(); ConsumeDynamicFinish(n); AbandonDynamicPreparation();
            Check(dynamicPreparation==null,"ordinary path allocated owner");
            B04ActiveRequested=true;
            Reject(()=>ConsumeDynamicFinish(n),"without Record receipt");
            Check(dynamicPreparation==null,"missing B04 receipt allocated owner");
            Check(Prepare(n),"B04 prepare"); Check(AcquireDynamicPreparation(n)==1,"B04 generation");
            Record(n); Finish(n);
            Reject(()=>ConsumeDynamicFinish(n),"without Record receipt");
            B04ActiveRequested=false;
            ConsumeDynamicFinish(n);
            B05Requested=true;
            Reject(()=>ConsumeDynamicFinish(n),"without Record receipt");
            Check(Prepare(n),"B05 prepare"); Check(AcquireDynamicPreparation(n)==2,"B05 generation");
            Record(n); Finish(n);
            Reject(()=>ConsumeDynamicFinish(n),"without Record receipt");
            B05Requested=false;
            B06Requested=true;
            Check(Prepare(n),"B06 prepare"); Check(AcquireDynamicPreparation(n)==3,"B06 generation");
            Record(n); Reject(()=>ConsumeDynamicFinish(n),"B06 projection must not Finish");
            AbandonDynamicPreparation(); B06Requested=false;
            ConsumeDynamicFinish(n);
        }
        internal static void Run()
        {
            Action<LocalAtmosphereEngine>[] tests={e=>e.Normal(),e=>e.PrepareFailure(),e=>e.IdentityChange(),e=>e.ActiveAndRecord(),e=>e.FinishMismatch(),e=>e.LegacyNoop()};
            for(int i=0;i<tests.Length;i++){tests[i](new LocalAtmosphereEngine());Console.WriteLine("W"+(i+1).ToString("D2")+" PASS");}
            Console.WriteLine("6/6 B04b source-linked bridge cases passed");
        }
    }
}
internal static class Cases { public static void Main() { LocalAtmosphereEngine.Run(); } }
