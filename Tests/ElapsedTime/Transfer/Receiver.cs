using System;
using System.IO;
using System.Collections.Generic;
using Verse;
using AtmosphereOverhaul.Simulation;

partial class BoundaryTransfer
{
    // Actual AO density accessors and managed save method are injected by run.py.
    // Stand in for the game's packed grid, dirty notification and gas definitions.
    sealed partial class Receiver
    {
        enum GasType { BlindSmoke,ToxGas,RotStink,DeadlifeDust }
        enum AtmosphereGasStorageMode { VanillaGasGridBridge,ManagedScalar }
        sealed class AtmosphereGasDef
        {
            internal string defName;
            internal float maxDensity=255;
            internal AtmosphereGasStorageMode storageMode;
            internal GasType backingVanillaGasType=GasType.ToxGas;
        }
        sealed class AtmosphereGasState
        {
            internal AtmosphereGasDef Def=new AtmosphereGasDef();
            internal float[] Density=new float[55];
        }
        static class Mathf
        {
            public static float Min(float x,float y) => Math.Min(x,y);
            public static int Min(int x,int y) => Math.Min(x,y);
            public static int RoundToInt(float x) => (int)Math.Round(x);
            public static float Clamp(float x,float lo,float hi) => Math.Clamp(x,lo,hi);
        }
        DuctNetwork Ducts;
        object scheduledGasTask;
        readonly List<DuctGasStep> ductStepsScratch=new List<DuctGasStep>();
        readonly (int x,int z) Size=(11,5);
        double[] ductSrc=new double[3],ductOut=new double[3],ductAcc=new double[3];
        double[][] ductField=new double[1][],ductSrcField=new double[1][],ductOutField=new double[1][];
        int ManagedRevision,dirty;
        void DirtyGasCell(int i) { dirty++; }
        void EnsureInitialized(int n) { Need(n==55,"grid size"); }
        void ExposeAirMoverGasTransfers() {}
        Receiver map=>this;
        Receiver gasGrid=>this;
        Receiver cellIndices=>this;
        int NumGridCells=>55;
        uint[] packed=new uint[55];
        uint GetDirect(int i) => packed[i];
        void SetDirect(int i,byte a,byte b,byte c,byte d) { packed[i]=(uint)(a | b<<8 | c<<16 | d<<24); }
        readonly List<AtmosphereGasState> gases=new List<AtmosphereGasState>{
            new AtmosphereGasState { Def=new AtmosphereGasDef{ defName="toxic" } },
            new AtmosphereGasState { Def=new AtmosphereGasDef{ defName="test",storageMode=AtmosphereGasStorageMode.ManagedScalar } },
            new AtmosphereGasState { Def=new AtmosphereGasDef{ defName=SmokeSpecies,backingVanillaGasType=GasType.BlindSmoke } }
        };
        DuctDeliveries ledger=new DuctDeliveries(7,11,5);
        const int Cell=26, Smoke=2;
        const string SmokeSpecies="AO_BlindSmoke";
        const double R07Carry=4.504956842734019;
        const uint FullSmokeWord=0xa0b0c0ffu, FreeSmokeWord=0xa0b0c0fau, FourPaidSmokeWord=0xa0b0c0feu;
        double Pay(int k,bool open=true,int owner=7,int cell=Cell)
        {
            var state=gases[k];
            bool bridge=state.Def.storageMode==AtmosphereGasStorageMode.VanillaGasGridBridge;
            return ledger.Pay(owner,cell,state.Def.defName,open,bridge,state.Def.maxDensity,
                ()=>ReadGasDensity(state,cell),v=>WriteGasDensity(state,cell,v));
        }
        void SaveFields()
        {
            ExposeData();
            // The packed word uses a test-specific field instead of a full game GasGrid.
            Scribe_Values.Look(ref packed[Cell],"testPacked");
            string text=Scribe.mode==LoadSaveMode.Saving ? ledger.Capture() : null;
            Scribe_Values.Look(ref text,"aoDuctDelivery");
            if(Scribe.mode==LoadSaveMode.LoadingVars) ledger=DuctDeliveries.Restore(7,11,5,text);
        }
        Receiver Reload()
        {
            var next=new Receiver();
            string file=Path.GetFullPath(Guid.NewGuid().ToString("N")+".xml");
            try
            {
                SafeSaver.Save(file,"map",SaveFields);
                Scribe.loader.InitLoading(file);
                next.SaveFields();
                return next;
            }
            finally { Scribe.ForceStop(); File.Delete(file); }
        }
        void DrainAndRemove()
        {
            var net=new DuctNetwork(11,5,new[]{24,25,26},new[]{
                new DuctNetwork.GrilleSpec{Id=10,Duct=24,Port=24,Floor=true},
                new DuctNetwork.GrilleSpec{Id=11,Duct=26,Port=26,Floor=true}},
                new DuctNetwork.FanSpec[0]);
            Need(net.GrilleKey[0]==net.GrilleKey[1] && net.GrilleKey[0]>=0,"common key");
            var step=new DuctGasStep { GrilleQ=new[]{.625,-.625}, ChainQ=new double[net.ChainCount],
                Amount=net.NodeAmount, PortAbs=new[]{DuctNetwork.Pstd,DuctNetwork.Pstd}, Dt=.2, Substeps=1 };
            packed[24]=100u<<8;
            packed[Cell]=255u<<8;
            MoveDuctGas(net,gases[0],step);
            double due=net.GasGiveCarry["toxic"][1];
            Need(ReadGasDensity(gases[0],24)==98 && net.GasTakeCarry["toxic"][0]==.5 &&
                due>1.99 && due<2 && ReadGasDensity(gases[0],Cell)==255,"real saturated transfer");
            Need(ledger.Collect(7,net,true) && ledger.Due(Cell,"toxic")==due,"saturated handoff");
            net=null;
            var loaded=Reload();
            Need(loaded.Pay(0)==0,"still full");
            loaded.WriteGasDensity(loaded.gases[0],Cell,250);
            Need(loaded.Pay(0)==1 && loaded.Pay(0)==0,"only one whole unit");
            var again=loaded.Reload();
            Need(again.ReadGasDensity(again.gases[0],Cell)==251 &&
                again.ledger.Due(Cell,"toxic")==due-1 && again.Pay(0)==0,"debited remainder");
            Console.WriteLine($"PASS MoveDuctGas take 2, request 0.5, due {due:R}, paid 1 after removal");
        }

