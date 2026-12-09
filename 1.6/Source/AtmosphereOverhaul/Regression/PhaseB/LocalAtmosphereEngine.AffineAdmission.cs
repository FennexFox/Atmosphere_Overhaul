using System;
using System.IO;
using AtmosphereOverhaul.RimWorld;

namespace AtmosphereOverhaul.Simulation
{
    public sealed partial class LocalAtmosphereEngine
    {
        // Explicit measurement-only protocol. RhsOnly is the existing diagnostic
        // carrier, as in B03b; the actual B04 block and coarse schedule is separate.
        private static bool B06VentTrial => B04Field("B04_AFFINE", "v3-b06-vent");
        private static bool B06FanLongTrial => B06VentTrial && B04Field("B04_ARM","FanLong");
        private static bool B06VentAggregateTrial => B06VentTrial && (B04Field("B04_ARM","OpenAggregate") || B04Field("B04_ARM","CycleAggregate"));
        private bool B04Requested => (B04Field("B04_AFFINE", "v1") || B04Field("B04_AFFINE", "v2") || B06VentTrial)
            && (ActiveCoupledDiagnosticsIdentity != null || ActiveRegressionSolveTrace != null);
        private bool B04ActiveRequested => B04Requested && GuardedPortRequest("B04_ARM") != "R09";
        private const double B04FirstTrialPressurePa = 500d, B04FlowLimitQ = 40d, B04TransportLimitQ = 4d;
        // 0013 direct reference exceeded the first-trial screen on a closed
        // nonducted support. Only the exact joint B-v4 measurement may use
        // the existing core hard cap; no change to passive or default paths.
        private static bool B04SourceEnvelope => B06VentTrial || (B04Field("B04_AFFINE","v2") && B04Field("B04_SOURCE_ENVELOPE","1"));
        private static double B04PressureLimitPa => B04SourceEnvelope ? GuardedPortBlock.MaxPa : B04FirstTrialPressurePa;
        // 0015: one explicit, fixture-bounded fixed relaxation trial. Reuse
        // the upstream fixedOmega option; never write a global/user setting.
        private const float B04TrialOmega = 1.65f;
        private static bool B04FixedOmegaTrial => B06VentTrial || B04Field("B04_FIXED_OMEGA","1.65");

