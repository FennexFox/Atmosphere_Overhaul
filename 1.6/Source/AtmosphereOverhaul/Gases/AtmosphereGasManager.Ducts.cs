using System;
using System.Collections.Generic;
using AtmosphereOverhaul.Simulation;
using UnityEngine;
#if AO_B10_BOUNDED
using RimWorld;
using Verse;
#endif

namespace AtmosphereOverhaul.Gases
{
        public sealed partial class AtmosphereGasManager
    {
        internal DuctNetwork Ducts;
        private readonly List<DuctGasStep> ductStepsScratch = new List<DuctGasStep>();
        private double[] ductSrc = new double[0], ductOut = new double[0], ductAcc = new double[0];
        private readonly double[][] ductField = new double[1][], ductSrcField = new double[1][], ductOutField = new double[1][];

        internal bool HasPendingDuctGas
        {
            get
            {
                DuctNetwork net = Ducts;
                if (net == null) return false;
                lock (net.GasLock) return net.PendingGas.Count > 0;
            }
        }

        internal void ApplyPendingDuctGasIfIdle()
        {
            if (scheduledGasTask == null) ApplyPendingDuctGas();
        }

                internal bool VentGasAt(List<int> cells, float share)
        {
            if (scheduledGasTask != null || cells == null || cells.Count == 0 || map == null || map.gasGrid == null) return false;
            share = Mathf.Clamp01(share);
            if (share <= 0f) return true;
            for (int i = 0; i < gases.Count; i++)
            {
                AtmosphereGasState state = gases[i];
                if (state.Def == null) continue;
                bool bridge = state.Def.storageMode == AtmosphereGasStorageMode.VanillaGasGridBridge;
                if (!bridge && state.Density == null) continue;
                for (int n = 0; n < cells.Count; n++)
                {
                    float d = ReadGasDensity(state, cells[n]);
                    if (d <= 0f) continue;
                    float next = d * (1f - share);
                    if (bridge) next = Mathf.Floor(next);
                    WriteGasDensity(state, cells[n], next);
                }
            }
            return true;
        }

        private void ApplyPendingDuctGas(bool boundedRecovery = false,float[] generalMask = null)
        {
            using (LocalAtmosphereProfiler.Scope profile = LocalAtmosphereProfiler.Begin(LocalAtmosphereProfileEvent.DuctGasTransport))
            {
            DuctNetwork net = Ducts;
            if (net == null) return;
#if AO_B10_BOUNDED
            if (!net.BoundedOwnsTransport)
                throw new InvalidOperationException("Cannot drain a staged or retired duct graph.");
#endif
            ductStepsScratch.Clear();
            lock (net.GasLock) { ductStepsScratch.AddRange(net.PendingGas); net.PendingGas.Clear(); }
            if (ductStepsScratch.Count == 0 || map == null || map.gasGrid == null) { ductStepsScratch.Clear(); return; }
            int m = net.Grilles.Length;
            if (ductSrc.Length < m) { ductSrc = new double[Math.Max(1, m)]; ductOut = new double[Math.Max(1, m)]; }
            if (ductAcc.Length < net.NodeCount) ductAcc = new double[net.NodeCount];
            var b07bAudit = AtmosphereOverhaul.RimWorld.AtmosphereMapComponent.B07bGasAuditOwner(this);
#if AO_B10_BOUNDED
            var delivery = AtmosphereOverhaul.RimWorld.AtmosphereMapComponent.B10DeliveryOwner(this);
#endif
            foreach (DuctGasStep step in ductStepsScratch)
            {
#if AO_B10_BOUNDED
                delivery?.BeginDrain(net, step, ductStepsScratch.Count);
#endif
                int b07bSpeciesCount = 0;
                if (b07bAudit != null)
                {
                    for (int i = 0; i < gases.Count; i++) if (gases[i].Def != null) b07bSpeciesCount++;
                    b07bAudit.B07bAuditDrain(step, false, b07bSpeciesCount);
                }

                if (b07bAudit != null && b07bAudit.B09TracerArmed)
                {
                    for (int n = 0; n < step.Amount.Length; n++)
                        b07bAudit.B09TracerReceipt(step, "amount", n, -1,
                            net.GasAmountRef != null && net.GasAmountRef.Length == step.Amount.Length ? 1 : 0,
                            net.GasAmountRef != null && net.GasAmountRef.Length == step.Amount.Length ? net.GasAmountRef[n] : 0,
                            step.Amount[n], 0, 0, 0, 0, 0);
                }
                if (net.GasAmountRef != null && net.GasAmountRef.Length == step.Amount.Length)
                    foreach (double[] conc in net.GasConc.Values)
                        for (int n = 0; n < conc.Length; n++) conc[n] *= net.GasAmountRef[n] / step.Amount[n];
                net.GasAmountRef = step.Amount;
                for (int i = 0; i < gases.Count; i++) MoveDuctGas(net, gases[i], step, boundedRecovery, generalMask);
#if AO_B10_BOUNDED
                delivery?.EndDrain(net, step);
#endif
                if (b07bAudit != null) b07bAudit.B07bAuditDrain(step, true, b07bSpeciesCount);
            }
            ductStepsScratch.Clear();
            }
        }

#if AO_B10_BOUNDED
        internal void RequireBoundedCheckpointSpecies(DuctNetwork net)
        {
            var species = new List<(string name, bool bridge)>(gases.Count);
            foreach (var state in gases)
                if (state.Def != null)
                    species.Add((state.Def.defName, state.Def.storageMode == AtmosphereGasStorageMode.VanillaGasGridBridge));
            net.RequireBoundedCheckpointSpecies(species);
        }