        static DuctNetwork SmokeGraph(int receiverId=12)
        {
            return new DuctNetwork(11,5,new[]{24,25,Cell},new[]{
                new DuctNetwork.GrilleSpec{Id=10,Duct=24,Port=24,Floor=true},
                new DuctNetwork.GrilleSpec{Id=11,Duct=25,Port=25,Floor=true},
                new DuctNetwork.GrilleSpec{Id=receiverId,Duct=Cell,Port=Cell,Floor=true}},
                new DuctNetwork.FanSpec[0]);
        }

        static DuctGasStep SmokeStep(DuctNetwork net,double otherReceiverQ,double originalReceiverQ)
        {
            return new DuctGasStep { GrilleQ=new[]{.625,otherReceiverQ,originalReceiverQ},
                ChainQ=new double[net.ChainCount], Amount=net.NodeAmount,
                PortAbs=new[]{DuctNetwork.Pstd,DuctNetwork.Pstd,DuctNetwork.Pstd}, Dt=.2, Substeps=1 };
        }

        void EditedReceiver()
        {
            var net=Ducts=SmokeGraph();
            var cycle=new BoundedDuctCycle(net);
            var step=SmokeStep(net,0,-.625);
            net.Recorded=true;
            net.LastDt=step.Dt;
            net.FPerQ=2;
            for(int i=0;i<net.GrilleQ.Length;i++)
            {
                net.GrilleQ[i]=step.GrilleQ[i];
                net.FRecorded[i]=step.GrilleQ[i]*net.FPerQ;
            }
            step.Amount=(double[])net.NodeAmount.Clone();
            WriteGasDensity(gases[Smoke],24,100);
            packed[Cell]=FreeSmokeWord;
            cycle.Enqueue(net,step);
            // A later closed command must not undo this published transfer.
            net.GrilleOpening[2]=0;
            cycle.RequireQueued(net,Ducts,true);
            ApplyPendingDuctGas();
            cycle.Complete(net,Ducts);
            double remaining=net.GasGiveCarry[SmokeSpecies][2];
            Need(ReadGasDensity(gases[Smoke],24)==98 && packed[Cell]==FreeSmokeWord+1 &&
                remaining>0 && remaining<1 && net.GasAmountRef==step.Amount,"old command gas receipt");
            ApplyPendingDuctGas();
            Need(ReadGasDensity(gases[Smoke],24)==98 && packed[Cell]==FreeSmokeWord+1 &&
                remaining==net.GasGiveCarry[SmokeSpecies][2] && net.PendingGas.Count==0,"duplicate old command");
            Console.WriteLine($"PASS original cell after later closure, paid once, retained {remaining:R}");
        }

