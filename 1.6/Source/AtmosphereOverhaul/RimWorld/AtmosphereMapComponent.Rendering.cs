using System;
using System.Collections.Generic;
using System.Threading;
using System.Threading.Tasks;
using AtmosphereOverhaul.Gases;
using AtmosphereOverhaul.Debugging;
using HarmonyLib;
using RimWorld;
using AtmosphereOverhaul.Simulation;
using AtmosphereOverhaul.Simulation.Global;
using AtmosphereOverhaul.Simulation.Patches;
using UnityEngine;
using Verse;

namespace AtmosphereOverhaul.RimWorld
{
    public sealed partial class AtmosphereMapComponent
    {
                internal float WalkFactor(Pawn pawn, IntVec3 from, IntVec3 to)
        {
            return engine == null ? 1f : windTransport.WalkFactor(map, engine, temporalPatchManager, pawn, from, to, settings);
        }

        private void DrawActiveAtmosphereOverlays()
        {
            if (Find.ScreenshotModeHandler.Active)
            {
                return;
            }

            EnsureOverlayDrawers();

            if (AtmosphereOverlaySettings.ShowHumidityOverlay)
            {
                humidityOverlayDrawer.MarkForDraw();
            }

            if (AtmosphereOverlaySettings.ShowAirPressureOverlay)
            {
                airPressureOverlayDrawer.MarkForDraw();
            }

            if (AtmosphereOverlaySettings.ShowWindOverlay)
            {
                windOverlayDrawer.MarkForDraw();
            }

            if (AtmosphereOverlaySettings.ShowOxygenOverlay)
            {
                oxygenOverlayDrawer.MarkForDraw();
            }

            if (AtmosphereOverlaySettings.ShowGroundTemperatureOverlay)
            {
                groundTemperatureOverlayDrawer.MarkForDraw();
            }

            if (AtmosphereOverlaySettings.ShowFeelsLikeTemperatureOverlay)
            {
                feelsLikeTemperatureOverlayDrawer.MarkForDraw();
            }

            DrawSoilWaterOverlay();

            if (AtmosphereOverlaySettings.ShowStreamlineOverlay)
            {
                DrawWindStreamlines();
            }

            int riskTick = Find.TickManager != null ? Find.TickManager.TicksGame : 0;
            int riskInterval = Mathf.Max(1, settings != null ? settings.WindDamageCheckIntervalTicks : 30);
            bool riskRefresh = riskTick - lastRiskOverlayTick >= riskInterval || riskTick < lastRiskOverlayTick;
            if (riskRefresh) lastRiskOverlayTick = riskTick;
            if (AtmosphereOverlaySettings.ShowBuildingFailureRiskOverlay)
            {
                if (riskRefresh) buildingRiskOverlayDrawer.SetDirty();
                buildingRiskOverlayDrawer.MarkForDraw();
            }
            if (AtmosphereOverlaySettings.ShowRoofFailureRiskOverlay)
            {
                if (riskRefresh) roofRiskOverlayDrawer.SetDirty();
                roofRiskOverlayDrawer.MarkForDraw();
            }
            buildingRiskOverlayDrawer.Update();
            roofRiskOverlayDrawer.Update();

            DrawWaterMistLayer();
            if (Find.CameraDriver != null)
            {
                if (managedGasRenderer == null) managedGasRenderer = new ManagedGasRenderer(map);
                managedGasRenderer.Draw(gasManager, ClampViewRect(Find.CameraDriver.CurrentViewRect));
            }

            humidityOverlayDrawer.Update();
            airPressureOverlayDrawer.Update();
            windOverlayDrawer.Update();
            oxygenOverlayDrawer.Update();
            groundTemperatureOverlayDrawer.Update();
            feelsLikeTemperatureOverlayDrawer.Update();

            TemporalPatchSnapshot patch = temporalPatchManager.PublishedSnapshot;
            if (patch != null)
            {
                if (temporalPatchOverlayRenderer == null) temporalPatchOverlayRenderer = new TemporalPatchOverlayRenderer(map);
                TemporalPatchSnapshot previous = temporalPatchManager.PreviousPublishedSnapshot;
                int cadence = temporalPatchManager.ConfiguredSubstepTicks;
                if (AtmosphereOverlaySettings.ShowHumidityOverlay)
                    temporalPatchOverlayRenderer.Draw(AtmosphereOverlayLayer.Humidity, patch, previous, cadence);
                if (AtmosphereOverlaySettings.ShowAirPressureOverlay)
                    temporalPatchOverlayRenderer.Draw(AtmosphereOverlayLayer.AirPressure, patch, previous, cadence);
                if (AtmosphereOverlaySettings.ShowWindOverlay)
                    temporalPatchOverlayRenderer.Draw(AtmosphereOverlayLayer.Wind, patch, previous, cadence);
                if (AtmosphereOverlaySettings.ShowOxygenOverlay)
                    temporalPatchOverlayRenderer.Draw(AtmosphereOverlayLayer.Oxygen, patch, previous, cadence);
            }
        }

