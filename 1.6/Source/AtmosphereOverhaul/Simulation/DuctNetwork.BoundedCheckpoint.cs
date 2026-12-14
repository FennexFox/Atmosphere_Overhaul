#if AO_B10_BOUNDED
using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Security.Cryptography;
using System.Text;

namespace AtmosphereOverhaul.Simulation
{
    public sealed partial class DuctNetwork
    {
        // Isolated settled-graph prototype. Original-cell deliveries have
        // their own map owner. Never serialize a second copy on the graph.
        private const int HistoryMaxBytes=1024*1024;
        private const int HistoryMaxSpecies=64;
        private const int HistoryVersion=1;
        private static readonly Encoding HistoryText=new UTF8Encoding(false,true);

        private static void HistoryNeed(bool ok,string reason)
        {
            if(!ok) throw new InvalidOperationException("Duct checkpoint: "+reason);
        }

        private void HistoryDomain(int mapId,int tick,bool settled,bool previewGives=false)
        {
            // The ordinary checkpoint remains a settled connected graph. The
            // only split exception is the validated stopped-fan R08 layout;
            // IsStoppedSplit owns its exact hardware, opening and topology
            // checks. This keeps arbitrary disconnected graphs unsupported.
            HistoryNeed(settled && BoundedOwnsTransport && mapId>=0 && tick>=0 && !Prepared &&
                (ComponentCount==1 || IsStoppedSplit) &&
                RegressionImpedanceDivisor==1 && Fans.Length==1 && Grilles.Length==4 && Skies.Length==0 &&
                Fans[0].Id>0 && !Fans[0].Hidden && FanChain[0]>=0 && GrilleKey.All(k=>k>=0) &&
                Grilles.All(g=>g.Id>0 && g.Id!=Fans[0].Id && g.Floor && !g.Hidden) &&
                Grilles.Select(g=>g.Id).Distinct().Count()==4 && Grilles.Select(g=>g.Port).Distinct().Count()==4 &&
                NodeCount>0 && NodeCount<=1024 && NodeCell.Distinct().Count()==NodeCount &&
                NodeLayer.All(l=>l==LayerCommon || l==LayerDevice) &&
                (previewGives || GasGiveCarry.Count==0),
                "unsupported owner, unsettled graph or uncollected gives");
            lock(GasLock) HistoryNeed(PendingGas.Count==0,"pending gas");
        }

        private IEnumerable<double[]> HistoryRows()
        {
            yield return NodeT; yield return NodeVapor; yield return NodeMist; yield return NodeOxygen;
            yield return NodePressureAbs; yield return NodeAmount;
            yield return GrilleQ; yield return grilleQPrev; yield return grilleThrottle;
            yield return ChainQ; yield return chainQPrev; yield return chainThrottle;
            yield return fanSigma;
            if(GasAmountRef!=null) yield return GasAmountRef;
        }

        private static bool ValidHistorySpeciesKey(string key)
        {
            if(string.IsNullOrWhiteSpace(key)) return false;
            try { return HistoryText.GetByteCount(key)<=256; }
            catch(EncoderFallbackException) { return false; }
        }

        private static void WriteHistorySpecies(BinaryWriter writer,Dictionary<string,double[]> fields)
        {
            HistoryNeed(fields.Count<=HistoryMaxSpecies,"species count");
            writer.Write(fields.Count);
            foreach(var pair in fields.OrderBy(p=>p.Key,StringComparer.Ordinal))
            {
                HistoryNeed(ValidHistorySpeciesKey(pair.Key),"species key");
                writer.Write(pair.Key);
                foreach(double value in pair.Value) writer.Write(value);
            }
        }

        // A loaded definition can reach graph storage after any later gas
        // step. Reserve the format's two row budgets before owning the map.
        internal void RequireBoundedCheckpointSpecies(IEnumerable<(string name, bool bridge)> available)
        {
            lock (GasLock)
            {
                var concentrations = new HashSet<string>(GasConc.Keys, StringComparer.Ordinal);
                var requests = new HashSet<string>(GasTakeCarry.Keys, StringComparer.Ordinal);
                foreach (var (name, bridge) in available)
                {
                    HistoryNeed(ValidHistorySpeciesKey(name) && name.IndexOfAny(new[]{'|', ':', '\r', '\n'}) < 0,
                        "unsaveable gas definition");
                    concentrations.Add(name);
                    if (bridge) requests.Add(name);
                }
                HistoryNeed(concentrations.Count <= HistoryMaxSpecies && requests.Count <= HistoryMaxSpecies,
                    "gas definitions exceed the species limit");
            }
        }