        void NativeR07Carry()
        {
            var net=SmokeGraph();
            net.GasGiveCarry[SmokeSpecies]=new[]{0d,0,R07Carry};
            packed[Cell]=FreeSmokeWord;
            Need(net.PendingGas.Count==0 && ledger.Due(Cell,SmokeSpecies)==0 && dirty==0,
                "unserved original carry awaiting a gas action");

            var step=SmokeStep(net,-.625,0);
            MoveDuctGas(net,gases[Smoke],step);
            Need(net.PendingGas.Count==0 && !net.GasConc.ContainsKey(SmokeSpecies)
                && net.GasTakeCarry[SmokeSpecies][0]==0 && ductSrc[0]==0 && ductOut[2]==0
                && packed[Cell]==FreeSmokeWord && net.GasGiveCarry[SmokeSpecies][2]==R07Carry && dirty==0,
                "native idle species does not service the give carry");

            WriteGasDensity(gases[Smoke],24,100);
            MoveDuctGas(net,gases[Smoke],step);
            Need(step.GrilleQ[2]==0 && ductOut[2]==0 && ReadGasDensity(gases[Smoke],24)==98
                && ReadGasDensity(gases[Smoke],25)==1 && ductOut[1]>0
                && packed[Cell]==FourPaidSmokeWord && net.GasGiveCarry[SmokeSpecies][2]==R07Carry-4,
                "native active sister transfer can pay existing carry at zero receiver flow");
            Console.WriteLine("PASS R07 native idle carry and active sister payment at zero receiver flow");
        }

        void PayIdleCarry()
        {
            var net=Ducts=SmokeGraph();
            var mask=new float[55];
            var smoke=net.GasGiveCarry[SmokeSpecies]=new[]{0d,0,R07Carry};
            var scalar=net.GasGiveCarry["test"]=new[]{0d,0,.03125};
            packed[Cell]=FreeSmokeWord;
            mask[Cell]=1;
            void Reject(DuctNetwork graph)
            {
                bool rejected=false;
                try { RepaySettledGives(graph,mask); }
                catch(InvalidOperationException) { rejected=true; }
                Need(rejected && dirty==0 && ManagedRevision==0 && smoke[2]==R07Carry &&
                    scalar[2]==.03125 && packed[Cell]==FreeSmokeWord,"unsettled idle payment");
            }
            Reject(SmokeGraph());
            smoke[0]=double.NaN;
            Reject(net);
            smoke[0]=0;
            Need(DuctDeliveries.PaymentTarget(2,250,true,float.PositiveInfinity)==250,"invalid bridge cap");
            scheduledGasTask=new object();
            Reject(net);
            scheduledGasTask=null;
            net.PendingGas.Add(new DuctGasStep());
            Reject(net);
            net.PendingGas.Clear();
            net.Prepared=true;
            Reject(net);
            net.Prepared=false;
            mask[Cell]=0;
            RepaySettledGives(net,mask);
            Need(dirty==0 && ManagedRevision==0 && smoke[2]==R07Carry && scalar[2]==.03125,"blocked air cell");
            mask[Cell]=1;
            net.GrilleOpening[2]=0;
            packed[Cell]=FullSmokeWord;
            RepaySettledGives(net,mask);
            Need(dirty==0 && smoke[2]==R07Carry && ManagedRevision==1 &&
                gases[1].Density[Cell]==.03125f && scalar[2]==0,"saturated and managed receivers");
            packed[Cell]=FreeSmokeWord;
            RepaySettledGives(net,mask);
            RepaySettledGives(net,mask);
            Need(packed[Cell]==FourPaidSmokeWord && dirty==1 && ManagedRevision==1 &&
                smoke[2]==R07Carry-4 && net.GasTakeCarry.Count==0 && net.GasConc.Count==0,"one idle payment");
            Need(ledger.Collect(7,net,true),"idle remainder handoff");
            var loaded=Reload();
            Need(loaded.Pay(Smoke)==0 && loaded.packed[Cell]==FourPaidSmokeWord &&
                loaded.ledger.Due(Cell,SmokeSpecies)==R07Carry-4 && loaded.gases[1].Density[Cell]==.03125,
                "idle receipt persisted without replay");
            Console.WriteLine("PASS idle payment, saturated, blocked, closed, busy, repeat and Scribe");
        }

