#if AO_B10_BOUNDED
using System;
using System.Collections.Generic;
using System.Linq;

namespace AtmosphereOverhaul.Simulation
{
    public sealed partial class DuctNetwork
    {
        // Copies on a staged split are evidence only. Under the map's
        // exclusive edit lock exactly one graph may consume these balances.
        private DuctNetwork boundedPredecessor;
        private bool boundedRetired;
        internal bool BoundedOwnsTransport => boundedPredecessor == null && !boundedRetired;
        internal bool BoundedTransportRetired => boundedRetired;

        // A removed receiver ends this transport owner. Keep non-delivery
        // state on the old graph until a separate survivor decision.
        internal void RetireBoundedReceiver(int id,int cell,bool settled)
        {
            lock (GasLock)
            {
                RequireBoundedMigration(settled && BoundedOwnsTransport && !Prepared && PendingGas.Count==0 &&
                    GasGiveCarry.Count==0 && Grilles.Count(g=>g.Id==id)==1 &&
                    Grilles.Count(g=>g.Port==cell)==1 && Grilles.Any(g=>g.Id==id && g.Port==cell),
                    "unsettled or ambiguous removed receiver");
                boundedRetired=true;
            }
        }

        private static bool SameCarries(Dictionary<string, double[]> source, Dictionary<string, double[]> candidate)
        {
            if (source.Count != candidate.Count) return false;
            foreach (var pair in source)
                if (!candidate.TryGetValue(pair.Key, out var values) || values == null || pair.Value == null ||
                    ReferenceEquals(values, pair.Value) || !values.SequenceEqual(pair.Value)) return false;
            return true;
        }

        // Called after the post-edit registry check, immediately before the
        // no-throw map reference swap. A failed check leaves the old owner live.
        internal void AcceptBoundedMigrationFrom(DuctNetwork current, bool settled)
        {
            RequireBoundedMigration(settled && current != null && ReferenceEquals(current, boundedPredecessor)
                && current.BoundedOwnsTransport && !boundedRetired && !current.Prepared && !Prepared && !Recorded,
                "stale or unsettled migration");
            lock (current.GasLock)
            lock (GasLock)
            {
                RequireBoundedMigration(current.PendingGas.Count == 0 && PendingGas.Count == 0
                    && current.Grilles.SequenceEqual(Grilles) && current.Fans.SequenceEqual(Fans)
                    && SameCarries(current.GasTakeCarry, GasTakeCarry)
                    && SameCarries(current.GasGiveCarry, GasGiveCarry), "changed devices, queue or carry");
                current.boundedRetired = true;
                current.GasTakeCarry.Clear();
                current.GasGiveCarry.Clear();
                boundedPredecessor = null;
            }
        }

        internal sealed class BoundedResetNode
        {
            internal readonly int Cell;
            internal readonly byte Layer;
            internal readonly double Temperature, Vapor, Mist, Oxygen, PressureAbs, Amount, AmountReference;
            internal readonly IReadOnlyDictionary<string, double> SpeciesMass;

            internal BoundedResetNode(DuctNetwork network, int node)
            {
                Cell = network.NodeCell[node]; Layer = network.NodeLayer[node];
                Temperature = network.NodeT[node]; Vapor = network.NodeVapor[node]; Mist = network.NodeMist[node];
                Oxygen = network.NodeOxygen[node]; PressureAbs = network.NodePressureAbs[node];
                Amount = network.NodeAmount[node]; AmountReference = network.GasAmountRef?[node] ?? Amount;
                SpeciesMass = network.GasConc.ToDictionary(gas => gas.Key, gas => gas.Value[node] * AmountReference);
            }
        }

        internal sealed class BoundedMigrationReceipt
        {
            internal readonly BoundedResetNode Removed, Added;
            internal readonly int SurvivingNodes, SurvivingChains;

            internal BoundedMigrationReceipt(BoundedResetNode removed, BoundedResetNode added, int nodes, int chains)
            {
                Removed = removed; Added = added; SurvivingNodes = nodes; SurvivingChains = chains;
            }
        }

