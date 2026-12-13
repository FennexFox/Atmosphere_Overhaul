#if AO_B10_BOUNDED && AO_B10_INTERVAL
using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Security.Cryptography;
using Verse;

namespace AtmosphereOverhaul.RimWorld
{
    public sealed partial class AtmosphereMapComponent
    {
        private const string IntervalTag = "aoDuctInterval", TrialKey = "b10-partial";
        private const int TrialCell = 2346;
        private const float Heat = .125f, Water = .03125f, HeatRate = .03125f, WaterRate = .015625f;
        private string intervalSaved;
        private bool partialCapture;
        private int trialSource, inputStage;
        private float heatBase, waterBase, heatDrained, waterDrained, heatApplied, waterApplied;
        private float heatAtWorker, waterAtWorker;

        private void PrepareIntervalTrial(bool restore)
        {
            B07bNeed(Find.TickManager.Paused && terminalCheckpoint==this && !IndependentCheckpoint &&
                checkpointTick==CurrentGameTick && checkpointTick>1 && checkpointTick%6==1 &&
                map.uniqueID==0 && AtmosphereOverhaulSettings.SimulationIntervalTicks==6 &&
                ductNetwork.Grilles[0].Port==TrialCell &&
                engine.ObstacleMask[TrialCell]>0 && !partialRestored && partialAnchor==-1 &&
                (restore ? B07bRequest("B10_RESUME")=="1" && intervalSaved!=null
                    : partialCapture && partialCollected && partialPauseTick==checkpointTick &&
                      partialPauseLaunchTick==checkpointTick-1 && lastSynchronizedSimulationTick==partialPauseLaunchTick &&
                      intervalSaved==null), "partial clock, ownership or duplicate restore");
            partialAnchor=checkpointTick-1;
            var grille=ductGrilleComps[0].parent;
            B07bNeed(grille.Spawned && grille.Map==map && grille.thingIDNumber==ductNetwork.Grilles[0].Id &&
                grille.Position.z*engine.Width+grille.Position.x==TrialCell, "interval source owner");
            lock (continuousSourcesLock)
            lock (incomingDeltasLock)
            {
                B07bNeed(PartialOwnerReady() && continuousSources.Count==(restore ? 1 : 0),
                    "partial input owner, tasks or sources");
                if (incomingTemperatureDeltas==null) incomingTemperatureDeltas=new float[engine.Size];
                if (incomingMoistureDeltas==null) incomingMoistureDeltas=new float[engine.Size];
                B07bNeed(incomingTemperatureDeltas.Length==engine.Size && incomingMoistureDeltas.Length==engine.Size &&
                    incomingTemperatureDeltas.All(x=>x==0) && incomingMoistureDeltas.All(x=>x==0),
                    "unexpected accepted inputs");
                if (!restore)
                {
                    // Controlled inputs accepted after the last completed launch, before the save.
                    trialSource=RegisterContinuousSource(grille,TrialKey,TrialCell,
                        new AtmosphereSourceRates { TemperaturePerTick=HeatRate, MoisturePerTick=WaterRate });
                    EnqueueTemperatureExternalDelta(TrialCell,Heat);
                    EnqueueMoistureExternalDelta(TrialCell,Water);
                }
                var source=continuousSources.Values.Single();
                if (restore) trialSource=source.Id;
                B07bNeed(source.Id>0 && source.Id==trialSource && source.Owner==grille &&
                    source.SourceKey==TrialKey && source.CellIndex==TrialCell && source.LastAppliedTick==checkpointTick &&
                    source.PatchLastAppliedTick==checkpointTick && source.RatesPerTick.TemperaturePerTick==HeatRate &&
                    source.RatesPerTick.MoisturePerTick==WaterRate, "partial Scribe source");
                if (restore)
                {
                    B07bNeed(intervalSaved.Length<1100000, "interval size");
                    var bytes=Convert.FromBase64String(intervalSaved);
                    B07bNeed(RestorePartialWindow(bytes,checkpointTick) && !RestorePartialWindow(bytes,checkpointTick),
                        "interval restore rejected or applied twice");
                }
                else
                {
                    var bytes=CapturePartialWindow(checkpointTick,compact:true);
                    B07bNeed(bytes!=null, "unsupported partial input");
                    intervalSaved=Convert.ToBase64String(bytes);
                }
                CheckIntervalSnapshot();
            }
        }

