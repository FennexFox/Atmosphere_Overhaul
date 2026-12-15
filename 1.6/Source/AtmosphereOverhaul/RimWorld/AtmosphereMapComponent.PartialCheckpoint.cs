#if AO_B10_BOUNDED && AO_B10_INTERVAL
using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Security.Cryptography;
using Verse;

namespace AtmosphereOverhaul.Simulation
{
    public sealed partial class LocalAtmosphereEngine
    {
        internal float PausedOxygenResidual(int cell, bool scratch=false) =>
            (scratch ? oxygenResidualWrite : oxygenResidual)?[cell] ?? 0f;

        internal bool PausedOxygenShape() => Oxygen?.Read?.Length==Size &&
            ((oxygenResidual==null && oxygenResidualWrite==null) ||
             (oxygenResidual?.Length==Size && oxygenResidualWrite?.Length==Size && oxygenResidual!=oxygenResidualWrite));

        internal void InstallPausedOxygen(float[] live,float[] scratch)
        {
            oxygenResidual=live;
            oxygenResidualWrite=scratch;
        }
    }
}

namespace AtmosphereOverhaul.RimWorld
{
    public sealed partial class AtmosphereMapComponent
    {
        private const string IntervalTag = "aoDuctInterval", TrialKey = "b10-partial";
        // Bind on the main thread before any worker can sample the partial input.
        private int trialCell = -1;
        private const float Heat = .125f, Water = .03125f, HeatRate = .03125f, WaterRate = .015625f;
        private string intervalSaved;
        private bool partialCapture;
        private int trialSource, inputStage;
        private string[] incomingReceipt;
        private int residualCells;
        private byte[] restoredOxygenHash;
        private bool hadStaleSeed, hadLegacySeed;
        private int restoredAirCells;

        // Early field access can arm new-map seeding before FinalizeInit restores
        // the saved map. Only a complete isolated checkpoint owns both fields.
        private bool BindSavedAirFields()
        {
            bool fromSave = false;
#if AO_B10_RECOVERY
            fromSave = recoveryLoadPending;
#endif
            if (!fromSave && (intervalSaved==null || !loadedFromSave || checkpointRead!=1 || (!BranchGasCheckpoint && !PendingTrial))) return false;
            if (intervalSaved == null || !loadedFromSave || checkpointRead != 1)
                throw new InvalidOperationException("Missing recovery interval.");
            string saved = intervalSaved;
#if AO_B10_RECOVERY
            if (fromSave || PendingTrial)
            {
                int start = saved.IndexOf('|', 3) + 1;
                int end = saved.IndexOf('|', start);
                B07bNeed((fromSave || B07bRequest("B10_SAVE") == "Restore") && saved.StartsWith("R2|", StringComparison.Ordinal) &&
                    start > 4 && end > start && end - start < 1100000, "pending air window");
                saved = saved.Substring(start, end - start);
            }
#endif
            B07bNeed(saved.Length<1100000,"interval length");
            byte[] bytes=Convert.FromBase64String(saved);
            if (bytes.Length<4 || BitConverter.ToInt32(bytes,0)!=ResidualMagic)
            {
                if (fromSave) throw new InvalidOperationException("Invalid recovery air window.");
                return false;
            }
            B07bNeed(bytes.Length>=80 && bytes.Length<=750113 && !vacuumSeedPending &&
                savedTemperatureBytes?.Length==engine.Size*2 && savedOxygenBytes?.Length==engine.Size &&
                SHA256.HashData(bytes.AsSpan(0,bytes.Length-32)).AsSpan().SequenceEqual(bytes.AsSpan(bytes.Length-32)),
                "incomplete paused air fields");
            int length=BitConverter.ToInt32(bytes,4);
            restoredOxygenHash=SHA256.HashData(savedOxygenBytes);
            B07bNeed(length>=4 && length<=bytes.Length-80 &&
                bytes.AsSpan(8+length,32).SequenceEqual(restoredOxygenHash), "saved oxygen bytes changed");
            hadStaleSeed=staleAirSeedPending;
            hadLegacySeed=legacyLoadSeedPending;
            staleAirSeedPending=false;
            legacyLoadSeedPending=false;
            return true;
        }