        // The map holds exclusive ownership after successful collection and the
        // old FIFO drain. It publishes a fresh graph only while this graph is
        // still current. The read-only initializer samples the Legacy donor.
        internal BoundedMigrationReceipt StageBoundedSingleNodeMigration(DuctNetwork next, int changedCell, bool settled,
            Func<int, (double Temperature, double Vapor, double Oxygen)?> initialize)
        {
            RequireBoundedMigration(settled && BoundedOwnsTransport && next != null && next.BoundedOwnsTransport && !ReferenceEquals(next, this)
                && !Prepared && !next.Prepared && !next.Recorded && Width == next.Width && Height == next.Height
                && RegressionImpedanceDivisor == 1 && next.RegressionImpedanceDivisor == 1
                && next.GasAmountRef == null && next.GasConc.Count == 0 && next.GasTakeCarry.Count == 0
                && next.GasGiveCarry.Count == 0, "unsettled or nonfresh graph");
            lock (GasLock) RequireBoundedMigration(PendingGas.Count == 0, "old queue");
            lock (next.GasLock) RequireBoundedMigration(next.PendingGas.Count == 0, "candidate queue");
            RequireBoundedMigration((uint)changedCell < (long)Width * Height && Grilles.Length == 4 && Fans.Length == 1
                && Fans[0].Id > 0 && !Fans[0].Hidden && Skies.Length == 0 && next.Skies.Length == 0
                && Grilles.Select(g => g.Id).Distinct().Count() == Grilles.Length
                && Grilles.Select(g => g.Port).Distinct().Count() == Grilles.Length
                && Grilles.All(g => g.Id > 0 && g.Id != Fans[0].Id && g.Floor && !g.Hidden && g.Port != changedCell && g.Duct != changedCell)
                && Fans[0].Cell != changedCell && Grilles.SequenceEqual(next.Grilles) && Fans.SequenceEqual(next.Fans)
                && GrilleKey.All(k => k >= 0) && next.GrilleKey.All(k => k >= 0)
                && FanChain[0] >= 0 && next.FanChain[0] >= 0,
                "changed or unsupported device identity");
            bool split = ComponentCount == 1 && next.ComponentCount == 2 && NodeCount == next.NodeCount + 1;
            bool rejoin = ComponentCount == 2 && next.ComponentCount == 1 && next.NodeCount == NodeCount + 1;
            RequireBoundedMigration(split || rejoin, "requires a one-node split or rejoin");
            var divided = split ? next : this;
            RequireBoundedMigration(divided.GrilleComponent.All(c => c == 0 || c == 1)
                && divided.GrilleComponent.Distinct().Count() == 2, "split component has no grille");

            ValidateBoundedMigrationState();
            next.ValidateBoundedMigrationState();
            int removed = NodeOf(changedCell, false), added = next.NodeOf(changedCell, false);
            RequireBoundedMigration(split ? removed >= 0 && added < 0 && NodeLayer[removed] == LayerCommon
                : added >= 0 && removed < 0 && next.NodeLayer[added] == LayerCommon, "changed duct cell or layer");
            var prior = new int[next.NodeCount];
            var survivors = new HashSet<int>();
            for (int n = 0; n < next.NodeCount; n++)
            {
                if (n == added) { prior[n] = -1; continue; }
                int old = NodeOf(next.NodeCell[n], false);
                RequireBoundedMigration(old >= 0 && old != removed && NodeLayer[old] == next.NodeLayer[n]
                    && survivors.Add(old), "changed survivor cell or layer");
                prior[n] = old;
            }
            RequireBoundedMigration(survivors.Count == NodeCount - (split ? 1 : 0), "unexpected removed node");

            var chainPrior = new int[next.ChainCount];
            var retainedChains = new HashSet<int>();
            for (int c = 0; c < next.ChainCount; c++)
            {
                chainPrior[c] = FindBoundedSurvivingChain(next, c, prior);
                if (chainPrior[c] >= 0)
                    RequireBoundedMigration(retainedChains.Add(chainPrior[c]), "ambiguous chain identity");
            }

            var removedState = removed >= 0 ? new BoundedResetNode(this, removed) : null;
            (double Temperature, double Vapor, double Oxygen)? seed = null;
            if (added >= 0)
            {
                RequireBoundedMigration(initialize != null, "missing Legacy initializer");
                seed = initialize(changedCell);
                if (seed.HasValue)
                    RequireBoundedMigration(double.IsFinite(seed.Value.Temperature)
                        && double.IsFinite(seed.Value.Vapor) && seed.Value.Vapor >= 0
                        && double.IsFinite(seed.Value.Oxygen) && seed.Value.Oxygen >= 0 && seed.Value.Oxygen <= 100,
                        "nonfinite or invalid Legacy sample");
            }

            // Allocate and validate before writing to the detached successor.
            var concentrations = new Dictionary<string, double[]>(GasConc.Count);
            foreach (var species in GasConc)
            {
                var field = new double[next.NodeCount];
                for (int n = 0; n < prior.Length; n++)
                    if (prior[n] >= 0) field[n] = species.Value[prior[n]];
                concentrations.Add(species.Key, field);
            }
            var take = CopyBoundedCarries(GasTakeCarry, 1);
            var give = CopyBoundedCarries(GasGiveCarry, double.PositiveInfinity);
            var amountReference = GasAmountRef == null ? null : new double[next.NodeCount];
            next.boundedPredecessor = this;
            for (int n = 0; n < prior.Length; n++)
            {
                int old = prior[n];
                if (old < 0)
                {
                    if (seed.HasValue)
                    {
                        next.NodeT[n] = seed.Value.Temperature;
                        next.NodeVapor[n] = seed.Value.Vapor;
                        next.NodeMist[n] = 0;
                        next.NodeOxygen[n] = seed.Value.Oxygen;
                    }
                    if (amountReference != null) amountReference[n] = next.NodeAmount[n];
                    continue;
                }
                next.NodeT[n] = NodeT[old]; next.NodeVapor[n] = NodeVapor[old]; next.NodeMist[n] = NodeMist[old];
                next.NodeOxygen[n] = NodeOxygen[old]; next.NodePressureAbs[n] = NodePressureAbs[old];
                next.NodeAmount[n] = NodeAmount[old];
                if (amountReference != null) amountReference[n] = GasAmountRef[old];
            }
            foreach (var species in concentrations) next.GasConc.Add(species.Key, species.Value);
            foreach (var species in take) next.GasTakeCarry.Add(species.Key, species.Value);
            foreach (var species in give) next.GasGiveCarry.Add(species.Key, species.Value);
            next.GasAmountRef = amountReference;

            // PrepareStep consumes both lagged Q and the prior choke throttle.
            Array.Copy(GrilleQ, next.GrilleQ, Grilles.Length);
            Array.Copy(grilleQPrev, next.grilleQPrev, Grilles.Length);
            Array.Copy(grilleThrottle, next.grilleThrottle, Grilles.Length);
            next.fanSigma[0] = fanSigma[0];
            for (int c = 0; c < next.ChainCount; c++)
            {
                int old = chainPrior[c];
                next.ChainQ[c] = old >= 0 ? ChainQ[old] : 0;
                next.chainQPrev[c] = old >= 0 ? chainQPrev[old] : 0;
                next.chainThrottle[c] = old >= 0 ? chainThrottle[old] : 1;
            }
            var addedState = added >= 0 ? new BoundedResetNode(next, added) : null;
            return new BoundedMigrationReceipt(removedState, addedState, survivors.Count, retainedChains.Count);
        }

