#if AO_B10_BOUNDED
using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using AtmosphereOverhaul.Simulation;

namespace AtmosphereOverhaul.RimWorld
{
    public sealed partial class AtmosphereMapComponent
    {
        private bool IsBoundedSplitReplay() =>
            autoFixture?.Name == "B" && autoFixture.Partitioned && !autoFixture.IndependentLayout &&
            B07bRequest("B10_SCHEDULE") == "BoundedInterior" && B07bRequest("B10_MIC_INTERVAL") == "" &&
            B07bRequest("B10_MIC_TIMING") == "" && B07bRequest("FAN_SCHEDULE") == "0:0" &&
            B07bRequest("VENT_SCHEDULE") == "0:0" && B07bRequest("DOOR_SCHEDULE") == "0:0" &&
            B07bRequest("GRILLE_PORT") == "insideA" && B07bRequest("GRILLE_SCHEDULE") == "0:1" &&
            B07bRequest("DUCT_SCHEDULE") == "0:1,10:0,30:1";

        // R08 owns the edit under engineLock. Build and validate the entire
        // transfer before issuing the world command. A command or registry
        // mismatch terminates this isolated run without a Legacy retry.
        private DuctNetwork StageFixtureSplit(int completed, bool connected)
        {
            var old = ductNetwork;
            B07bNeed(b10BoundedSplit && regressionOwner == this && old != null && old == fixtureFanNetwork
                && !ductTopologyDirty && completed == (connected ? 30 : 10)
                && !old.HasFanMomentum && ductFanComps.Length == 1 && ductFanComps[0].EffectiveSpeed == 0f,
                "unexpected split owner or fan");
            ValidateFixtureTopology();
            CheckSplitRegistry(old);
            int cell = FixtureIndex(autoFixture.SplitDuct);
            var cells = new List<int>(old.NodeCell);
            var layers = new List<byte>(old.NodeLayer);
            if (connected)
            {
                cells.Add(cell);
                layers.Add(DuctNetwork.LayerCommon);
            }
            else
            {
                int index = old.NodeOf(cell, false);
                B07bNeed(index >= 0, "missing split node");
                cells.RemoveAt(index);
                layers.RemoveAt(index);
            }
            var next = new DuctNetwork(old.Width, old.Height, cells, old.Grilles, old.Fans, layers);
            var receipt = old.StageBoundedSingleNodeMigration(next, cell, true, i =>
            {
                int sample = OpenSampleCell(i);
                if (sample < 0) return null;
                return (engine.Temperature.Read[sample], engine.Moisture.Read[sample], engine.Oxygen.Read[sample]);
            });
            var delta = connected ? receipt.Added : receipt.Removed;
            B07bNeed(delta != null && delta.Cell == cell && receipt.SurvivingNodes == 41 && receipt.SurvivingChains == 1 &&
                next.GrilleComponent.SequenceEqual(connected ? new[] {0,0,0,0} : new[] {0,0,1,1}),
                "unexpected split support");
            string species = string.Join("|", delta.SpeciesMass.OrderBy(p => p.Key)
                .Select(p => p.Key + "=" + p.Value.ToString("R", Inv)));
            File.AppendAllText(Path.Combine(regressionRun.Directory, "b10-split-stage.csv"),
                string.Format(Inv, "{0},{1},{2},{3},{4},{5},{6:R},{7:R},{8:R},{9:R},{10:R},{11:R},{12:R},{13}\n",
                    completed, connected ? "added" : "removed", delta.Cell, delta.Layer, receipt.SurvivingNodes,
                    receipt.SurvivingChains, delta.Temperature, delta.Vapor, delta.Mist, delta.Oxygen,
                    delta.PressureAbs, delta.Amount, delta.AmountReference, species));
            return next;
        }

        private void CheckSplitRegistry(DuctNetwork graph)
        {
            B07bNeed(simulationTask == null && patchSimulationTask == null && gasManager.B07bPendingTask == null
                && !gasManager.HasPendingDuctGas && gasManager.Ducts == ductNetwork && ductNetwork == fixtureFanNetwork
                && !ductNetwork.Prepared && ductCowls.Count == 0 && ductGrilleComps.SequenceEqual(ductGrilles)
                && ductFanComps.SequenceEqual(ductFans) && ductNodes.Count == graph.NodeCount, "unsettled split registry");
            var seen = new HashSet<int>();
            foreach (var item in ductNodes)
            {
                var thing = item.parent;
                int at = graph.NodeOf(thing.Position.z * graph.Width + thing.Position.x, false);
                B07bNeed(thing.Spawned && thing.Map == map && at >= 0 && graph.NodeLayer[at] == item.Layer
                    && seen.Add(at), "split registry node identity");
            }
            for (int g = 0; g < graph.Grilles.Length; g++)
            {
                var grille = ductGrilleComps[g];
                var port = grille.parent.Position;
                var duct = grille.DuctCell;
                var spec = graph.Grilles[g];
                B07bNeed(grille.parent.Spawned && grille.parent.Map == map && grille.parent.thingIDNumber == spec.Id
                    && grille.Props.floor && !grille.UsesHiddenGrid && port.z * graph.Width + port.x == spec.Port
                    && duct.z * graph.Width + duct.x == spec.Duct, "split grille identity");
            }
            var fan = ductFanComps[0];
            var position = fan.parent.Position;
            var dir = fan.parent.Rotation.FacingCell;
            var known = graph.Fans[0];
            B07bNeed(fan.parent.Spawned && fan.parent.Map == map && fan.parent.thingIDNumber == known.Id
                && !fan.UsesHiddenGrid && position.z * graph.Width + position.x == known.Cell
                && dir.x == known.DirX && dir.z == known.DirZ && fan.EffectiveSpeed == 0f, "split fan identity");
        }

        private void PublishFixtureSplit(DuctNetwork next)
        {
            CheckSplitRegistry(next);
            // The live trial independently checks the two ownership ledgers
            // against the old graph before dropping its last map reference.
            foreach (var ledgers in new[] { (ductNetwork.GasTakeCarry, next.GasTakeCarry),
                                          (ductNetwork.GasGiveCarry, next.GasGiveCarry) })
            {
                B07bNeed(ledgers.Item1.Count == ledgers.Item2.Count, "split species set");
                foreach (var pair in ledgers.Item1)
                    B07bNeed(ledgers.Item2.TryGetValue(pair.Key, out var values)
                        && !ReferenceEquals(values, pair.Value) && values.SequenceEqual(pair.Value), "split carry");
            }
            preparedDucts = null;
            gasManager.Ducts = ductNetwork = next;
            ductTopologyDirty = false;
        }
    }
}
#endif
