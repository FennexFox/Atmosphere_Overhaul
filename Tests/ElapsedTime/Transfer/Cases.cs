using System;
using System.Collections.Generic;
using System.Linq;
using AtmosphereOverhaul.Simulation;

partial class BoundaryTransfer
{
    // Stand in only for the map size and ambient sample used to fill new cells.
    sealed class Field { internal float[] Read = new float[55]; }
    // Instance fixture for the linked legacy donor sampler. The separate
    // Simulation.LocalAtmosphereEngine static pressure stub stays unchanged.
    sealed class LocalAtmosphereEngine
    {
        internal int Size => 55;
        internal int Width => 11;
        internal int Height => 5;
        internal float[] ObstacleMask = Enumerable.Repeat(1f,55).ToArray();
        internal Field Temperature = new Field(), Moisture = new Field(), Oxygen = new Field();
    }
    readonly LocalAtmosphereEngine engine = new LocalAtmosphereEngine();
    readonly (int x,int z) size = (11,5);
    BoundaryTransfer map => this;
    (int x,int z) Size => size;
    List<DuctCellSave> ductSaved;
    Dictionary<int,float> ductGrilleFlowSaved;

    static void Need(bool valid,string label)
    {
        if (!valid) throw new InvalidOperationException(label);
    }

    static DuctNetwork Line(bool split=false,bool reverse=false)
    {
        var cells = Enumerable.Range(24,7).Where(c=>!split || c!=25).ToArray();
        var ports = new[]{24,26,28,30};
        if (reverse) { Array.Reverse(cells); Array.Reverse(ports); }
        return new DuctNetwork(11,5,cells,
            ports.Select(c=>new DuctNetwork.GrilleSpec{Port=c,Duct=c,Floor=true,Id=c}).ToArray(),
            new[]{new DuctNetwork.FanSpec{Cell=27,DirX=1,Id=27}});
    }

    static double Inventory(DuctNetwork n)
    {
        return n.GasConc["tracer"].Zip(n.NodeAmount,(c,v)=>c*v).Sum();
    }

    // After collection, avoid migration entirely for identical ordered specs.
    // The caller must independently validate live object identity and map epoch.
    static bool SameLayout(DuctNetwork a,DuctNetwork b)
    {
        return a.Width==b.Width && a.Height==b.Height &&
            a.NodeCell.SequenceEqual(b.NodeCell) && a.NodeLayer.SequenceEqual(b.NodeLayer) &&
            a.Grilles.SequenceEqual(b.Grilles) && a.Fans.SequenceEqual(b.Fans) &&
            a.Skies.SequenceEqual(b.Skies);
    }

