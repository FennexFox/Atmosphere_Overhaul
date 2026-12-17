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
    public sealed partial class AtmosphereMapComponent : MapComponent
    {
        private readonly MapObstacleMaskBuilder maskBuilder;
        private readonly LocalAtmosphereSettings settings;
        private readonly object engineLock = new object();
        private readonly AtmosphereGasManager gasManager;
        internal AtmosphereGasManager GasManager { get { return gasManager; } }
        private LocalAtmosphereEngine engine;
        private Task simulationTask;
        private Task patchSimulationTask;
        private Exception simulationException;
        private Exception patchSimulationException;
        // Main-thread latch. No rollback, automatic resume, or save recovery.
        private Exception ordinaryCycleFailure;
#if RW17
        private BoundedDuctCycle boundedDuctCycle;
#endif
        private bool coarseSimulationPending;
        private int completedSteps;
        private bool ambientInitialized;
        private AtmosphereOverlayDrawer humidityOverlayDrawer;
        private AtmosphereOverlayDrawer airPressureOverlayDrawer;
        private AtmosphereOverlayDrawer windOverlayDrawer;
        private AtmosphereOverlayDrawer oxygenOverlayDrawer;
        private AtmosphereOverlayDrawer groundTemperatureOverlayDrawer;
        private AtmosphereOverlayDrawer feelsLikeTemperatureOverlayDrawer;
        private WindStreamlineRenderer windStreamlineRenderer;
        private WaterMistSectionRenderer waterMistRenderer;
        private ManagedGasRenderer managedGasRenderer;
        private TemporalPatchOverlayRenderer temporalPatchOverlayRenderer;
        private TemporalPatchMistRenderer temporalPatchMistRenderer;
        private float[] pendingTemperatureDeltas;
        private float[] pendingMoistureDeltas;
        private float[] pendingDivergenceDeltas;
        private float[] pendingExplosionVelocityX;
        private float[] pendingExplosionVelocityZ;
        private float[] globalSubstepGroundTemperatureDeltas;
        private float[] globalSubstepGroundMoistureDeltas;
        private readonly List<int> outdoorThermalSourceIndices = new List<int>();

        private float[] incomingTemperatureDeltas;

        private float[] incomingMoistureDeltas;
        private float[] incomingMistDeltas;
        private float[] incomingGroundTemperatureDeltas;
        private float[] incomingVelocityXDeltas;
        private float[] incomingVelocityZDeltas;
        private float[] incomingPressureDeltas;
        private float[] incomingOxygenDeltas;

        private float[] incomingExplosionVelocityX;
        private float[] incomingExplosionVelocityZ;
        private float[] incomingExplosionPressureResidue;
        private readonly object incomingDeltasLock = new object();
        private readonly AcousticAtmosphereLayer acousticLayer;
        private readonly WindStructuralLoad windLoad = new WindStructuralLoad();
        private readonly WindPassableLoad windPassables = new WindPassableLoad();
        private readonly WindLoadField windField = new WindLoadField();
        private readonly WindRoofLoad windRoofs = new WindRoofLoad();
        private readonly PlantWindSway plantSway = new PlantWindSway();
        internal PlantWindSway PlantSway { get { return plantSway; } }
        private readonly WindTransport windTransport = new WindTransport();
        internal WindTransport WindTransport { get { return windTransport; } }
        internal LocalAtmosphereSettings Settings { get { return settings; } }
        internal LocalAtmosphereEngine Engine { get { return engine; } }

        internal WindLoadField WindField { get { return windField; } }

        private readonly TemporalPatchManager temporalPatchManager;
        private volatile bool explosionSimulationRequested;
        private bool acousticHandoffStarted;
        private bool[] mistVisibilityActive;
        private bool[] mistDenseGameplayActive;

        private readonly Dictionary<int, ContinuousSource> continuousSources = new Dictionary<int, ContinuousSource>();
        private List<ContinuousSource> continuousSourcesForScribe;
        private readonly object continuousSourcesLock = new object();
        private int nextContinuousSourceId = 1;
        private Vector2 ambientWind;
        private int lastGlobalSampleQueryTick = int.MinValue;
        private bool hasCachedGlobalSample;
        private GlobalAtmosphereSample cachedGlobalSample;
        private bool masksDirty = true;
        private int lastSimulationLaunchTick = -1;
        private int lastSynchronizedSimulationTick = -1;
        private int pendingSimulationElapsedGameTicks;
        private int lastCompletedSimulationElapsedGameTicks;

        private const int LockFreePathIntervalThreshold = 15;
        private static bool UseLockFreePath
        {
            get { return AtmosphereOverhaulSettings.SimulationIntervalTicks <= LockFreePathIntervalThreshold; }
        }

        private float cachedLatitudeFactor = 1f;

        private float cachedLatitudeSin;
        private bool latitudeCached;
        private float pendingGroundSunPower;
        private float pendingMeanOutdoorTemperature = 20f;
        private bool groundTemperatureSeeded;

        private byte[] savedTemperatureBytes;
        private byte[] savedMoistureBytes;
        private byte[] savedMistBytes;
        private byte[] savedGroundTemperatureBytes;
        private byte[] savedOxygenBytes;
        private byte[] savedSealedPressureBytes;
        private byte[] savedPressureOddityBytes;
        private byte[] savedCompressibleBytes;

        private int lastPlantStatsRebuildTick = int.MinValue;
        private const int PlantStatsRebuildIntervalTicks = 600;

        private readonly Dictionary<Room, float> roomTempCache = new Dictionary<Room, float>();
        private readonly object roomTempCacheLock = new object();

        public AtmosphereMapComponent(Map map)
            : base(map)
        {
            maskBuilder = new MapObstacleMaskBuilder();
            gasManager = new AtmosphereGasManager(map);
            acousticLayer = new AcousticAtmosphereLayer(map.Size.x, map.Size.z);
            temporalPatchManager = new TemporalPatchManager(map.Size.x, map.Size.z);
            settings = new LocalAtmosphereSettings();
            settings.CopyFrom(LocalAtmosphereSettings.Default);
        }

        public int CompletedSteps
        {
            get { return completedSteps; }
        }

        public bool SimulationRunning
        {
            get { return (simulationTask != null && !simulationTask.IsCompleted)
                || (patchSimulationTask != null && !patchSimulationTask.IsCompleted); }
        }

        internal float MistReadoutMinimumDensity { get { return settings.MistRenderZeroDensity; } }

        internal int EngineSize { get { return engine != null ? engine.Size : 0; } }
        internal int EngineWidth { get { return engine != null ? engine.Width : 0; } }

        internal void EnsureInterfaceReady()
        {
            if (engine != null) return;
            lock (engineLock) EnsureEngine();
        }

        private static bool IsFinite(float value)
        {
            return !float.IsNaN(value) && !float.IsInfinity(value);
        }

        private static int CurrentGameTick
        {
            get { return Find.TickManager != null ? Find.TickManager.TicksGame : 0; }
        }

        private readonly int[] QueueValidIndicesScratch = new int[5];

        private readonly List<Room> PushHeatRoomsScratch = new List<Room>(8);

        private void EnsureIncomingTemperatureDeltaBufferLocked(int size)
        {
            if (incomingTemperatureDeltas == null || incomingTemperatureDeltas.Length != size)
            {
                incomingTemperatureDeltas = new float[size];
            }
        }

                internal bool ApplyRoomTemperatureWrite(Room room, float value, float maxDelta)
        {
            LocalAtmosphereEngine localEngine = engine;
            if (localEngine == null || room == null) return false;
            float[] mask = localEngine.ObstacleMask;
            if (mask == null) return false;
            float delta = value - GetAverageAuthoritativeTemperature(room);
            if (float.IsNaN(delta) || Mathf.Abs(delta) < 1e-4f) return false;
            delta = Mathf.Clamp(delta, -maxDelta, maxDelta);
            CellIndices cellIndices = map.cellIndices;
            lock (incomingDeltasLock)
            {
                EnsureIncomingTemperatureDeltaBufferLocked(mask.Length);
                float[] buffer = incomingTemperatureDeltas;
                foreach (IntVec3 c in room.Cells)
                {
                    int idx = cellIndices.CellToIndex(c);
                    if ((uint)idx >= (uint)buffer.Length || mask[idx] <= 0f) continue;
                    buffer[idx] += delta;
                    temporalPatchManager.RecordImpulse(CurrentGameTick, idx, temperature: delta);
                }
            }
            return true;
        }

                private bool vacuumSeedPending;
        private bool loadedFromSave, legacyLoadSeedPending;

        private AtmosphereRiskOverlayDrawer buildingRiskOverlayDrawer, roofRiskOverlayDrawer;
        private int lastRiskOverlayTick = -1000000;

        private float[] previousObstacleMask;

        private const float MaxPressureSourcePerCell = 160f;

    }
}