        void RetireR07Carry()
        {
            var old=SmokeGraph();
            old.GasGiveCarry[SmokeSpecies]=new[]{0d,0,R07Carry};
            packed[Cell]=FullSmokeWord;
            Need(!ledger.Collect(7,old,false) && !ledger.Collect(8,old,true)
                && ledger.Due(Cell,SmokeSpecies)==0 && old.GasGiveCarry[SmokeSpecies][2]==R07Carry,
                "unsettled or wrong-map collection leaves original ownership");
            old.PendingGas.Add(new DuctGasStep());
            Need(!ledger.Collect(7,old,true) && old.GasGiveCarry[SmokeSpecies][2]==R07Carry,
                "a queued batch still owns its carry");
            old.PendingGas.Clear();
            Need(ledger.Collect(7,old,true) && old.GasGiveCarry.Count==0
                && ledger.Collect(7,old,true) && ledger.Due(Cell,SmokeSpecies)==R07Carry,
                "settled give moves to the original cell once");

            var loaded=Reload();
            Need(loaded.Pay(Smoke)==0 && loaded.packed[Cell]==FullSmokeWord && loaded.dirty==0
                && loaded.ledger.Due(Cell,SmokeSpecies)==R07Carry,"full receiver retains the carry after reload");
            loaded.WriteGasDensity(loaded.gases[Smoke],Cell,250);
            int dirtyAfterOpening=loaded.dirty;
            Need(loaded.Pay(Smoke,open:false)==0 && loaded.Pay(Smoke,owner:8)==0 && loaded.Pay(Smoke,cell:25)==0
                && loaded.packed[Cell]==FreeSmokeWord && loaded.dirty==dirtyAfterOpening
                && loaded.ledger.Due(Cell,SmokeSpecies)==R07Carry,"blocked, wrong-map and wrong-cell refusal");
            Need(loaded.Pay(Smoke)==4 && loaded.packed[Cell]==FourPaidSmokeWord
                && loaded.dirty==dirtyAfterOpening+1 && loaded.Pay(Smoke)==0 && loaded.dirty==dirtyAfterOpening+1
                && loaded.ledger.Due(Cell,SmokeSpecies)==R07Carry-4,"one exact four-unit bridge payment");

            var again=loaded.Reload();
            Need(again.packed[Cell]==FourPaidSmokeWord && again.ledger.Due(Cell,SmokeSpecies)==R07Carry-4
                && again.Pay(Smoke)==0 && again.dirty==0,"fractional residue cannot replay after reload");
            var replacement=SmokeGraph(receiverId:22);
            again.WriteGasDensity(again.gases[Smoke],24,100);
            again.MoveDuctGas(replacement,again.gases[Smoke],SmokeStep(replacement,-.46875,-.15625));
            double future=replacement.GasGiveCarry[SmokeSpecies][2];
            Need(future>.49 && future<.5 && again.packed[Cell]==FourPaidSmokeWord
                && again.ledger.Collect(7,replacement,true) && replacement.GasGiveCarry.Count==0
                && again.ledger.Due(Cell,SmokeSpecies)==R07Carry-4+future,
                "native fractional offer merges at the original cell across device IDs");
            double residue=again.ledger.Due(Cell,SmokeSpecies)-1;
            Need(again.Pay(Smoke)==1 && again.packed[Cell]==FullSmokeWord && residue>0
                && again.ledger.Due(Cell,SmokeSpecies)==residue,"accumulated fraction pays one unit");

            // A later simulated offer completes the final unit. The unrelated
            // sister carry from the native step remains in the map ledger.
            var final=SmokeGraph(receiverId:32);
            final.GasGiveCarry[SmokeSpecies]=new[]{0d,0,1-residue};
            Need(again.ledger.Collect(7,final,true) && again.ledger.Due(Cell,SmokeSpecies)==1,
                "future offers complete exactly one remaining unit");
            again.WriteGasDensity(again.gases[Smoke],Cell,254);
            Need(again.Pay(Smoke)==1 && again.ledger.Due(Cell,SmokeSpecies)==0
                && again.ledger.Due(25,SmokeSpecies)>0 && again.packed[Cell]==FullSmokeWord,
                "original cell retired independently of sister debt");
            var retired=again.Reload();
            Need(retired.Pay(Smoke)==0 && retired.dirty==0 && retired.ledger.Due(Cell,SmokeSpecies)==0
                && retired.ledger.Due(25,SmokeSpecies)>0 && retired.packed[Cell]==FullSmokeWord,
                "retired original debt remains absent after reload");
            Console.WriteLine($"PASS R07 detached original-cell delivery: paid 4, retained {R07Carry-4:R}, then accumulated and retired");
        }