        private static string B04Root() => GuardedPortRequest("ROOT");
        private static bool B04Field(string key, string expected) => GuardedPortRequest(key) == expected;
        private void B04Validate(int iterations, LocalAtmosphereSettings settings, ExperimentalDuctSolverMode mode)
        {
            string root = B04Root(), arm = GuardedPortRequest("B04_ARM");
            bool inactive = arm == "R09";
            B04Need(string.IsNullOrEmpty(GuardedPortRequest("B05_JET_FAULT")),"B05 fault outside B05 scope");
            string fault = GuardedPortRequest("B04_FAULT");
            B04Need(string.IsNullOrEmpty(fault) || (arm=="R06" && B04SourceEnvelope && B04FixedOmegaTrial
                && (fault=="AfterUpdate" || fault=="AfterRecord")
                && string.IsNullOrEmpty(GuardedPortRequest("B04_ENVELOPE_DIAG"))), "fault outside bounded R06 scope");
            B04Need(string.IsNullOrEmpty(GuardedPortRequest("B04_SOURCE_ENVELOPE"))
                || (!inactive && B04SourceEnvelope), "source-envelope request outside joint active scope");
            B04Need(string.IsNullOrEmpty(GuardedPortRequest("B04_FIXED_OMEGA"))
                || (!inactive && B04SourceEnvelope && B04FixedOmegaTrial), "fixed omega outside joint active source-envelope scope");
            B04Need(B04Requested && !B06Trial && !B05Trial && string.IsNullOrEmpty(GuardedPortRequest("B05_CONTROL_ROWS")) && !DynamicGuardedRequested && !B03bLiveOwned && iterations == 24
                && settings.CompressibleSolver >= .5f && UseEnclosureDeflation && ChokeEvery == 4 && DeflationEvery == 8
                && !ExperimentalMultiAggregateBasis && !FrozenPostSmoothActive && nozzlePumps.Count == 0
                && B04Field("OPERATION", "run") && B04Field("PROFILE", "Off") && B04Field("WARMUP", "0")
                && B04Field("MEASURE", B06FanLongTrial ? "350" : "40") && B04Field("ROOM_WIDTH", "12") && B04Field("ROOM_HEIGHT", "12")
                && B04Field("CORRIDOR_LENGTH", "9") && B04Field("CORRIDOR_WIDTH", "1")
                && B04Field("DUCT_PRESSURE_PA", "200") && B04Field("LOBE_PRESSURE_DIFFERENCE_PA", "200")
                && !string.IsNullOrEmpty(root) && File.Exists(Path.Combine(root, "ao-regression.marker"))
                && File.ReadAllText(Path.Combine(root, "ao-regression.marker")).Trim() == "ao-regression-v1", "isolated scope");
            foreach (string flag in new[]{"MATRIX_TRACE","FROZEN_PRESSURE","FROZEN_COUPLED","FROZEN_POST_SMOOTH",
                "FROZEN_TERMINAL_PROJECTION","ATMOSPHERIC_CORRECTION","VENT_TRANSITION","MULTI_AGGREGATE",
                "TEMPORAL_PROBE","E4_TIMING","C_BASE_SWEEP","GUARDED_PORT","B03B_OBSERVE","B03B_MANUFACTURED",
                "B03B_LIVE","B03B_TRANSPORT","B03B_WEIGHTED_JACOBI","DYNAMIC_PORT","B04_CONTROL_ROWS"})
                B04Need(flag == "B04_CONTROL_ROWS" ? string.IsNullOrEmpty(GuardedPortRequest(flag)) : B04Field(flag,"0"), "incompatible probe " + flag);
            B04Need(B04Field("NATIVE_PROBE","None") && B04Field("STIFFNESS_DIVISOR","0") && B04Field("JACOBI_SWEEPS","0"), "override");
            if (inactive)
            {
                B04Need(B04Field("B04_AFFINE", "v1") && mode == ExperimentalDuctSolverMode.CoupledCoarse && B04Field("SOLVER","CoupledCoarse")
                    && B04Field("FIXTURE","C") && B04Field("SCENARIO","R09") && ActiveRegressionSolveTrace != null
                    && string.Equals(GuardedPortRequest("BASE_SHA256"),"66B7E4F32D1CCBB551B5EE71F099701C84C7A99950FEA5E7654B037592AF0B5D",StringComparison.OrdinalIgnoreCase), "R09 scope");
                return;
            }
            if (B06VentTrial)
            {
                B06ValidateVentRequest(arm,mode);
                return;
            }
            B04Need((arm == "R05" || arm == "R06" || arm == "R07" || arm == "R08")
                && mode == ExperimentalDuctSolverMode.RhsOnly && B04Field("SOLVER","RhsOnly")
                && B04Field("FIXTURE","B") && B04Field("SCENARIO","Default") && ActiveCoupledDiagnosticsIdentity != null
                && string.Equals(GuardedPortRequest("BASE_SHA256"),"989309E065A88DE36D89A9541A23462A1734E7A93EC55BCCB15A4DA510A037DD",StringComparison.OrdinalIgnoreCase)
                && B04Field("VENT_SCHEDULE","0:0") && B04Field("FAN_SCHEDULE",arm == "R08" ? "0:0" : "0:100")
                && B04Field("DOOR_SCHEDULE",arm == "R05" ? "0:0,10:1,30:0" : "0:0")
                && B04Field("GRILLE_PORT",arm == "R07" ? "outside" : "insideA")
                && B04Field("GRILLE_SCHEDULE",arm == "R06" || arm == "R07" ? "0:1,10:0,30:1" : "0:1")
                && B04Field("DUCT_SCHEDULE",arm == "R08" ? "0:1,10:0,30:1" : "0:1"), "B v4 schedule/scope");
        }

        // Explicit B06 regression-only protocol; do not admit arbitrary schedules.
        private void B06ValidateVentRequest(string arm,ExperimentalDuctSolverMode mode)
        {
            string vent=arm=="Open" || arm=="OpenAggregate" ? "0:1" : arm=="Cycle" || arm=="CycleAggregate" ? "0:0,10:1,30:0" : "0:0";
            string fan=B06FanLongTrial ? "0:0,50:10,100:50,150:100,250:0" : arm=="FanRamp" ? "0:0,8:10,16:50,24:100,32:0" : "0:0";
            B04Need((arm=="Closed" || arm=="Open" || arm=="Cycle" || arm=="FanRamp" || B06VentAggregateTrial || B06FanLongTrial)
                && Width==250 && Height==250 && mode==ExperimentalDuctSolverMode.RhsOnly
                && ActiveCoupledDiagnosticsIdentity!=null && B04Field("SOLVER","RhsOnly")
                && B04Field("FIXTURE","B") && B04Field("SCENARIO","Default")
                && string.Equals(GuardedPortRequest("BASE_SHA256"),"989309E065A88DE36D89A9541A23462A1734E7A93EC55BCCB15A4DA510A037DD",StringComparison.OrdinalIgnoreCase)
                && B04Field("VENT_SCHEDULE",vent) && B04Field("FAN_SCHEDULE",fan)
                && B04Field("DOOR_SCHEDULE","0:0") && B04Field("GRILLE_PORT","insideA")
                && B04Field("GRILLE_SCHEDULE","0:1") && B04Field("DUCT_SCHEDULE","0:1"), "B06 vent request scope");
            foreach(string flag in new[]{"B04_FAULT","B04_SOURCE_ENVELOPE","B04_FIXED_OMEGA","B04_ENVELOPE_DIAG","B05_AFFINE","B06_PROJECTION"})
                B04Need(string.IsNullOrEmpty(GuardedPortRequest(flag)),"B06 vent conflicting protocol "+flag);
        }