    void CheckLine()
    {
        var a=Line();
        a.FanSpeed[0]=1;
        a.GrilleRoomResistance=new double[4];
        var zero=new float[55];
        a.PrepareStep(zero,100000,Enumerable.Repeat(20f,55).ToArray(),zero,zero,
            engine.ObstacleMask,.4f,6,0.1);
        var flows=new double[4];
        a.EvaluateFlows(zero,flows,null);
        a.Record(flows,new double[4]);
        Need(a.Prepared && a.Recorded,"prepared control");
        a.FinishStep(100000);
        Need(a.FanSpin(0)>0,"fan control");
        // Exactly representable concentrations isolate transfer semantics from float rounding.
        a.GasConc["tracer"]=a.NodeCell.Select(cell=>(double)cell-23).ToArray();
        a.GasAmountRef=(double[])a.NodeAmount.Clone();
        a.GasTakeCarry["tracer"]=new[]{.25,0,0,0};
        a.GasGiveCarry["tracer"]=new[]{0,.5,0,0};
        for(int i=0;i<a.NodeCount;i++) a.NodeT[i]=a.NodeCell[i]+.125;
        for(int i=0;i<4;i++) a.GrilleQ[i]=i+.25;
        for(int i=0;i<a.ChainCount;i++) a.ChainQ[i]=i+.5;
        var unchanged=Line();
        var retained=SameLayout(a,unchanged) ? a : unchanged;
        Need(retained.FanSpin(0)>0 && retained.GasTakeCarry["tracer"][0]==.25 &&
            retained.GasGiveCarry["tracer"][1]==.5 && retained.GasAmountRef!=null,"reuse owner");
        var b=Line(reverse:true);
        Need(!SameLayout(a,b),"ordered component mapping changed");
        TransferDuctState(a,b);
        Need(b.ComponentCount==1 && Inventory(a)==Inventory(b),"reordered inventory");
        for(int i=0;i<b.NodeCount;i++)
            Need(b.NodeT[i]==a.NodeT[a.NodeOf(b.NodeCell[i])] &&
                b.GasConc["tracer"][i]==a.GasConc["tracer"][a.NodeOf(b.NodeCell[i])],"cell key");
        for(int i=0;i<4;i++) Need(b.GrilleQ[i]==a.GrilleQ[3-i],"grille ID");
        var before=new Dictionary<long,float>();
        var after=new Dictionary<long,float>();
        CaptureDuctFlows(a,before);
        CaptureDuctFlows(b,after);
        // Only the oriented edges emitted by CaptureDuctFlows are covered here.
        Need(before.Count==2 && before.Count==after.Count &&
            before.All(pair=>after[pair.Key]==pair.Value),"oriented chain flow");
        Need(b.FanSpin(0)==0 && b.GasTakeCarry.Count==0 &&
            b.GasGiveCarry.Count==0 && b.GasAmountRef==null,"Legacy reset witness");

        // A new grille at the same location must not inherit its predecessor's flow.
        var replaced=Line();
        replaced.Grilles[0].Id+=100;
        Need(!SameLayout(a,replaced),"component replacement");
        TransferDuctState(a,replaced);
        Need(replaced.GrilleQ[0]==0 && replaced.GrilleQ[1]==a.GrilleQ[1],"replaced grille");

        var c=Line(split:true);
        Need(!SameLayout(a,c),"changed volume");
        TransferDuctState(b,c);
        double removed=b.GasConc["tracer"][b.NodeOf(25)]*DuctNetwork.NodeVolume;
        Need(c.ComponentCount==2 && removed>0 && Inventory(c)==Inventory(b)-removed,"removed inventory");
        // A staged wall edit must sample the prospective geometry, without
        // changing the live engine used by the historical transfer.
        var prospective=new LocalAtmosphereEngine();
        prospective.ObstacleMask[25]=0f;
        Need(OpenSampleCell(25)==25 && OpenSampleCell(25,prospective)==26 &&
            engine.ObstacleMask[25]==1f,"prospective donor without live mask mutation");
        Console.WriteLine("PASS prospective donor geometry and unchanged live mask");
        engine.Temperature.Read[25]=17;
        var d=Line();
        TransferDuctState(c,d);
        Need(d.ComponentCount==1 && d.NodeT[d.NodeOf(25)]==17 && d.GasConc["tracer"][d.NodeOf(25)]==0
            && Inventory(d)==Inventory(c),"new cell initialization");
        Console.WriteLine($"tracer {Inventory(a)} reordered {Inventory(b)} split {Inventory(c)} rejoined {Inventory(d)}");
        Console.WriteLine($"fan {a.FanSpin(0):R} -> {b.FanSpin(0)}. Take/give carries and amount reference reset.");
        CheckSave(a);
        CheckMigration(a);
    }