        private void CheckSavedAirFields(float[] temperature)
        {
            B07bNeed(restoredOxygenHash.SequenceEqual(SHA256.HashData(engine.Oxygen.Read)),
                "oxygen changed during map rebuild");
            for (int i=0;i<engine.Size;i++)
            {
                if (engine.ObstacleMask[i]<=0f) continue;
                B07bNeed(Bits(temperature[i])==Bits(engine.Temperature.Read[i]),"active temperature changed during map rebuild");
                restoredAirCells++;
            }
        }

        private string DescribeIntervalRefusal(byte[] bytes)
        {
            if (bytes.Length<80 || BitConverter.ToInt32(bytes,0)!=ResidualMagic) return "interval input";
            int length=BitConverter.ToInt32(bytes,4);
            if (length<28+PartialMaskByteCount || length>bytes.Length-80) return "interval length";
            string actual=Convert.ToHexString(SHA256.HashData(engine.Oxygen.Read));
            string expected=Convert.ToHexString(bytes.AsSpan(8+length,32));
            if (!engine.PausedOxygenShape()) return "oxygen shape";
            int mask=Enumerable.Range(0,PartialMaskByteCount).FirstOrDefault(i=>bytes[36+i]!=PartialMaskBits(8*i),-1);
            int live=Enumerable.Range(0,engine.Size).Count(i=>Bits(engine.PausedOxygenResidual(i))!=0);
            int border=Enumerable.Range(0,engine.Size).Count(i=>OxygenBorder(i) && Bits(engine.PausedOxygenResidual(i,true))!=0);
            return $"oxygen expected={expected} live={actual} residuals={live}/{border} maskByte={mask} "+
                $"inputs={PartialRefusal(checkpointTick) ?? "clear"} points={pendingPointVolumes.Count}";
        }
        private float[] savedOxygenQueue, expectedResidual;
        private OxygenOperation[] savedOxygenOperations;
        private byte[] expectedPercent;
        private KeyValuePair<int,float>[] pointInputs;
        private float[] expectedWater, expectedHeat, expectedMist;
        private float heatBase, waterBase, heatDrained, waterDrained, heatApplied, waterApplied;
        private float heatAtWorker, waterAtWorker;