        // B05 boundary and pressure-only nozzle admission. The shared affine transaction remains in
        // SolveAffineNativeCore; no separate sweep, epoch, Record or rollback.
        private static bool B05ZeroTrial => B04Field("B05_AFFINE","v2-zero");
        private static bool B05PositiveTrial => B04Field("B05_AFFINE","v3-source");
        private static bool B05JetTrial => B04Field("B05_AFFINE","v4-jet");
        private static bool B05NozzleTrial => B05ZeroTrial || B05PositiveTrial || B05JetTrial;
        private static bool B09R01HighSeedTrial => B04Field("B05_AFFINE","v12-r01-high-seed-detached");
        private const double B09HighSeedScratchQ=40d;
        private static bool B08R01DetachedTrial => B04Field("B05_AFFINE","v8-r01-detached") || B09R01HighSeedTrial;
        private static bool B08R01Trial => B04Field("B05_AFFINE","v7-r01-admission") || B08R01DetachedTrial;
        // Owner-approved first-solve diagnostic only; never a live admission cap.
        private const double B08DetachedFlowLimitQ=64d;
        private static bool B09R01TracerRepeatTrial => B04Field("B09_TRACER_REPEAT","1");
        private static bool B09R01TracerTrial => B04Field("B09_TRACER","1");
        private static bool B09R01HighSeedTracerTrial => B04Field("B05_AFFINE","v13-r01-high-seed-tracer");
        private static bool B09R01RecordTrial => B04Field("B05_AFFINE","v11-r01-record-envelope") || B09R01HighSeedTracerTrial;
        private static bool B09R01InitializationTrial => B04Field("B05_AFFINE","v10-r01-initial-coarse") || B09R01RecordTrial;
        private static bool B08R01TransportTrial => B04Field("B05_AFFINE","v9-r01-first-transport") || B09R01InitializationTrial;
        private static bool B08R01HighPressureTrial => B08R01Trial || B08R01TransportTrial;
        private static bool B06R10Trial => B04Field("B05_AFFINE","v6-r10-aggregate") || B08R01HighPressureTrial;
        private static bool B05Trial => B04Field("B05_AFFINE","v1") || B05NozzleTrial || B06R10Trial;
        private bool B05Requested => B05Trial && ActiveCoupledDiagnosticsIdentity!=null;
        private const double B05PressureLimitPa=GuardedPortBlock.MaxPa, B05FlowLimitQ=20d, B05RecordLimitQ=6d;
        private static double B05ActiveRecordLimitQ => B09R01HighSeedTracerTrial ? B09HighSeedScratchQ : B09R01RecordTrial ? B05FlowLimitQ : B05RecordLimitQ;
        private void B05Validate(int iterations,LocalAtmosphereSettings settings,ExperimentalDuctSolverMode mode)
        {
            string root=B04Root(); string arm=GuardedPortRequest("SCENARIO");
            string jetFault=GuardedPortRequest("B05_JET_FAULT");
            B04Need(string.IsNullOrEmpty(jetFault) || (B05JetTrial && arm=="R12Jet"
                && (jetFault=="AfterUpdate" || jetFault=="AfterRecord")), "B05 fault outside real jet scope");
            B04Need(!B09R01TracerRepeatTrial || (B09R01HighSeedTracerTrial && B09R01TracerTrial), "repeat tracer scope");
            B04Need((!B09R01TracerTrial || B09R01RecordTrial) && (!B09R01HighSeedTracerTrial || B09R01TracerTrial), "tracer requires record-envelope protocol; high seed requires tracer");
            B04Need(B05Requested && !B06Trial && !B04Requested && !DynamicGuardedRequested && !B03bLiveOwned
                && iterations==24 && settings.CompressibleSolver>=.5f && UseEnclosureDeflation
                && ChokeEvery==4 && DeflationEvery==8 && !ExperimentalMultiAggregateBasis && !FrozenPostSmoothActive
                && (B05JetTrial ? arm=="R12Jet" && nozzlePumps.Count>1 && nozzlePumps.Count<=39
                    : B05NozzleTrial ? nozzlePumps.Count==1 && (B05ZeroTrial ? arm=="R12Zero" : arm=="R12Inlet" || arm=="R12Outlet")
                    : nozzlePumps.Count==0 && (B06R10Trial ? arm=="R10" : arm=="R11Sky" || arm=="R11Open"))
                && (!B06R10Trial || (arm=="R10" && Width==250 && Height==250
                    && B04Field("FAN_SCHEDULE","0:0") && B04Field("VENT_SCHEDULE","0:0")
                    && B04Field("DOOR_SCHEDULE","0:0") && B04Field("GRILLE_SCHEDULE","0:1")
                    && B04Field("DUCT_SCHEDULE","0:1") && B04Field("GRILLE_PORT","insideA")))
                && mode==ExperimentalDuctSolverMode.RhsOnly && B04Field("SOLVER","RhsOnly")
                && B04Field("FIXTURE","C") && B04Field("OPERATION","run") && B04Field("PROFILE","Off")
                && B04Field("WARMUP","0") && B04Field("MEASURE", B09R01TracerTrial && !B09R01TracerRepeatTrial ? "1" : "40") && B04Field("ROOM_WIDTH","12")
                && B04Field("ROOM_HEIGHT","12") && B04Field("CORRIDOR_LENGTH","9") && B04Field("CORRIDOR_WIDTH","1")
                && B04Field("DUCT_PRESSURE_PA",(B09R01HighSeedTrial || B09R01HighSeedTracerTrial)?"4000":B09R01RecordTrial?"1600":B08R01HighPressureTrial?"600":"200") && B04Field("LOBE_PRESSURE_DIFFERENCE_PA","200")
                && B04Field("NATIVE_PROBE","None") && B04Field("STIFFNESS_DIVISOR","0") && B04Field("JACOBI_SWEEPS","0")
                && string.Equals(GuardedPortRequest("BASE_SHA256"),"66B7E4F32D1CCBB551B5EE71F099701C84C7A99950FEA5E7654B037592AF0B5D",StringComparison.OrdinalIgnoreCase)
                && !string.IsNullOrEmpty(root) && File.Exists(Path.Combine(root,"ao-regression.marker"))
                && File.ReadAllText(Path.Combine(root,"ao-regression.marker")).Trim()=="ao-regression-v1","B05 isolated boundary/zero scope");
            B04Need(!B08R01HighPressureTrial || (B06R10Trial && B04Field("TEMPORAL_PROBE","0")
                && B04Field("B06_AGGREGATE_OVERFLOW","0") && B04Field("B07_TIMING","Off")
                && B04Field("B07B_PACING",B08R01TransportTrial?"PreTickV1":"Off") && B04Field("B07B_ACCOUNTING",B09R01RecordTrial?"SelectedV1":"Off")
                && B04Field("DYNAMIC_PORT_FAULT","None") && B04Field("GUARDED_PORT_FAULT","None")),
                "B08 R01 admission witness excludes other probes");
            bool affineTemporal = B06R10Trial && B04Field("TEMPORAL_PROBE","1");
            string overflowRequest=GuardedPortRequest("B06_AGGREGATE_OVERFLOW");
            B04Need(string.IsNullOrEmpty(overflowRequest) || overflowRequest=="0" ||
                (overflowRequest=="1" && B06R10Trial && !affineTemporal),"B06 aggregate overflow outside isolated R10 scope");
            B04Need(!affineTemporal || (settings.EnableTemporalPatches>0f
                && settings.PatchActivationIntervalTicks==6 && settings.PatchSubstepTicks==3),"B06 temporal settings");
            foreach(string flag in new[]{"MATRIX_TRACE","FROZEN_PRESSURE","FROZEN_COUPLED","FROZEN_POST_SMOOTH",
                "FROZEN_TERMINAL_PROJECTION","ATMOSPHERIC_CORRECTION","VENT_TRANSITION","MULTI_AGGREGATE",
                "TEMPORAL_PROBE","E4_TIMING","C_BASE_SWEEP","GUARDED_PORT","B03B_OBSERVE","B03B_MANUFACTURED",
                "B03B_LIVE","B03B_TRANSPORT","B03B_WEIGHTED_JACOBI","DYNAMIC_PORT"})
                B04Need(B04Field(flag,flag=="TEMPORAL_PROBE" && affineTemporal ? "1" : "0"),"B05 conflicting probe "+flag);
            foreach(string flag in new[]{"B04_AFFINE","B04_ARM","B04_FAULT","B04_SOURCE_ENVELOPE","B04_FIXED_OMEGA",
                "B04_ENVELOPE_DIAG","B04_CONTROL_ROWS","B05_CONTROL_ROWS"})
                B04Need(string.IsNullOrEmpty(GuardedPortRequest(flag)),"B05 conflicting request "+flag);
        }
    }
}