        // The ordinary collector has already authenticated this one Finish
        // payload. Only the port densities and duct gas stores belong to
        // this transaction. Failure still quarantines the whole cycle.
        internal void ApplyBoundedDuctGas(DuctNetwork net, float[] mask,bool general=false)
        {
            if (net == null || net != Ducts || !net.BoundedOwnsTransport || net.Prepared ||
                scheduledGasTask != null || map == null || map.gasGrid == null ||
                net.Width != map.Size.x || net.Height != map.Size.z || mask?.Length != map.cellIndices.NumGridCells)
                throw new InvalidOperationException("Unsettled bounded drain.");

            lock (net.GasLock)
            {
                if (net.PendingGas.Count != 1 || net.PendingGas[0] == null)
                    throw new InvalidOperationException("Missing exclusive gas step.");
                var grid = map.gasGrid;
                var step = net.PendingGas[0];
                var priorAmount = net.GasAmountRef;
                var concentration = new GasRows(net.GasConc, net.NodeCount);
                var takes = new GasRows(net.GasTakeCarry, net.Grilles.Length);
                var gives = new GasRows(net.GasGiveCarry, net.Grilles.Length);
                int count = net.Grilles.Length;
                var words = new uint[count];
                var scalar = new float[gases.Count * count];
                int revision = ManagedRevision;
                for (int i = 0; i < count; i++)
                {
                    int cell = net.Grilles[i].Port;
                    if ((uint)cell >= (uint)mask.Length || !float.IsFinite(mask[cell]) || mask[cell]<0f ||
                        (!general && !(mask[cell]>0f)))
                        throw new InvalidOperationException("Missing or blocked gas receiver cell.");
                    words[i] = grid.GetDirect(cell);
                    for (int k = 0; k < gases.Count; k++)
                    {
                        var state = gases[k];
                        if (state.Def == null || state.Def.storageMode == AtmosphereGasStorageMode.VanillaGasGridBridge)
                            continue;
                        if (state.Density?.Length != mask.Length)
                            throw new InvalidOperationException("Missing scalar receiver.");
                        scalar[k * count + i] = state.Density[cell];
                    }
                }
                try
                {
                    ApplyPendingDuctGas(boundedRecovery: true,generalMask:general?mask:null);
                    if (Ducts != net || !ReferenceEquals(grid, map.gasGrid) ||
                        net.PendingGas.Count != 0 || net.GasAmountRef != step.Amount)
                        throw new InvalidOperationException("Lost bounded drain receipt.");
                    RepaySettledGives(net, mask);
                    if (!ReferenceEquals(grid, map.gasGrid)) throw new InvalidOperationException("Gas grid replaced.");
                    // The next gas step initializes a missing request row to zero.
                    foreach (var state in gases)
                    {
                        string key = state.Def?.defName;
                        if (key != null && net.GasTakeCarry.TryGetValue(key, out var row) && Array.TrueForAll(row, v => v == 0))
                            net.GasTakeCarry.Remove(key);
                    }
                }
                catch (Exception failure)
                {
                    // Restore the exact references, including the consumed
                    // queue item. It is evidence, never a retry instruction.
                    ductStepsScratch.Clear();
                    if (net.PendingGas.Count == 0) net.PendingGas.Add(step);
                    net.GasAmountRef = priorAmount;
                    concentration.Restore();
                    takes.Restore();
                    gives.Restore();
                    ManagedRevision = revision;
                    Exception restoreFailure = net.PendingGas.Count == 1 && net.PendingGas[0] == step
                        ? null : new InvalidOperationException("Duct queue changed during recovery.");
                    for (int i = 0; i < count; i++)
                    {
                        int cell = net.Grilles[i].Port;
                        for (int k = 0; k < gases.Count; k++)
                        {
                            var state = gases[k];
                            if (state.Def != null && state.Def.storageMode != AtmosphereGasStorageMode.VanillaGasGridBridge)
                                state.Density[cell] = scalar[k * count + i];
                        }
                        try
                        {
                            if (!ReferenceEquals(grid, map.gasGrid))
                                throw new InvalidOperationException("Gas grid changed during recovery.");
                            if (grid.GetDirect(cell) != words[i]) SetPackedDirect(cell, words[i]);
                            if (!ReferenceEquals(grid, map.gasGrid) || grid.GetDirect(cell) != words[i])
                                throw new InvalidOperationException("Gas grid restoration mismatch.");
                        }
                        catch (Exception error) { restoreFailure = restoreFailure ?? error; }
                    }
                    if (restoreFailure != null) throw new AggregateException(failure, restoreFailure);
                    throw;
                }
            }
        }