        private void PrepareIntervalTrial(bool restore)
        {
            bool branch = BranchGasCheckpoint;
            B07bNeed(trialCell==-1 && (!IndependentCheckpoint || (branch && checkpointTick==901)),
                "partial fixture or duplicate owner");
            trialCell = branch ? 2323 : 2346;
            B07bNeed(Find.TickManager.Paused && terminalCheckpoint==this &&
                checkpointTick==CurrentGameTick && checkpointTick>1 && checkpointTick%6==1 &&
                map.uniqueID==0 && AtmosphereOverhaulSettings.SimulationIntervalTicks==6 &&
                ductNetwork.Grilles[0].Port==trialCell &&
                engine.ObstacleMask[trialCell]>0 && !partialRestored && partialAnchor==-1 &&
                (restore ? B07bRequest("B10_RESUME")=="1" && intervalSaved!=null
                    : partialCapture && partialCollected && partialPauseTick==checkpointTick &&
                      partialPauseLaunchTick==checkpointTick-1 && lastSynchronizedSimulationTick==partialPauseLaunchTick &&
                      intervalSaved==null), "partial clock, ownership or duplicate restore");
            partialAnchor=checkpointTick-1;
            var grille=ductGrilleComps[0].parent;
            B07bNeed(grille.Spawned && grille.Map==map && grille.thingIDNumber==ductNetwork.Grilles[0].Id &&
                grille.Position.z*engine.Width+grille.Position.x==trialCell, "interval source owner");
            lock (continuousSourcesLock)
            lock (incomingDeltasLock)
            {
                B07bNeed(PartialOwnerReady() && continuousSources.Count==(restore ? 1 : 0),
                    "partial input owner, tasks or sources");
                if (incomingTemperatureDeltas==null) incomingTemperatureDeltas=new float[engine.Size];
                if (incomingMoistureDeltas==null) incomingMoistureDeltas=new float[engine.Size];
                // Inspect all pre-existing channels before registering the controlled source.
                string refusal=PartialRefusal(checkpointTick,branch);
                bool requireEmpty=restore || !branch;
                if (refusal!=null || (requireEmpty ?
                        incomingTemperatureDeltas.Any(x=>Bits(x)!=0) || incomingMoistureDeltas.Any(x=>Bits(x)!=0) ||
                        (incomingOxygenDeltas!=null && incomingOxygenDeltas.Any(x=>Bits(x)!=0)) ||
                        incomingOxygenOperations?.Count>0 :
                        Bits(incomingTemperatureDeltas[trialCell])!=0 || Bits(incomingMoistureDeltas[trialCell])!=0))
                {
                    string Describe(float[] values)
                    {
                        int first=Array.FindIndex(values,v=>v!=0);
                        return first<0 ? "empty" : $"{values.Count(v=>v!=0)} first={first} value={values[first]:R}";
                    }
                    throw new InvalidOperationException($"Pre-existing inputs: heat={Describe(incomingTemperatureDeltas)} " +
                        $"water={Describe(incomingMoistureDeltas)} refusal={refusal ?? "none"}");
                }
                if (!restore)
                {
                    // Controlled inputs accepted after the last completed launch, before the save.
                    trialSource=RegisterContinuousSource(grille,TrialKey,trialCell,
                        new AtmosphereSourceRates { TemperaturePerTick=HeatRate, MoisturePerTick=WaterRate });
                    EnqueueTemperatureExternalDelta(trialCell,Heat);
                    EnqueueMoistureExternalDelta(trialCell,Water);
                }
                var source=continuousSources.Values.Single();
                if (restore) trialSource=source.Id;
                B07bNeed(source.Id>0 && source.Id==trialSource && source.Owner==grille &&
                    source.SourceKey==TrialKey && source.CellIndex==trialCell && source.LastAppliedTick==checkpointTick &&
                    source.PatchLastAppliedTick==checkpointTick && source.RatesPerTick.TemperaturePerTick==HeatRate &&
                    source.RatesPerTick.MoisturePerTick==WaterRate, "partial Scribe source");
                if (restore)
                {
                    B07bNeed(intervalSaved.Length<1100000, "interval size");
                    var bytes=Convert.FromBase64String(intervalSaved);
                    if (bytes.Length>=4 && BitConverter.ToInt32(bytes,0)==ResidualMagic)
                        B07bNeed(restoredOxygenHash!=null && restoredAirCells>0, "missing paused air field owner");
                    if (!RestorePartialWindow(bytes,checkpointTick,branch))
                        throw new InvalidOperationException("Interval restore rejected: "+DescribeIntervalRefusal(bytes));
                    B07bNeed(!RestorePartialWindow(bytes,checkpointTick,branch),"interval applied twice");
                }
                else
                {
                    var bytes=CapturePartialWindow(checkpointTick,compact:true,allowAmbient:branch,withResiduals:branch);
                    if (bytes==null) throw new InvalidOperationException("Unsupported partial input: " + (PartialRefusal(checkpointTick,branch) ?? "compact capacity"));
                    intervalSaved=Convert.ToBase64String(bytes);
                }
                CheckIntervalSnapshot();
                if (branch)
                {
                    // Read back the actual queues independently of their sparse representation.
                    var oxygen=incomingOxygenDeltas ?? new float[engine.Size];
                    B07bNeed(BitConverter.IsLittleEndian, "incoming byte order");
                    int Count(float[] field) => field.Count(v=>Bits(v)!=0);
                    residualCells=Enumerable.Range(0,engine.Size).Count(i=>engine.PausedOxygenResidual(i)!=0f);
                    if (restore)
                    {
                        savedOxygenQueue = (float[])oxygen.Clone();
                        savedOxygenOperations = incomingOxygenOperations?.ToArray() ?? Array.Empty<OxygenOperation>();
                    }
                    incomingReceipt=new[] { "schema=ao.b10.incoming.v1",
                        "heatCells="+Count(incomingTemperatureDeltas), "moistureCells="+Count(incomingMoistureDeltas),
                        "oxygenCells="+Count(oxygen), "oxygenSha256="+Convert.ToHexString(
                            SHA256.HashData(System.Runtime.InteropServices.MemoryMarshal.AsBytes(oxygen.AsSpan()))) };
                }
            }
        }