        internal void Test()
        {
            new Receiver().DrainAndRemove();
            new Receiver().EditedReceiver();
            new Receiver().NativeR07Carry();
            new Receiver().PayIdleCarry();
            new Receiver().RetireR07Carry();
            // Existing reload precision is a separate baseline from changing
            // a live trajectory merely by requesting a save.
            float[] pressure={0,50,200};
            var encoded=AtmosphereOverhaul.RimWorld.AtmosphereScribeUtility.EncodeInt16(
                pressure,-303975,303975);
            AtmosphereOverhaul.RimWorld.AtmosphereScribeUtility.DecodeInt16(
                encoded,pressure,-303975,303975);
            Console.WriteLine("Legacy pressure round trip for 0,50,200 Pa: "+string.Join(",",pressure));
            var g=Line();
            g.GasGiveCarry["toxic"]=new[]{0d,1.75,0,0};
            g.GasGiveCarry["test"]=new[]{0d,.03125,0,0};
            packed[Cell]=0xa0b0fe07;
            Need(ledger.Collect(7,g,true),"map ownership");
            var a=Reload();
            Need(a.Pay(0)==1 && a.packed[Cell]==0xa0b0ff07 && a.dirty==1,"packed channel");
            Need(a.Pay(1)==.03125 && a.ManagedRevision==1,"managed write");
            var b=a.Reload();
            Need(b.ledger.Due(Cell,"toxic")==.75 && b.packed[Cell]==0xa0b0ff07 &&
                b.gases[1].Density[Cell]==.03125 && b.Pay(0)==0 && b.Pay(1)==0,"saved destination");
            Console.WriteLine("PASS AO packed accessors, sibling bytes, managed gas Scribe and ledger reload");
        }
    }

    static void OldMap()
    {
        if(!File.Exists("legacy.xml")) return;
        string text="sentinel";
        try
        {
            Scribe.loader.InitLoading(Path.GetFullPath("legacy.xml"));
            Scribe_Values.Look(ref text,"aoDuctDelivery");
            Need(text==null && DuctDeliveries.Restore(0,250,250,text).Capture()=="1:0:250:250:0",
                "legacy map must begin empty");
            Console.WriteLine("PASS existing B v4 component through Scribe LoadingVars");
        }
        finally { Scribe.ForceStop(); }
    }
}

// No live diagnostic owner in this probe.
namespace AtmosphereOverhaul.RimWorld
{
    sealed class AtmosphereMapComponent
    {
        public static AtmosphereMapComponent B07bGasAuditOwner(object manager) => null;
        public static AtmosphereMapComponent B10DeliveryOwner(object manager) => null;
        internal static class BoundedDelivery { internal const string Species="AO_BlindSmoke"; }
        public void BeginDrain(params object[] args) => throw new NotSupportedException();
        public void EndDrain(params object[] args) => throw new NotSupportedException();
        public void BeginTracer(object net,object step,bool bridge,float cap,double[] takes,double[] gives,
            Func<int,float> read,Action<int,float> write) => throw new NotSupportedException();
        public void BeginGives(params object[] args) => throw new NotSupportedException();
        public void RecordTake(params object[] args) => throw new NotSupportedException();
        public void RecordGive(params object[] args) => throw new NotSupportedException();
        public void FinishTracer(params object[] args) => throw new NotSupportedException();
        public void B07bAuditDrain(params object[] args) => throw new NotSupportedException();
        public bool B09TracerArmed => false;
        public bool B09TracerSeedPending => false;
        public bool B09TracerRepeat => false;
        public void B09TracerSeedOnce(object step) => throw new NotSupportedException();
        public void B09TracerReceipt(params object[] args) => throw new NotSupportedException();
        public void B07bAuditGas(params object[] args) => throw new NotSupportedException();
    }
}