        private sealed class GasRows
        {
            private readonly Dictionary<string, double[]> store;
            private readonly (string key, double[] row, double[] before)[] rows;

            internal GasRows(Dictionary<string, double[]> store, int length)
            {
                this.store = store;
                rows = new (string, double[], double[])[store.Count];
                int i = 0;
                foreach (var pair in store)
                {
                    if (pair.Value?.Length != length) throw new InvalidOperationException("Invalid duct gas row.");
                    rows[i++] = (pair.Key, pair.Value, (double[])pair.Value.Clone());
                }
            }

            internal void Restore()
            {
                store.Clear();
                foreach (var item in rows)
                {
                    item.before.CopyTo(item.row, 0);
                    store.Add(item.key, item.row);
                }
            }
        }

        // An idle species with no donor can still own accepted gas. Settle
        // the graph's outstanding gives independently of new advection.
        internal void RepaySettledGives(DuctNetwork net,float[] mask)
        {
            if(net==null || net!=Ducts || !net.BoundedOwnsTransport || net.Prepared ||
                scheduledGasTask!=null || net.PendingGas.Count!=0 || map==null || map.gasGrid==null ||
                net.Width!=map.Size.x || net.Height!=map.Size.z || mask?.Length!=map.cellIndices.NumGridCells)
                throw new InvalidOperationException("Unsettled bounded gas receiver.");
            // Validate every balance before the first write, even if its
            // species cannot currently be loaded or paid.
            foreach(var gives in net.GasGiveCarry.Values)
            {
                if(gives==null || gives.Length!=net.Grilles.Length)
                    throw new InvalidOperationException("Invalid bounded receiver storage.");
                for(int g=0;g<gives.Length;g++)
                    if(!double.IsFinite(gives[g]) || gives[g]<0 || (uint)net.Grilles[g].Port>=(uint)mask.Length)
                        throw new InvalidOperationException("Invalid bounded delivery.");
            }
            foreach(var state in gases)
            {
                var def=state.Def;
                if(def==null || !net.GasGiveCarry.TryGetValue(def.defName,out var gives)) continue;
                bool bridge=def.storageMode==AtmosphereGasStorageMode.VanillaGasGridBridge;
                if(!bridge && state.Density?.Length!=mask.Length) continue;
                for(int g=0;g<gives.Length;g++)
                {
                    double due=gives[g];
                    if(due==0 || (bridge && due<1)) continue;
                    int cell=net.Grilles[g].Port;
                    if(!(mask[cell]>0f) || !float.IsFinite(mask[cell])) continue;
                    float before=ReadGasDensity(state,cell);
                    float target=DuctDeliveries.PaymentTarget(due,before,bridge,def.maxDensity);
                    if(!(target>before)) continue;
                    WriteGasDensity(state,cell,target);
                    float after=ReadGasDensity(state,cell);
                    if(after!=target) throw new InvalidOperationException("Bounded payment readback mismatch.");
                    gives[g]=due-((double)after-before);
                }
            }
        }

