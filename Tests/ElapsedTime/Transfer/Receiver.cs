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
        readonly (int x,int z) Size=(11,5);
        double[] ductSrc=new double[2],ductOut=new double[2],ductAcc=new double[3];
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
            new AtmosphereGasState { Def=new AtmosphereGasDef{ defName="test",storageMode=AtmosphereGasStorageMode.ManagedScalar } }
        };
        DuctDeliveries ledger=new DuctDeliveries(7,11,5);
        const int Cell=26;
        double Pay(int k)
        {
            var state=gases[k];
            return ledger.Pay(7,Cell,state.Def.defName,true,k==0,state.Def.maxDensity,
                ()=>ReadGasDensity(state,Cell),v=>WriteGasDensity(state,Cell,v));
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
        internal void Test()
        {
            new Receiver().DrainAndRemove();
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
        public bool B09TracerArmed => false;
        public bool B09TracerSeedPending => false;
        public bool B09TracerRepeat => false;
        public void B09TracerSeedOnce(object step) => throw new NotSupportedException();
        public void B09TracerReceipt(params object[] args) => throw new NotSupportedException();
        public void B07bAuditGas(params object[] args) => throw new NotSupportedException();
    }
}