        private void CheckIntervalSnapshot()
        {
            // Reproduce the original wire format even if a dense archive would
            // now qualify for compact writing. Always compare the complete bytes.
            var saved=Convert.FromBase64String(intervalSaved);
            bool compact=System.Buffers.Binary.BinaryPrimitives.ReadInt32LittleEndian(saved)==CompactPartialMagic;
            var bytes=CapturePartialWindow(checkpointTick,compact);
            B07bNeed(bytes!=null && Convert.ToBase64String(bytes)==intervalSaved &&
                incomingTemperatureDeltas[TrialCell]==Heat && incomingMoistureDeltas[TrialCell]==Water,
                "partial window changed");
        }

        // Record the real pending accumulators around the normal source methods.
        private void ObserveIntervalInput(int stage)
        {
            B07bNeed(inputStage+1==stage && CurrentGameTick==partialAnchor+PartialInterval &&
                resumeIdentity!=null && completedSteps==0 && !temporalPatchManager.Active,
                "interval drain ordering");
            var src=continuousSources[trialSource];
            float t=pendingTemperatureDeltas[TrialCell], m=pendingMoistureDeltas[TrialCell];
            if (stage==1)
            {
                B07bNeed(incomingTemperatureDeltas[TrialCell]==Heat && incomingMoistureDeltas[TrialCell]==Water &&
                    src.LastAppliedTick==checkpointTick, "pending input or cursor changed");
                heatBase=t; waterBase=m;
            }
            else if (stage==2)
            {
                B07bNeed(t==heatBase+Heat && m==waterBase+Water &&
                    incomingTemperatureDeltas[TrialCell]==0 && incomingMoistureDeltas[TrialCell]==0,
                    "one-shot merge");
                heatDrained=t; waterDrained=m;
            }
            else
            {
                B07bNeed(src.LastAppliedTick==CurrentGameTick && src.PatchLastAppliedTick==CurrentGameTick &&
                    src.LastApplicationDeltaTicks==5 && t==heatDrained+5*HeatRate && m==waterDrained+5*WaterRate,
                    "continuous cursor or merge");
                heatApplied=t; waterApplied=m;
            }
            inputStage=stage;
        }

        private void PublishIntervalReceipt(string root)
        {
            var bytes=Convert.FromBase64String(intervalSaved);
            string F(float x) => x.ToString("R",Inv);
            var rows=new List<string> {
                "schema=ao.b10.partial.v1", "anchor="+partialAnchor, "tick="+checkpointTick,
                "mapId="+map.uniqueID, "cell="+TrialCell, "source="+trialSource,
                "owner="+ductNetwork.Grilles[0].Id, "sha256="+Convert.ToHexString(SHA256.HashData(bytes)),
                "heat="+F(Heat), "moisture="+F(Water)
            };
            if (partialRestored)
            {
                B07bNeed(inputStage==4 && lastSimulationLaunchTick==partialAnchor+6 &&
                    lastCompletedSimulationElapsedGameTicks==6 && IsFinite(heatAtWorker) && IsFinite(waterAtWorker),
                    "partial receipt without a completed worker");
                rows.AddRange(new[] { "launch="+lastSimulationLaunchTick,
                    "elapsed="+continuousSources[trialSource].LastApplicationDeltaTicks,
                    "represented="+lastCompletedSimulationElapsedGameTicks,
                    "beforeHeat="+F(heatBase), "beforeMoisture="+F(waterBase),
                    "drainedHeat="+F(heatDrained), "drainedMoisture="+F(waterDrained),
                    "appliedHeat="+F(heatApplied), "appliedMoisture="+F(waterApplied),
                    "workerHeat="+F(heatAtWorker), "workerMoisture="+F(waterAtWorker) });
            }
            PublishDeliveryReceipt(Path.Combine(root,"b10-partial.txt"), rows.ToArray());
        }
    }
}
#endif