        internal string CaptureBoundedHistory(int mapId,int tick,bool settled)
        {
            lock(GasLock)
            {
                HistoryDomain(mapId,tick,settled);
                return EncodeBoundedHistory(mapId,tick);
            }
        }

        // The caller holds exclusive ownership of the live map and ledger. The
        // graph lock binds both payloads to the same settled transport state.
        internal (string Delivery,string History) PreviewBoundedCheckpoint(int mapId,int tick,bool settled,
            DuctDeliveries ledger)
        {
            lock(GasLock)
            {
                HistoryDomain(mapId,tick,settled,previewGives:true);
                HistoryNeed(ledger!=null && !BoundedReceiverReplaced,"unsupported delivery owner");
                var ports=new HashSet<int>(Grilles.Select(g=>g.Port));
                HistoryNeed(ports.All(cell=>(uint)cell<(long)Width*Height) &&
                    ledger.PendingCells(mapId,Width,Height).All(row=>ports.Contains(row.cell) && GasConc.ContainsKey(row.species)),
                    "unmatched original delivery cell or species");
                foreach(var row in GasGiveCarry)
                {
                    HistoryNeed(ValidHistorySpeciesKey(row.Key) && row.Key.IndexOfAny(new[]{'|',':','\r','\n'})<0 &&
                        row.Value!=null && row.Value.Length==Grilles.Length &&
                        row.Value.All(v=>double.IsFinite(v) && v>=0) && (GasConc.ContainsKey(row.Key) || row.Value.All(v=>v==0)),
                        "invalid or unmatched graph give");
                }
                string delivery=ledger.PreviewCollection(mapId,this,settled);
                HistoryNeed(delivery!=null,"unsettled or invalid delivery preview");
                return (delivery,EncodeBoundedHistory(mapId,tick));
            }
        }

        private string EncodeBoundedHistory(int mapId,int tick)
        {
            ValidateBoundedMigrationState();
            var requests=CopyBoundedCarries(GasTakeCarry,1);
            using(var bytes=new MemoryStream())
            using(var w=new BinaryWriter(bytes,HistoryText,true))
            {
                w.Write(HistoryVersion); w.Write(mapId); w.Write(tick); w.Write(Width); w.Write(Height);
                w.Write(NodeCount);
                for(int i=0;i<NodeCount;i++) { w.Write(NodeCell[i]); w.Write(NodeLayer[i]); }
                foreach(var g in Grilles)
                {
                    w.Write(g.Id); w.Write(g.Port); w.Write(g.Duct); w.Write(g.NormalX); w.Write(g.NormalZ);
                }
                var f=Fans[0];
                w.Write(f.Id); w.Write(f.Cell); w.Write(f.DirX); w.Write(f.DirZ);
                w.Write(ChainCount);
                for(int i=0;i<ChainCount;i++)
                {
                    w.Write(ChainCellCount[i]);
                    for(int j=0;j<ChainCellCount[i];j++) w.Write(ChainCells[ChainCellStart[i]+j]);
                }
                w.Write(GasAmountRef!=null);
                foreach(var row in HistoryRows()) foreach(double v in row) w.Write(v);
                WriteHistorySpecies(w,GasConc);
                WriteHistorySpecies(w,requests);
                w.Flush();
                HistoryNeed(bytes.Length+32<=HistoryMaxBytes,"payload size");
                w.Write(SHA256.HashData(bytes.ToArray()));
                return Convert.ToBase64String(bytes.ToArray());
            }
        }