        private void DrawWindStreamlines()
        {
            float[] velocityX;
            float[] velocityZ;
            float[] obstacleMask;
            if (!TryGetWindSnapshotData(out velocityX, out velocityZ, out obstacleMask))
            {
                return;
            }

            if (windStreamlineRenderer == null)
            {
                windStreamlineRenderer = new WindStreamlineRenderer(map.Size.x, map.Size.z);
            }

            windStreamlineRenderer.PatchSnapshot = temporalPatchManager.PublishedSnapshot;
            windStreamlineRenderer.Fog = map.fogGrid;
            windStreamlineRenderer.PressureSnapshot = engine != null ? engine.PressureSnapshot : null;
            windStreamlineRenderer.PressureToPascals = AtmosphereColorUtility.CurrentSolverPressureToPascals();
            windStreamlineRenderer.Draw(velocityX, velocityZ, obstacleMask, Find.CameraDriver.CurrentViewRect);
        }

        private void DrawWaterMistLayer()
        {
            if (Find.CameraDriver == null)
            {
                return;
            }

            float[] mist;
            float[] obstacleMask;
            if (!TryGetMistSnapshotData(out mist, out obstacleMask))
            {
                return;
            }

            if (waterMistRenderer == null)
            {
                waterMistRenderer = new WaterMistSectionRenderer(map);
            }

            waterMistRenderer.Draw(
                mist,
                obstacleMask,
                ClampViewRect(Find.CameraDriver.CurrentViewRect),
                settings.MaxMistDensity,
                settings.MistRenderZeroDensity,
                settings.MistRenderFullDensity,
                temporalPatchManager.PublishedSnapshot != null
                    ? temporalPatchManager.PublishedSnapshot.Topology : null);
            TemporalPatchSnapshot patch = temporalPatchManager.PublishedSnapshot;
            if (patch != null)
            {
                if (temporalPatchMistRenderer == null) temporalPatchMistRenderer = new TemporalPatchMistRenderer(map);
                temporalPatchMistRenderer.Draw(patch, settings.MistRenderZeroDensity, settings.MistRenderFullDensity);
            }
        }

                internal float BuildingRiskAt(int index)
        {
            int tick = Find.TickManager != null ? Find.TickManager.TicksGame : 0;
            int interval = settings != null ? settings.WindDamageCheckIntervalTicks : 60;

            return Mathf.Max(Mathf.Max(windLoad.LoadAt(index, tick, interval), windPassables.LoadAt(index, tick, interval)),
                FacilityRiskAt(index, tick));
        }

                internal float StructureLoadAt(IntVec3 cell)
        {
            if (settings == null) return -1f;
            int index = map.cellIndices.CellToIndex(cell);
            int tick = Find.TickManager != null ? Find.TickManager.TicksGame : 0;
            int interval = settings.WindDamageCheckIntervalTicks;
            return Mathf.Max(windLoad.LoadAt(index, tick, interval), windPassables.LoadAt(index, tick, interval));
        }

                internal float RoofRiskAt(int index)
        {
            int tick = Find.TickManager != null ? Find.TickManager.TicksGame : 0;
            int interval = settings != null ? settings.WindDamageCheckIntervalTicks : 60;
            return windRoofs.RiskAt(map, index, tick, interval);
        }

