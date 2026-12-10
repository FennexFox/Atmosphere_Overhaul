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
        private static void CheckpointEquality()
        {
            float pz=BitConverter.Int32BitsToSingle(0), nz=BitConverter.Int32BitsToSingle(unchecked((int)0x80000000));
            float nan1=BitConverter.Int32BitsToSingle(unchecked((int)0x7fc00001)), nan2=BitConverter.Int32BitsToSingle(unchecked((int)0x7fc00002));
            double dz=BitConverter.Int64BitsToDouble(0), dnz=BitConverter.Int64BitsToDouble(long.MinValue);
            double dnan1=BitConverter.Int64BitsToDouble(0x7ff8000000000001L), dnan2=BitConverter.Int64BitsToDouble(0x7ff8000000000002L);
            Check(DynamicStateCheckpoint.Equal<float>(null,null),"null equality");
            Check(!DynamicStateCheckpoint.Equal<float>(null,new float[0]),"null mismatch");
            Check(!DynamicStateCheckpoint.Equal(new float[0],new float[1]),"length mismatch");
            Check(DynamicStateCheckpoint.Equal(new float[0],new float[0]),"empty equality");
            float[] fs={pz,nz,nan1,nan2,float.PositiveInfinity,float.NegativeInfinity,1f,-2f};
            double[] ds={dz,dnz,dnan1,dnan2,double.PositiveInfinity,double.NegativeInfinity,1d,-2d};
            foreach(float x in fs)foreach(float y in fs)
                Check(DynamicStateCheckpoint.Equal(new[]{x},new[]{y})==(BitConverter.SingleToInt32Bits(x)==BitConverter.SingleToInt32Bits(y)),"float bit equality");
            foreach(double x in ds)foreach(double y in ds)
                Check(DynamicStateCheckpoint.Equal(new[]{x},new[]{y})==(BitConverter.DoubleToInt64Bits(x)==BitConverter.DoubleToInt64Bits(y)),"double bit equality");
            Check(DynamicStateCheckpoint.Equal(new[]{1,2},new[]{1,2})&&!DynamicStateCheckpoint.Equal(new[]{1,2},new[]{1,3}),"int equality");
            Check(DynamicStateCheckpoint.Equal(new[]{true,false},new[]{true,false})&&!DynamicStateCheckpoint.Equal(new[]{true},new[]{false}),"bool equality");
            Check(DynamicStateCheckpoint.Equal(new string[]{null,"a"},new string[]{null,"a"})&&!DynamicStateCheckpoint.Equal(new[]{"a"},new[]{"b"}),"reference equality semantics");
            var field=new float[62500];field[0]=nan1;field[field.Length-1]=nz;
            var original=field;var checkpoint=new DynamicStateCheckpoint();checkpoint.ArraySlot(()=>field,v=>field=v);
            Check(checkpoint.Matches(),"initial checkpoint");field[field.Length-1]=pz;
            Check(!checkpoint.Matches(),"signed zero mutation");checkpoint.Restore();
            Check(checkpoint.Matches()&&ReferenceEquals(field,original)&&BitConverter.SingleToInt32Bits(field[field.Length-1])==BitConverter.SingleToInt32Bits(nz),"restore bits");
            field=(float[])original.Clone();Check(!checkpoint.Matches(),"array identity mismatch");checkpoint.Restore();
            Check(ReferenceEquals(field,original)&&checkpoint.Matches(),"restore identity");
            var other=(float[])field.Clone();other[0]=nan2;Check(!DynamicStateCheckpoint.Equal(field,other),"early NaN payload mismatch");
            // Exercise unaligned lengths and first/middle/last mismatches,
            // including beyond the vector tail and the full R10 map length.
            foreach(int n in new[]{1,3,7,8,9,15,16,17,31,32,33,63,64,65,62500})
            {
                var fx=new float[n];var dx=new double[n];
                for(int i=0;i<n;i++){fx[i]=fs[i%fs.Length];dx[i]=ds[i%ds.Length];}
                var fy=(float[])fx.Clone();var dy=(double[])dx.Clone();
                Check(DynamicStateCheckpoint.Equal(fx,fy)&&DynamicStateCheckpoint.Equal(dx,dy),"multi-element bit equality");
                foreach(int i in new[]{0,n/2,n-1})
                {
                    int fb=BitConverter.SingleToInt32Bits(fy[i]);long db=BitConverter.DoubleToInt64Bits(dy[i]);
                    fy[i]=BitConverter.Int32BitsToSingle(fb^unchecked((int)0x80000000));
                    dy[i]=BitConverter.Int64BitsToDouble(db^long.MinValue);
                    Check(!DynamicStateCheckpoint.Equal(fx,fy)&&!DynamicStateCheckpoint.Equal(dx,dy),"multi-element bit mismatch");
                    fy[i]=fx[i];dy[i]=dx[i];
                }
            }
            Console.WriteLine("B07c checkpoint bitwise equality and restoration PASS");
        }
        private static bool PreviousValueEqual<T>(T[] a,T[] b)
        {
            var comparer=System.Collections.Generic.EqualityComparer<T>.Default;
            for(int i=0;i<a.Length;i++)if(!comparer.Equals(a[i],b[i]))return false;
            return true;
        }
        private static void CheckpointTopologyEquality()
        {
            Check(DynamicStateCheckpoint.Equal<int>(null,null)&&DynamicStateCheckpoint.Equal<bool>(null,null),"topology null equality");
            Check(!DynamicStateCheckpoint.Equal<int>(null,new int[0])&&!DynamicStateCheckpoint.Equal<bool>(new bool[0],null),"topology null mismatch");
            Check(!DynamicStateCheckpoint.Equal(new int[0],new int[1])&&!DynamicStateCheckpoint.Equal(new bool[0],new bool[1]),"topology length mismatch");
            Check(DynamicStateCheckpoint.Equal(new int[0],new int[0])&&DynamicStateCheckpoint.Equal(new bool[0],new bool[0]),"topology empty equality");
            foreach(int n in new[]{1,3,7,8,9,15,16,17,31,32,33,63,64,65,62500})
            {
                var ids=new int[n];var holes=new bool[n];
                for(int i=0;i<n;i++){ids[i]=i%3==0?int.MinValue:i%3==1?int.MaxValue:i;holes[i]=i%3==0;}
                var otherIds=(int[])ids.Clone();var otherHoles=(bool[])holes.Clone();
                Check(DynamicStateCheckpoint.Equal(ids,otherIds)&&DynamicStateCheckpoint.Equal(holes,otherHoles),"topology equal arrays");
                foreach(int i in new[]{0,n/2,n-1})
                {
                    otherIds[i]^=1;otherHoles[i]=!otherHoles[i];
                    Check(!DynamicStateCheckpoint.Equal(ids,otherIds)&&!DynamicStateCheckpoint.Equal(holes,otherHoles),"topology mutation");
                    otherIds[i]=ids[i];otherHoles[i]=holes[i];
                }
            }
            var cells=new int[62500];var hole=new bool[62500];
            var origCells=cells;var origHole=hole;
            var checkpoint=new DynamicStateCheckpoint();checkpoint.ArraySlot(()=>cells,v=>cells=v);checkpoint.ArraySlot(()=>hole,v=>hole=v);
            cells[31250]=42;Check(!checkpoint.Matches(),"enclosure mutation");checkpoint.Restore();
            hole[62499]=true;Check(!checkpoint.Matches(),"hole mutation");checkpoint.Restore();
            cells=(int[])cells.Clone();hole=(bool[])hole.Clone();Check(!checkpoint.Matches(),"topology identity mutation");checkpoint.Restore();
            Check(ReferenceEquals(cells,origCells)&&ReferenceEquals(hole,origHole)&&checkpoint.Matches()&&cells[31250]==0&&!hole[62499],"topology rollback");
            // Narrow equal-array screen, not a Native timing gate. Warm both paths.
            var c2=(int[])cells.Clone();var h2=(bool[])hole.Clone();
            Action oldCheck=()=>Check(PreviousValueEqual(cells,c2)&&PreviousValueEqual(hole,h2),"old comparison");
            Action newCheck=()=>Check(DynamicStateCheckpoint.Equal(cells,c2)&&DynamicStateCheckpoint.Equal(hole,h2),"new comparison");
            for(int i=0;i<64;i++){oldCheck();newCheck();}
            Func<Action,double> measure=check=>{
                var sw=System.Diagnostics.Stopwatch.StartNew();for(int i=0;i<166;i++)check();sw.Stop();return sw.Elapsed.TotalMilliseconds;
            };
            for(int i=0;i<3;i++)
            {
                double before,after;
                if(i%2==0){before=measure(oldCheck);after=measure(newCheck);}
                else{after=measure(newCheck);before=measure(oldCheck);}
                Console.WriteLine("B07c topology comparison 166 pairs old/new ms: "+before.ToString("F4",System.Globalization.CultureInfo.InvariantCulture)+" / "+after.ToString("F4",System.Globalization.CultureInfo.InvariantCulture));
            }
            Console.WriteLine("B07c checkpoint topology value equality and restoration PASS");
        }
        internal static void Run()
        {
            Action<LocalAtmosphereEngine>[] tests={e=>e.Normal(),e=>e.PrepareFailure(),e=>e.IdentityChange(),e=>e.ActiveAndRecord(),e=>e.FinishMismatch(),e=>e.LegacyNoop()};
            for(int i=0;i<tests.Length;i++){tests[i](new LocalAtmosphereEngine());Console.WriteLine("W"+(i+1).ToString("D2")+" PASS");}
            Console.WriteLine("6/6 B04b source-linked bridge cases passed");
            CheckpointEquality();
            CheckpointTopologyEquality();
        }
    }
}
internal static class Cases { public static void Main() { LocalAtmosphereEngine.Run(); } }