        private static void ReadHistorySpecies(BinaryReader reader,Dictionary<string,double[]> fields,int length)
        {
            int count=reader.ReadInt32();
            HistoryNeed(count>=0 && count<=HistoryMaxSpecies,"bad species count");
            for(int i=0;i<count;i++)
            {
                string key=reader.ReadString();
                HistoryNeed(ValidHistorySpeciesKey(key) && !fields.ContainsKey(key),"bad species identity");
                var values=new double[length];
                for(int j=0;j<length;j++) values[j]=reader.ReadDouble();
                fields.Add(key,values);
            }
        }

        // Reconstruct in the saved order only after matching every live
        // device and cell. Never patch an installed graph while decoding.
        internal DuctNetwork RestoreBoundedHistory(int mapId,int tick,bool settled,string payload)
        {
            HistoryDomain(mapId,tick,settled);
            HistoryNeed(GasTakeCarry.Count==0 && !string.IsNullOrEmpty(payload) &&
                payload.Length<=4*((HistoryMaxBytes+2)/3),"occupied receiver or invalid payload");
            try
            {
                byte[] data=Convert.FromBase64String(payload);
                int length=data.Length-32;
                HistoryNeed(length>0 && data.Length<=HistoryMaxBytes &&
                    SHA256.HashData(data.AsSpan(0,length)).AsSpan().SequenceEqual(data.AsSpan(length)),"checksum");
                using(var r=new BinaryReader(new MemoryStream(data,0,length,false),HistoryText))
                {
                    HistoryNeed(r.ReadInt32()==HistoryVersion && r.ReadInt32()==mapId && r.ReadInt32()==tick &&
                        r.ReadInt32()==Width && r.ReadInt32()==Height && r.ReadInt32()==NodeCount,"map, clock or size");
                    var cells=new int[NodeCount]; var layers=new byte[NodeCount];
                    var pending=new HashSet<int>(NodeCell);
                    for(int i=0;i<cells.Length;i++)
                    {
                        cells[i]=r.ReadInt32(); layers[i]=r.ReadByte();
                        int node=NodeOf(cells[i],false);
                        HistoryNeed(node>=0 && pending.Remove(cells[i]) && NodeLayer[node]==layers[i],"changed cell or layer");
                    }
                    var specs=new GrilleSpec[Grilles.Length];
                    var live=Grilles.ToDictionary(g=>g.Id);
                    for(int i=0;i<specs.Length;i++)
                    {
                        int id=r.ReadInt32();
                        HistoryNeed(live.TryGetValue(id,out var g) && live.Remove(id) &&
                            r.ReadInt32()==g.Port && r.ReadInt32()==g.Duct &&
                            r.ReadInt32()==g.NormalX && r.ReadInt32()==g.NormalZ,"changed grille");
                        specs[i]=g;
                    }
                    var fan=Fans[0];
                    HistoryNeed(r.ReadInt32()==fan.Id && r.ReadInt32()==fan.Cell && r.ReadInt32()==fan.DirX &&
                        r.ReadInt32()==fan.DirZ,"changed fan");
                    var next=new DuctNetwork(Width,Height,cells,specs,Fans,layers);
                    HistoryNeed(r.ReadInt32()==next.ChainCount,"changed chain count");
                    for(int i=0;i<next.ChainCount;i++)
                    {
                        HistoryNeed(r.ReadInt32()==next.ChainCellCount[i],"changed chain length");
                        for(int j=0;j<next.ChainCellCount[i];j++)
                            HistoryNeed(r.ReadInt32()==next.ChainCells[next.ChainCellStart[i]+j],"changed directed path");
                    }
                    if(r.ReadBoolean()) next.GasAmountRef=new double[NodeCount];
                    foreach(var row in next.HistoryRows())
                        for(int i=0;i<row.Length;i++) row[i]=r.ReadDouble();
                    ReadHistorySpecies(r,next.GasConc,NodeCount);
                    ReadHistorySpecies(r,next.GasTakeCarry,Grilles.Length);
                    HistoryNeed(r.BaseStream.Position==length && next.CaptureBoundedHistory(mapId,tick,true)==payload,
                        "noncanonical history");
                    return next;
                }
            }
            catch(Exception e) when(e is IOException || e is FormatException || e is ArgumentException)
            {
                throw new InvalidOperationException("Malformed duct checkpoint",e);
            }
        }
    }
}
#endif