        private void CheckIntervalSnapshot()
        {
            // Reproduce the original wire format even if a dense archive would
            // now qualify for compact writing. Always compare the complete bytes.
            var saved=Convert.FromBase64String(intervalSaved);
            int magic=System.Buffers.Binary.BinaryPrimitives.ReadInt32LittleEndian(saved);
            bool compact = IsCompactPartialMagic(magic) || magic == ResidualMagic;
            var bytes=CapturePartialWindow(checkpointTick,compact,BranchGasCheckpoint,magic==ResidualMagic);
            B07bNeed(bytes!=null && Convert.ToBase64String(bytes)==intervalSaved &&
                incomingTemperatureDeltas[trialCell]==Heat && incomingMoistureDeltas[trialCell]==Water,
                "partial window changed");
        }

        private void CheckPreparedPoints()
        {
            if (pointInputs==null) return;
            B07bNeed(pointInputs.Length==preparedPointCells.Length && pointInputs.Length==preparedPointVolumes.Length,
                "partial point count");
            for (int k=0;k<pointInputs.Length;k++)
                B07bNeed(pointInputs[k].Key==preparedPointCells[k] && Bits(pointInputs[k].Value)==Bits(preparedPointVolumes[k]),
                    "partial point volumes or order");
        }

        // This witness runs only on the isolated first resumed preparation.
        private void CheckAmbientDrain(int stage)
        {
            if (stage==1)
            {
                pointInputs=pendingPointVolumes.ToArray();
                expectedWater=new float[engine.Size];
                expectedHeat=new float[engine.Size];
                expectedMist=new float[engine.Size];
                expectedPercent=new byte[engine.Size];
                expectedResidual=new float[engine.Size];
                B07bNeed((incomingOxygenOperations?.Count ?? 0) == savedOxygenOperations.Length &&
                    (savedOxygenOperations.Length == 0 || savedOxygenOperations.SequenceEqual(incomingOxygenOperations)),
                    "ordered oxygen queue changed");
            }
            else B07bNeed(!(incomingOxygenOperations?.Count > 0), "ordered oxygen queue was not drained");

            void ExpectOxygen(int cell, float value)
            {
                float clamped = Math.Clamp(value, 0f, 100f);
                expectedPercent[cell] = (byte)Math.Round(clamped, MidpointRounding.ToEven);
                expectedResidual[cell] = clamped - expectedPercent[cell];
            }

            for (int i=0; i<engine.Size; i++)
            {
                float queued=incomingOxygenDeltas?[i] ?? 0f;
                float residual=engine.PausedOxygenResidual(i);
                byte percent=engine.Oxygen.Read[i];
                if (stage==1)
                {
                    float mist=incomingMistDeltas?[i] ?? 0f;
                    expectedMist[i]=mist==0f ? engine.Mist.Read[i] : Math.Max(0f,engine.Mist.Read[i]+mist);
                    expectedWater[i]=pendingMoistureDeltas[i]+incomingMoistureDeltas[i];
                    expectedHeat[i]=pendingTemperatureDeltas[i]+incomingTemperatureDeltas[i];
                    B07bNeed(Bits(queued)==Bits(savedOxygenQueue[i]) && IsFinite(residual), "oxygen queue changed");
                    expectedPercent[i]=percent;
                    expectedResidual[i]=residual;
                    if (queued!=0f) ExpectOxygen(i, percent + residual + queued);
                }
                else B07bNeed(queued==0f && percent==expectedPercent[i] && Bits(residual)==Bits(expectedResidual[i]) &&
                    (incomingMistDeltas?[i] ?? 0f)==0f && (incomingMixWeight?[i] ?? 0f)==0f &&
                    (incomingMixHeat?[i] ?? 0f)==0f && engine.Mist.Read[i]==expectedMist[i] &&
                    incomingMoistureDeltas[i]==0f && incomingTemperatureDeltas[i]==0f &&
                    pendingMoistureDeltas[i]==expectedWater[i] && pendingTemperatureDeltas[i]==expectedHeat[i],
                    "ambient drain or residual changed");
            }
            if (stage != 1) return;
            foreach (var operation in savedOxygenOperations)
            {
                int cell = operation.Cell;
                float current = expectedPercent[cell] + expectedResidual[cell];
                if (operation.Fraction == 0f) ExpectOxygen(cell, current + operation.Value);
                else if (operation.Fraction == 1f) ExpectOxygen(cell, operation.Value);
                else ExpectOxygen(cell, current + (operation.Value - current) * operation.Fraction);
            }
        }