        private int FindBoundedSurvivingChain(DuctNetwork next, int chain, int[] prior)
        {
            int match = -1;
            for (int old = 0; old < ChainCount; old++)
            {
                int count = ChainCellCount[old];
                if (count != next.ChainCellCount[chain] || ChainFanCount[old] != next.ChainFanCount[chain]
                    || ChainLength[old] != next.ChainLength[chain] || ChainTurns[old] != next.ChainTurns[chain]
                    || (FanChain[0] == old) != (next.FanChain[0] == chain)
                    || (FanChain[0] == old && FanSign[0] != next.FanSign[0])) continue;
                int k = 0;
                while (k < count && ChainCells[ChainCellStart[old] + k] ==
                    prior[next.ChainCells[next.ChainCellStart[chain] + k]]) k++;
                if (k != count) continue;
                RequireBoundedMigration(match < 0, "ambiguous directed chain");
                match = old;
            }
            return match;
        }

        private void ValidateBoundedMigrationState()
        {
            for (int n = 0; n < NodeCount; n++)
                RequireBoundedMigration((uint)NodeCell[n] < (long)Width * Height && NodeOf(NodeCell[n], false) == n
                    && (NodeLayer[n] == LayerCommon || NodeLayer[n] == LayerDevice)
                    && double.IsFinite(NodeT[n]) && double.IsFinite(NodeVapor[n]) && double.IsFinite(NodeMist[n])
                    && double.IsFinite(NodeOxygen[n]) && double.IsFinite(NodePressureAbs[n]) && NodePressureAbs[n] >= 0
                    && double.IsFinite(NodeAmount[n]) && NodeAmount[n] > 0, "invalid node state");
            RequireBoundedMigration(GasAmountRef == null || GasAmountRef.Length == NodeCount
                && GasAmountRef.All(v => double.IsFinite(v) && v > 0), "invalid species amount reference");
            var amounts = GasAmountRef ?? NodeAmount;
            foreach (var species in GasConc)
            {
                RequireBoundedMigration(!string.IsNullOrEmpty(species.Key) && species.Value != null
                    && species.Value.Length == NodeCount, "invalid node species shape");
                for (int n = 0; n < NodeCount; n++)
                    RequireBoundedMigration(species.Value[n] >= 0 && double.IsFinite(species.Value[n] * amounts[n]),
                        "invalid node species concentration");
            }
            RequireBoundedMigration(GrilleQ.All(double.IsFinite) && grilleQPrev.All(double.IsFinite)
                && ChainQ.All(double.IsFinite) && chainQPrev.All(double.IsFinite)
                && grilleThrottle.All(v => v > 0 && v <= 1) && chainThrottle.All(v => v > 0 && v <= 1)
                && fanSigma[0] >= 0 && fanSigma[0] <= 1, "invalid device history");
        }

        private Dictionary<string, double[]> CopyBoundedCarries(Dictionary<string, double[]> source, double limit)
        {
            var result = new Dictionary<string, double[]>(source.Count);
            foreach (var species in source)
            {
                RequireBoundedMigration(!string.IsNullOrEmpty(species.Key) && species.Value != null
                    && species.Value.Length == Grilles.Length
                    && species.Value.All(v => v >= 0 && v <= limit && double.IsFinite(v)),
                    "invalid grille species carry");
                result.Add(species.Key, (double[])species.Value.Clone());
            }
            return result;
        }

        private static void RequireBoundedMigration(bool ok, string reason)
        {
            if (!ok) throw new InvalidOperationException("Bounded duct migration: " + reason);
        }
    }
}
#endif