        // The caller owns the settled map boundary after the old duct drain.
        // The ledger's original cell remains the receiver after hardware removal.
        internal void RepayMapDeliveries(DuctDeliveries ledger,float[] mask,bool general=false)
        {
            if(ledger==null || scheduledGasTask!=null || map==null || map.gasGrid==null ||
                mask==null || mask.Length!=map.cellIndices.NumGridCells || mask.Length!=(long)map.Size.x*map.Size.z)
                throw new InvalidOperationException("Unsettled map gas receiver.");
            var graph=Ducts;
            if(general && graph==null) throw new InvalidOperationException("Missing general duct owner.");
            if(graph!=null)
                lock(graph.GasLock)
                {
                    if((general ? !ledger.CanServiceGeneral(map.uniqueID,graph) :
                            (!graph.BoundedTransportRetired && !ledger.CanServiceAlongside(graph)) || graph.GasGiveCarry.Count!=0) ||
                        graph.Prepared || graph.PendingGas.Count!=0 ||
                        graph.Width!=map.Size.x || graph.Height!=map.Size.z)
                        throw new InvalidOperationException("Conflicting duct gas owner.");
                    if(general) ledger.CoalesceGeneralGives(map.uniqueID,graph);
                }
            PayPendingDeliveries(ledger,mask);
        }

        // TR-0008c: Recovery hands a settled map to Legacy. No duct graph
        // receives gas any more (Legacy rebuilds its own), so every owed
        // balance goes into its original open cell at once, like a point
        // input. Only what a cell cannot hold (closed cell, density cap,
        // whole bridge units) stays owed; the caller reports it.
        internal void DepositHandoffDeliveries(DuctDeliveries ledger,float[] mask)
        {
            if(ledger==null || scheduledGasTask!=null || map==null || map.gasGrid==null || HasPendingDuctGas ||
                mask==null || mask.Length!=map.cellIndices.NumGridCells || mask.Length!=(long)map.Size.x*map.Size.z)
                throw new InvalidOperationException("Unsettled map gas receiver at Recovery handoff.");
            PayPendingDeliveries(ledger,mask);
        }