    void CheckLayers()
    {
        // Two separate layers can share a map cell. Tagged saves survive reversed graph order.
        DuctNetwork Both() => new DuctNetwork(11,5,new[]{24,24},new DuctNetwork.GrilleSpec[0],
            new DuctNetwork.FanSpec[0],new[]{DuctNetwork.LayerCommon,DuctNetwork.LayerHidden});
        var a=Both();
        var b=Both();
        Need(a.NodeCount==2 && a.NodeOf(24,false)!=a.NodeOf(24,true),"layer control");
        a.GasConc["tracer"]=new[]{2d,6d};
        Need(SameLayout(a,b),"reuse two layers without transfer");
        // Detached remap for changed ordering. Require the full layer tag too.
        var reverse=new DuctNetwork(11,5,new[]{24,24},new DuctNetwork.GrilleSpec[0],
            new DuctNetwork.FanSpec[0],new[]{DuctNetwork.LayerHidden,DuctNetwork.LayerCommon});
        Need(!SameLayout(a,reverse),"changed layer ordering");
        // Two different physical states can produce identical ordered Legacy
        // rows. The first row cannot tell us which layer owned its gas.
        var swapped=new DuctNetwork(11,5,new[]{24,24},new DuctNetwork.GrilleSpec[0],
            new DuctNetwork.FanSpec[0],new[]{DuctNetwork.LayerHidden,DuctNetwork.LayerCommon});
        swapped.GasConc["tracer"]=new[]{2d,6d};
        var rows=CaptureDuctCells(a);
        var other=CaptureDuctCells(swapped);
#if RW17_SCRIBE
        rows=PersistCells(rows);
#endif
        ductSaved=rows.AsEnumerable().Reverse().ToList();
        var tagged=Both();
        TransferDuctState(null,tagged);
        Need(tagged.GasConc["tracer"].SequenceEqual(new[]{2d,6d}),"tagged rows ignore order");
        foreach(var r in rows.Concat(other)) r.layer=-1;
#if RW17_SCRIBE
        rows=PersistCells(rows);
#endif
        Need(a.GasConc["tracer"][a.NodeOf(24,false)]==2 &&
            swapped.GasConc["tracer"][swapped.NodeOf(24,false)]==6 &&
            rows.Count==2 && other.Count==2 && rows.Zip(other,(x,y)=>
                x.cell==y.cell && x.t==y.t && x.e==y.e && x.m==y.m && x.o==y.o &&
                x.qx==y.qx && x.qz==y.qz && x.gas.SequenceEqual(y.gas) &&
                x.gasConc.SequenceEqual(y.gasConc)).All(equal=>equal),"ambiguous historical layer owners");
        ductSaved=rows;
        var loaded=Both();
        TransferDuctState(null,loaded);
        Need(loaded.GasConc["tracer"].SequenceEqual(new[]{2d,6d}),"Legacy first common then hidden");
        ductSaved=other.AsEnumerable().Reverse().ToList();
        var reversedLoad=Both();
        TransferDuctState(null,reversedLoad);
        Need(reversedLoad.GasConc["tracer"].SequenceEqual(new[]{6d,2d}),"Legacy reversed rows preserve both samples");
        Console.WriteLine($"Legacy untagged layer records: same rows, opposite owners; inventory {Inventory(a)} -> {Inventory(loaded)} or {Inventory(reversedLoad)}");
        var migrated=a;
        Need(Migrate(ref migrated,reverse,true,out var reset) && reset.removed.Length==0 &&
            reset.added.Length==0,"layer identity");
        Need(Inventory(migrated)==4 && migrated.GasConc["tracer"].SequenceEqual(new[]{6d,2d}),
            "layer-aware tracer remap");
        var device=new DuctNetwork(11,5,new[]{24,24},new DuctNetwork.GrilleSpec[0],
            new DuctNetwork.FanSpec[0],new[]{DuctNetwork.LayerDevice,DuctNetwork.LayerHidden});
        Need(Migrate(ref migrated,device,true,out reset) && reset.removed.Single()==1 &&
            reset.added.Single()==0 && migrated.GasConc["tracer"].SequenceEqual(new[]{0d,6d}),
            "new device volume at existing cell");
        TransferDuctState(a,b);
        Need(b.GasConc["tracer"].SequenceEqual(new[]{2d,6d}),"live layer transfer");
        DuctNetwork Parallel(bool reverseOrder) {
            var grid=reverseOrder?new byte[]{1,3,1,0,2,0}:new byte[]{0,2,0,1,3,1};
            return new DuctNetwork(11,5,new[]{24,25,26,24,25,26},Array.Empty<DuctNetwork.GrilleSpec>(),
                new[]{new DuctNetwork.FanSpec{Id=1,Cell=25,DirX=1},
                    new DuctNetwork.FanSpec{Id=2,Cell=25,DirX=1,Hidden=true}},grid);
        }
        var line=Parallel(false);
        line.ChainQ[0]=1.5; line.ChainQ[1]=-2.75;
        var saved=CaptureDuctCells(line);
#if RW17_SCRIBE
        saved=PersistCells(saved);
#endif
        var expected=new Dictionary<long,float>();
        CaptureDuctFlows(line,expected);
        Need(expected.Count==4,"parallel edges");
        foreach(bool live in new[]{true,false}) {
            var target=Parallel(true);
            if(!live) ductSaved=saved.AsEnumerable().Reverse().ToList();
            TransferDuctState(live?line:null,target);
            var restored=new Dictionary<long,float>();
            CaptureDuctFlows(target,restored);
            Need(expected.All(e=>restored[e.Key]==e.Value),"parallel flow identity");
        }
        foreach(var r in saved) { r.layer=-1; r.qx=7; }
#if RW17_SCRIBE
        saved=PersistCells(saved);
#endif
        ductSaved=saved;
        var legacy=Parallel(true);
        TransferDuctState(null,legacy);
        Need(legacy.ChainQ.All(q=>q==0),"ambiguous parallel Legacy edges reset");
        var hiddenLine=new DuctNetwork(11,5,new[]{24,25,26},Array.Empty<DuctNetwork.GrilleSpec>(),
            new[]{new DuctNetwork.FanSpec{Id=2,Cell=25,DirX=1,Hidden=true}},new byte[]{1,3,1});
        ductSaved=saved.Take(3).ToList();
        TransferDuctState(null,hiddenLine);
        Need(Math.Abs(hiddenLine.ChainQ.Single())==7,"unique Legacy hidden edge retained");
        DuctNetwork Device(bool hidden) => new DuctNetwork(11,5,new[]{24},
            new[]{new DuctNetwork.GrilleSpec{Id=9,Port=24,Duct=24,Floor=true,Hidden=hidden}},
            Array.Empty<DuctNetwork.FanSpec>(),new[]{hidden?DuctNetwork.LayerDeviceHidden:DuctNetwork.LayerDevice});
        var plainDevice=Device(false);
        plainDevice.GasConc["tracer"]=new[]{8d};
        var switched=Device(true);
        TransferDuctState(plainDevice,switched);
        Need(Inventory(switched)==4,"Legacy single-owner device carries its contents on grid switch");
        // A save before the dirty graph is rebuilt contains the previous grid.
        // Only the same device can carry its contents across the change.
        foreach(bool fan in new[]{false,true})
        foreach(bool overlap in new[]{false,true})
        foreach(bool hidden in new[]{false,true})
        foreach(bool reload in new[]{false,true})
        {
            DuctNetwork Layout(bool h,int id=9) => new DuctNetwork(11,5,
                overlap ? new[]{24,24,24} : new[]{24},
                fan ? Array.Empty<DuctNetwork.GrilleSpec>() : new[]{new DuctNetwork.GrilleSpec{Id=id,Port=24,Duct=24,Floor=true,Hidden=h}},
                fan ? new[]{new DuctNetwork.FanSpec{Id=id,Cell=24,DirX=1,Hidden=h}} : Array.Empty<DuctNetwork.FanSpec>(),
                overlap ? new byte[]{0,1,(byte)(h?3:2)} : new byte[]{(byte)(h?3:2)});
            var source=Layout(hidden);
            int from=source.NodeOf(24,hidden);
            source.NodeT[from]=31; source.NodeVapor[from]=7; source.NodeMist[from]=3; source.NodeOxygen[from]=42;
            source.GasConc["tracer"]=Enumerable.Repeat(6d,source.NodeCount).ToArray();
            source.GasConc["tracer"][from]=2;
            if(!fan) source.GrilleQ[0]=5;
            var target=Layout(!hidden);
            if(reload)
            {
                ductSaved=CaptureDuctCells(source).AsEnumerable().Reverse().ToList();
#if RW17_SCRIBE
                ductSaved=PersistCells(ductSaved);
#endif
                ductGrilleFlowSaved=new Dictionary<int,float>{{9,5}};
            }
            TransferDuctState(reload?null:source,target);
            int to=target.NodeOf(24,!hidden);
            Need(target.GasConc.TryGetValue("tracer",out var gas) && gas[to]==2 && gas.Sum()==2 &&
                target.NodeT[to]==31 && target.NodeVapor[to]==7 && target.NodeMist[to]==3 && target.NodeOxygen[to]==42 &&
                (fan || target.GrilleQ[0]==0), $"Legacy switch fan={fan} overlap={overlap} hidden={hidden} reload={reload}");
        }
        ductSaved=CaptureDuctCells(plainDevice);
        ductSaved[0].deviceId=0;
        var noOwner=Device(true);
        TransferDuctState(null,noOwner);
        Need(!noOwner.GasConc.ContainsKey("tracer"),"old tagged rows cannot prove a grid switch");
        ductSaved=CaptureDuctCells(plainDevice);
        var otherGrid=Device(true);
        otherGrid.Grilles[0].Id=10;
        TransferDuctState(null,otherGrid);
        Need(!otherGrid.GasConc.ContainsKey("tracer"),"tagged save cannot give contents to a replacement on another grid");
        Console.WriteLine($"two-layer tracer {Inventory(a)} -> {Inventory(b)}");
    }

    static void Main()
    {
        var check=new BoundaryTransfer();
        check.CheckLine();
        check.CheckLayers();
        check.CheckBoundedHistory();
        CheckBoundedQueue();
        SplitCases.Run();
        new Mask().Run();
    }
}