        // Record the real pending accumulators around the normal source methods.
        private void ObserveIntervalInput(int stage)
        {
            B07bNeed(inputStage+1==stage && CurrentGameTick==partialAnchor+PartialInterval &&
                resumeIdentity!=null && completedSteps==0 && !temporalPatchManager.Active,
                "interval drain ordering");
            if (savedOxygenQueue!=null && stage<=2) CheckAmbientDrain(stage);
            var src=continuousSources[trialSource];
            float t=pendingTemperatureDeltas[trialCell], m=pendingMoistureDeltas[trialCell];
            if (stage==1)
            {
                B07bNeed(incomingTemperatureDeltas[trialCell]==Heat && incomingMoistureDeltas[trialCell]==Water &&
                    src.LastAppliedTick==checkpointTick, "pending input or cursor changed");
                heatBase=t; waterBase=m;
            }
            else if (stage==2)
            {
                B07bNeed(t==heatBase+Heat && m==waterBase+Water &&
                    incomingTemperatureDeltas[trialCell]==0 && incomingMoistureDeltas[trialCell]==0,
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

        private void PublishIntervalReceipt(string root, List<string> published = null)
        {
            var bytes=Convert.FromBase64String(intervalSaved);
            string F(float x) => x.ToString("R",Inv);
            var rows=new List<string> {
                "schema=ao.b10.partial.v1", "anchor="+partialAnchor, "tick="+checkpointTick,
                "mapId="+map.uniqueID, "cell="+trialCell, "source="+trialSource,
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
            if (incomingReceipt!=null)
            {
                if (partialRestored && restoredOxygenHash!=null)
                    PublishDeliveryReceipt(Path.Combine(root,"b10-air-fields.txt"), new[] {
                        "staleSeed="+hadStaleSeed, "legacySeed="+hadLegacySeed, "activeCells="+restoredAirCells,
                        "oxygenSha256="+Convert.ToHexString(restoredOxygenHash) }, published);
                PublishDeliveryReceipt(Path.Combine(root,"b10-oxygen.txt"), new[] {
                    "residualCellsAtCut="+residualCells, "drainCheckedCells="+(partialRestored ? engine.Size : 0) }, published);
                PublishDeliveryReceipt(Path.Combine(root,"b10-incoming.txt"), incomingReceipt, published);
            }
            PublishDeliveryReceipt(Path.Combine(root,"b10-partial.txt"), rows.ToArray(), published);
        }
    }
}
#endif