        private void PayPendingDeliveries(DuctDeliveries ledger,float[] mask)
        {
            int owner=map.uniqueID;
            foreach(var entry in ledger.PendingCells(owner,map.Size.x,map.Size.z))
            {
                int cell=entry.cell;
                if((uint)cell>=(uint)mask.Length || !(mask[cell]>0f) || !float.IsFinite(mask[cell])) continue;

                AtmosphereGasState state=null;
                foreach(var candidate in gases)
                {
                    if(!string.Equals(candidate.Def?.defName,entry.species,StringComparison.Ordinal)) continue;
                    if(state!=null) { state=null; break; }
                    state=candidate;
                }
                if(state==null) continue;
                var def=state.Def;
                bool bridge=def.storageMode==AtmosphereGasStorageMode.VanillaGasGridBridge;
                if(bridge)
                {
                    var channel=def.backingVanillaGasType;
                    if(channel!=GasType.BlindSmoke && channel!=GasType.ToxGas &&
                        channel!=GasType.RotStink && channel!=GasType.DeadlifeDust) continue;
                }
                else if(def.storageMode!=AtmosphereGasStorageMode.ManagedScalar || state.Density?.Length!=mask.Length)
                    continue;

                ledger.Pay(owner,cell,entry.species,true,bridge,def.maxDensity,
                    ()=>ReadGasDensity(state,cell),value=>WriteGasDensity(state,cell,value));
            }
        }
#endif

