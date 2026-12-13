using System;
using System.Linq;
using System.Text.Json;
using AtmosphereOverhaul.Simulation;

partial class BoundaryTransfer
{
    // Detached feasibility experiment for a removed grille. A requested take
    // did not debit the room. Only the undelivered give is owed to the port.
    sealed class Credit
    {
        public int Port {get;set;}
        public string Gas {get;set;}
        public double Owed {get;set;}

        public double Release(int port,string gas,bool open,int room)
        {
            if(!open || port!=Port || gas!=Gas || room<=0) return 0;
            double units=Math.Min(Math.Floor(Owed),room);
            Owed-=units;
            return units;
        }
    }

    void CheckSave(DuctNetwork a)
    {
        // Exercise the real Legacy capture and null-predecessor load, without
        // the XML layer. A fully collected graph still loses unrepresented data.
        Need(a.PendingGas.Count==0 && !a.Prepared,"save witness state");
        ductSaved=CaptureDuctCells(a);
        ductGrilleFlowSaved=a.Grilles.Select((g,i)=>(g.Id,Q:(float)a.GrilleQ[i]))
            .ToDictionary(x=>x.Id,x=>x.Q);
        var loaded=Line(reverse:true);
        TransferDuctState(null,loaded);
        Need(loaded.GrilleQ.SequenceEqual(a.GrilleQ.Reverse()) && Inventory(a)==Inventory(loaded) &&
            loaded.RegressionFanSpin(0)==0 && a.RegressionFanSpin(0)>0 &&
            loaded.GasGiveCarry.Count==0 && a.GasGiveCarry["tracer"][1]==.5 &&
            loaded.GasTakeCarry.Count==0 && a.GasTakeCarry["tracer"][0]==.25,
            "Legacy save field omissions");

        // One map, one recipient. Round-trip a detached record through a value
        // serializer only. No game save extension or automatic redirection.
        int port=a.Grilles[1].Port;
        var credit=new Credit { Port=port, Gas="tracer", Owed=a.GasGiveCarry["tracer"][1] };
        var bytes=JsonSerializer.SerializeToUtf8Bytes(credit);
        var restored=JsonSerializer.Deserialize<Credit>(bytes);
        Need(restored.Owed==.5 && restored.Release(port,"tracer",true,10)==0,
            "integer bridge cannot pay a fraction");
        restored.Owed+=.75;
        Need(restored.Release(port,"tracer",false,1)==0 && restored.Release(port,"tracer",true,0)==0 &&
            restored.Release(port+1,"tracer",true,1)==0 && restored.Release(port,"other",true,1)==0 &&
            restored.Owed==1.25,"blocked or unrelated destination");
        Need(restored.Release(port,"tracer",true,1)==1 && restored.Release(port,"tracer",true,1)==0 &&
            restored.Owed==.25 && credit.Owed==.5,"one payment per whole unit");
        Console.WriteLine("PASS Legacy save omissions, detached port credit 0.5 + 0.75 -> 1 paid, 0.25 pending");
    }
}