        private void EnsureOverlayDrawers()
        {
            if (buildingRiskOverlayDrawer == null) buildingRiskOverlayDrawer = new AtmosphereRiskOverlayDrawer(map, this, false);
            if (roofRiskOverlayDrawer == null) roofRiskOverlayDrawer = new AtmosphereRiskOverlayDrawer(map, this, true);
            if (humidityOverlayDrawer == null)
            {
                humidityOverlayDrawer = new AtmosphereOverlayDrawer(map, this, AtmosphereOverlayLayer.Humidity);
            }

            if (airPressureOverlayDrawer == null)
            {
                airPressureOverlayDrawer = new AtmosphereOverlayDrawer(map, this, AtmosphereOverlayLayer.AirPressure);
            }

            if (windOverlayDrawer == null)
            {
                windOverlayDrawer = new AtmosphereOverlayDrawer(map, this, AtmosphereOverlayLayer.Wind);
            }

            if (feelsLikeTemperatureOverlayDrawer == null)
            {
                feelsLikeTemperatureOverlayDrawer = new AtmosphereOverlayDrawer(map, this, AtmosphereOverlayLayer.FeelsLikeTemperature);
            }

            if (groundTemperatureOverlayDrawer == null)
            {
                groundTemperatureOverlayDrawer = new AtmosphereOverlayDrawer(map, this, AtmosphereOverlayLayer.GroundTemperature);
            }

            if (oxygenOverlayDrawer == null)
            {
                oxygenOverlayDrawer = new AtmosphereOverlayDrawer(map, this, AtmosphereOverlayLayer.Oxygen);
            }
        }

        private void SetOverlayDrawersDirty()
        {

            if (Find.PlaySettings != null && Find.PlaySettings.showTemperatureOverlay && map != null && map == Find.CurrentMap
                && map.mapTemperature != null)
                map.mapTemperature.Drawer.SetDirty();
            if (feelsLikeTemperatureOverlayDrawer != null)
            {
                feelsLikeTemperatureOverlayDrawer.SetDirty();
            }
            if (groundTemperatureOverlayDrawer != null)
            {
                groundTemperatureOverlayDrawer.SetDirty();
            }
            if (humidityOverlayDrawer != null)
            {
                humidityOverlayDrawer.SetDirty();
            }

            if (airPressureOverlayDrawer != null)
            {
                airPressureOverlayDrawer.SetDirty();
            }

            if (windOverlayDrawer != null)
            {
                windOverlayDrawer.SetDirty();
            }

            if (oxygenOverlayDrawer != null)
            {
                oxygenOverlayDrawer.SetDirty();
            }

            if (waterMistRenderer != null)
            {
                waterMistRenderer.SetDirty();
            }
        }

        private void ApplyWaterMistPawnEffects()
        {
            lock (engineLock)
            {
                EnsureEngine();
                float threshold = settings.MaxMistDensity * settings.DenseMistThoughtThresholdRatio;
                ApplyMistToPawns(engine.MistSnapshot, temporalPatchManager.PublishedSnapshot, threshold,
                    threshold * Mathf.Clamp01(settings.MistGameplayReleaseRatio));
            }
        }

        private void ApplyMistToPawns(float[] mist, TemporalPatchSnapshot patch, float threshold, float releaseThreshold)
        {
            if (mist == null || mist.Length == 0 || threshold <= 0f) return;
            EnsureMistGameplayStateBuffers(mist.Length);
            IReadOnlyList<Pawn> pawns = map.mapPawns.AllPawnsSpawned;
            for (int i = 0; i < pawns.Count; i++)
            {
                Pawn pawn = pawns[i];
                if (pawn == null || pawn.Dead || !pawn.Spawned || pawn.needs == null || pawn.needs.mood == null || pawn.needs.mood.thoughts == null)
                {
                    continue;
                }

                int index = map.cellIndices.CellToIndex(pawn.Position);
                if (index < 0 || index >= mist.Length)
                {
                    continue;
                }

                float cellMist = mist[index];
                // Preserve the existing zero on a temporal lookup miss.
                TemporalPatchManager.TryGetMist(patch, index, cellMist, out cellMist);
                bool active = UpdateHysteresis(
                    mistDenseGameplayActive[index], cellMist, threshold, releaseThreshold);
                mistDenseGameplayActive[index] = active;
                if (!active) continue;

                pawn.needs.mood.thoughts.memories.TryGainMemory(ThoughtMaker.MakeThought(ThoughtDefOf.SoakingWet, 0));
            }
        }
    }
}