        private void MoveDuctGas(DuctNetwork net, AtmosphereGasState state, DuctGasStep step, bool boundedRecovery = false,
            float[] generalMask = null)
        {
            using (LocalAtmosphereProfiler.Scope profile = LocalAtmosphereProfiler.Begin(LocalAtmosphereProfileEvent.DuctGasTransfer))
            {
            AtmosphereGasDef def = state.Def;
            if (def == null) return;
            var b07bAudit = AtmosphereOverhaul.RimWorld.AtmosphereMapComponent.B07bGasAuditOwner(this);
            if (b07bAudit != null) b07bAudit.B07bAuditGas(step, "visit", def.defName, -1, -1, 0, 0, 0);
            bool bridge = def.storageMode == AtmosphereGasStorageMode.VanillaGasGridBridge;
            float cap = bridge ? Mathf.Min(255f, def.maxDensity) : def.maxDensity;
            int m = net.Grilles.Length, size = state.Density != null ? state.Density.Length : map.Size.x * map.Size.z;
            double[] conc;
            net.GasConc.TryGetValue(def.defName, out conc);
            bool any = false;
            if (conc != null) for (int n = 0; n < conc.Length && !any; n++) if (conc[n] > 0) any = true;
            double[] takeCarry = Carry(net.GasTakeCarry, def.defName, m), giveCarry = Carry(net.GasGiveCarry, def.defName, m);
#if AO_B10_BOUNDED
            var delivery = def.defName == AtmosphereOverhaul.RimWorld.AtmosphereMapComponent.BoundedDelivery.Species
                ? AtmosphereOverhaul.RimWorld.AtmosphereMapComponent.B10DeliveryOwner(this) : null;
            Func<int, float> deliveryRead = null;
            if (delivery != null)
            {
                deliveryRead = cell => ReadGasDensity(state, cell);
                delivery.BeginTracer(net, step, bridge && def.backingVanillaGasType == GasType.BlindSmoke
                    && def.maxDensity == 255f, cap, takeCarry, giveCarry, deliveryRead,
                    (cell, value) => WriteGasDensity(state, cell, value));
            }
#endif
            bool tracer = b07bAudit != null && b07bAudit.B09TracerArmed && def.defName == "AO_BlindSmoke";
            if (tracer)
            {
                if (!bridge || cap < 100 || m != 2 || net.Grilles[0].Port != 2578 || net.Grilles[1].Port != 2585
                    || net.GrilleKey[0] < 0 || net.GrilleKey[1] < 0)
                    throw new InvalidOperationException("Tracer bridge/topology scope.");
                if (b07bAudit.B09TracerSeedPending)
                {
                    if (step.GrilleQ[0] <= 0 || step.GrilleQ[1] >= 0
                        || ReadGasDensity(state, 2578) != 0 || ReadGasDensity(state, 2585) != 0 || any
                        || takeCarry[0] != 0 || takeCarry[1] != 0 || giveCarry[0] != 0 || giveCarry[1] != 0)
                        throw new InvalidOperationException("Tracer control requires clean passive two-port bridge state.");
                    b07bAudit.B09TracerSeedOnce(step);
                    WriteGasDensity(state, 2578, 100);
                    b07bAudit.B09TracerReceipt(step, "seed", 0, 2578, 0, 100, ReadGasDensity(state, 2578), cap, 1, 0, 0, 0);
                }
                else if (!b07bAudit.B09TracerRepeat) throw new InvalidOperationException("Repeated tracer outside repeat scope.");
                for (int n = 0; n < net.NodeCount; n++)
                    b07bAudit.B09TracerReceipt(step, "nodeBefore", n, -1, conc == null ? 0 : conc[n], step.Amount[n], net.NodeKey[n], net.NodeChain[n], 0, 0, 0, 0);
                for (int g = 0; g < m; g++)
                    b07bAudit.B09TracerReceipt(step, "port", g, net.Grilles[g].Port, net.GrilleKey[g], step.GrilleQ[g], step.Dt, step.PortAbs[g], ReadGasDensity(state, net.Grilles[g].Port), takeCarry[g], giveCarry[g], cap);
                for (int c = 0; c < net.ChainCount; c++)
                    b07bAudit.B09TracerReceipt(step, "chain", c, -1, net.ChainStart[c], net.ChainEnd[c], step.ChainQ[c], 0, 0, 0, 0, 0);
                for (int k = 0; k < net.KeyCount; k++)
                    b07bAudit.B09TracerReceipt(step, "key", k, -1, net.KeyNode[k], 0, 0, 0, 0, 0, 0, 0);
            }
            for (int g = 0; g < m; g++)
            {
                ductSrc[g] = 0; ductOut[g] = 0;
                double q = step.GrilleQ[g];
                if (q <= 0 || net.GrilleKey[g] < 0) continue;
                int c = net.Grilles[g].Port;
                if ((uint)c >= (uint)size) continue;
                // Collection may follow a world edit. Do not debit a donor
                // that is now solid; no new withdrawal has been accepted.
                if (generalMask!=null && generalMask[c]==0f) continue;
                float density = ReadGasDensity(state, c);
                if (density <= 0f) continue;
                double volume = q * step.Dt;
                double amount = density * volume / DuctNetwork.CellVolume * DuctNetwork.Pstd / Math.Max(1000, step.PortAbs[g]);
                double take;
                double tracerCarryBefore = tracer ? takeCarry[g] : 0;
                if (bridge)
                {
                    double total = amount + takeCarry[g];
                    take = Math.Min(Math.Floor(total), Math.Floor(density));
                    takeCarry[g] = Math.Min(1, total - take);
                }
                else take = Math.Min(amount, density);
#if AO_B10_BOUNDED
                delivery?.RecordTake(g, amount, take);
#endif
                if (take <= 0)
                {
                    if (tracer && b07bAudit.B09TracerRepeat) b07bAudit.B09TracerReceipt(step, "take", g, c, density, amount, tracerCarryBefore, take, takeCarry[g], ReadGasDensity(state, c), volume, 0);
                    continue;
                }
                WriteGasDensity(state, c, (float)(density - take));
                if (b07bAudit != null) b07bAudit.B07bAuditGas(step, "take", def.defName, g, c, take, density, ReadGasDensity(state, c));
                if (tracer) b07bAudit.B09TracerReceipt(step, "take", g, c, density, amount, tracerCarryBefore, take,
                    takeCarry[g], ReadGasDensity(state, c), volume, take / volume);
                ductSrc[g] = take / volume;
                any = true;
            }
#if AO_B10_BOUNDED
            delivery?.BeginGives(ductSrc, takeCarry, deliveryRead);
#endif
            if (!any)
            {
#if AO_B10_BOUNDED
                delivery?.FinishTracer(net, ductOut, giveCarry, false, deliveryRead);
#endif
                if (tracer && b07bAudit.B09TracerRepeat)
                {
                    b07bAudit.B09TracerReceipt(step, "idle", 0, -1, 0, 0, 0, 0, 0, 0, 0, 0);
                    for (int n = 0; n < net.NodeCount; n++)
                        b07bAudit.B09TracerReceipt(step, "nodeAfter", n, -1, conc == null ? 0 : conc[n], net.GasAmountRef[n], net.NodeKey[n], net.NodeChain[n], 0, 0, 0, 0);
                    for (int g = 0; g < m; g++)
                        b07bAudit.B09TracerReceipt(step, "finalPort", g, net.Grilles[g].Port, ReadGasDensity(state, net.Grilles[g].Port), takeCarry[g], giveCarry[g], ductSrc[g], ductOut[g], 0, 0, 0);
                }
                return;
            }
            if (conc == null) { conc = new double[net.NodeCount]; net.GasConc[def.defName] = conc; }
            ductField[0] = conc; ductSrcField[0] = ductSrc; ductOutField[0] = ductOut;
            net.AdvectWithScratch(ductField, 1, ductSrcField, ductOutField, step.ChainQ, step.GrilleQ, step.Amount, step.Dt, step.Substeps, ref ductAcc, step.SkyQ, null);
            for (int g = 0; g < m; g++)
            {
                double tracerGiveBefore = tracer ? giveCarry[g] : 0;
                double total = ductOut[g] + giveCarry[g];
                if (total <= 0) continue;
                int c = net.Grilles[g].Port;
                if ((uint)c >= (uint)size) continue;
                // Already-advected output and previous credit belong to the
                // original cell, even while it cannot receive a write.
                if (generalMask!=null && generalMask[c]==0f)
                {
                    if (!double.IsFinite(total)) throw new InvalidOperationException("Invalid blocked receiver debt.");
                    giveCarry[g]=total;
                    continue;
                }
                float receiver = ReadGasDensity(state, c);
                double room = Math.Max(0, cap - receiver);
                double give;
                float target;
#if AO_B10_BOUNDED
                if (boundedRecovery && !bridge && def.storageMode == AtmosphereGasStorageMode.ManagedScalar)
                {
                    // As for settled credit, debit only a durable, representable increase.
                    target = DuctDeliveries.PaymentTarget(total, receiver, false, cap);
                    give = (double)target - receiver;
                }
                else
#endif
                {
                    give = bridge ? Math.Min(Math.Floor(total), Math.Floor(room)) : Math.Min(total, room);
                    target = (float)(receiver + give);
                }
                giveCarry[g] = total - give;
                if (give > 0)
                {
                    WriteGasDensity(state, c, target);
                    if (b07bAudit != null) b07bAudit.B07bAuditGas(step, "give", def.defName, g, c, give, receiver, ReadGasDensity(state, c));
                }
#if AO_B10_BOUNDED
                delivery?.RecordGive(g, give);
#endif
                if (tracer) b07bAudit.B09TracerReceipt(step, "give", g, c, receiver, ductOut[g], tracerGiveBefore, room,
                    give, giveCarry[g], ReadGasDensity(state, c), total);
            }
            for (int n = 0; n < conc.Length; n++) if (conc[n] < 0) conc[n] = 0;
#if AO_B10_BOUNDED
            delivery?.FinishTracer(net, ductOut, giveCarry, true, deliveryRead);
#endif
            if (tracer)
            {
                for (int n = 0; n < net.NodeCount; n++)
                    b07bAudit.B09TracerReceipt(step, "nodeAfter", n, -1, conc[n], net.GasAmountRef[n], net.NodeKey[n], net.NodeChain[n], 0, 0, 0, 0);
                for (int g = 0; g < m; g++)
                    b07bAudit.B09TracerReceipt(step, "finalPort", g, net.Grilles[g].Port, ReadGasDensity(state, net.Grilles[g].Port), takeCarry[g], giveCarry[g], ductSrc[g], ductOut[g], 0, 0, 0);
            }
            }
        }

        private static double[] Carry(Dictionary<string, double[]> store, string key, int length)
        {
            double[] a;
            if (!store.TryGetValue(key, out a) || a.Length != length) { a = new double[length]; store[key] = a; }
            return a;
        }
    }
}
