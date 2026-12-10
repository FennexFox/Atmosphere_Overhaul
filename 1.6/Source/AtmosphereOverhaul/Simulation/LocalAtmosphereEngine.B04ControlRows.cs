using System;
using System.Collections.Generic;
using System.IO;
using System.Text;

namespace AtmosphereOverhaul.Simulation
{
    public sealed partial class LocalAtmosphereEngine
    {
        // B04 pre-candidate observation only. Reuse the measurement-owned
        // matrix trace; no solver writes, extra correction, or worker I/O.
        private static bool B04ControlSelected(int ordinal)
        {
            return GuardedPortRequest("B04_CONTROL_ROWS") == "v1"
                && (ordinal == 1 || ordinal == 10 || ordinal == 11 || ordinal == 30 || ordinal == 31 || ordinal == 40);
        }

        private static bool B05ControlSelected(int ordinal)
        {
            return GuardedPortRequest("B05_CONTROL_ROWS") == "v1"
                && (ordinal == 1 || ordinal == 20 || ordinal == 40);
        }

        // B06 R10 control: a distinct request and evidence envelope, same read-only capture.
        private static bool B06R10ControlSelected(int ordinal)
        {
            return GuardedPortRequest("B05_CONTROL_ROWS") == "v2-r10"
                && (ordinal == 1 || ordinal == 20 || ordinal == 40);
        }

        private static void PrepareControlMarker(MatrixTraceSession session)
        {
            bool b05 = GuardedPortRequest("B05_CONTROL_ROWS") == "v1" || GuardedPortRequest("B05_CONTROL_ROWS") == "v2-r10";
            if (!b05 && GuardedPortRequest("B04_CONTROL_ROWS") != "v1") return;
            session.ControlRoot = GuardedPortRequest("ROOT");
            if (string.IsNullOrEmpty(session.ControlRoot)) return;
            try
            {
                string marker = Path.Combine(session.ControlRoot, "ao-regression.marker");
                session.ControlMarkerExists = File.Exists(marker);
                session.ControlMarkerValid = b05 && session.ControlMarkerExists && File.ReadAllText(marker).Trim() == "ao-regression-v1";
            }
            catch (Exception ex) { session.ControlMarkerError = ex.ToString(); }
        }

        // Separate control-only request. Do not reuse the B04 candidate flag,
        // numerical envelope, relaxation policy or historical wire schema.
        private void B05RequireControlScope(DuctNetwork net, bool after, bool r10, MatrixTraceSession session)
        {
            string scenario = GuardedPortRequest("SCENARIO");
            bool sky = scenario == "R11Sky" || scenario == "R11Open";
            bool nozzle = scenario == "R12Inlet" || scenario == "R12Outlet" || scenario == "R12Zero";
            DynamicNeed((r10 ? scenario == "R10" : sky || nozzle) && B04Field("FIXTURE", "C") && B04Field("SOLVER", "CoupledCoarse")
                && B04Field("ROOM_WIDTH", "12") && B04Field("ROOM_HEIGHT", "12")
                && B04Field("CORRIDOR_LENGTH", "9") && B04Field("CORRIDOR_WIDTH", "1")
                && B04Field("DUCT_PRESSURE_PA", "200") && B04Field("LOBE_PRESSURE_DIFFERENCE_PA", "200")
                && B04Field("STIFFNESS_DIVISOR", "0") && B04Field("JACOBI_SWEEPS", "0")
                && B04Field("NATIVE_PROBE", "None")
                && string.Equals(GuardedPortRequest("BASE_SHA256"), "66B7E4F32D1CCBB551B5EE71F099701C84C7A99950FEA5E7654B037592AF0B5D", StringComparison.OrdinalIgnoreCase)
                && session.ControlMarkerValid,
                "B05 control fixture scope");
            foreach (string flag in new[]{"FROZEN_PRESSURE", "FROZEN_COUPLED", "FROZEN_POST_SMOOTH",
                "FROZEN_TERMINAL_PROJECTION", "ATMOSPHERIC_CORRECTION", "VENT_TRANSITION", "MULTI_AGGREGATE",
                "TEMPORAL_PROBE", "E4_TIMING", "C_BASE_SWEEP", "GUARDED_PORT", "B03B_OBSERVE",
                "B03B_MANUFACTURED", "B03B_LIVE", "B03B_TRANSPORT", "B03B_WEIGHTED_JACOBI", "DYNAMIC_PORT"})
                DynamicNeed(B04Field(flag, "0"), "B05 conflicting probe " + flag);
            foreach (string flag in new[]{"B04_AFFINE", "B04_CONTROL_ROWS", "B04_ARM", "B04_FAULT",
                "B04_FIXED_OMEGA", "B04_SOURCE_ENVELOPE", "B04_ENVELOPE_DIAG"})
                DynamicNeed(string.IsNullOrEmpty(GuardedPortRequest(flag)), "B05 conflicting request " + flag);
            DynamicNeed(net != null && net.Prepared && net.Recorded == after
                && net.RegressionImpedanceDivisor == 1 && Size <= GuardedPortBlock.MaxCells
                && net.Skies.Length == (sky ? 1 : 0) && nozzlePumps.Count == (nozzle ? 1 : 0),
                "B05 control preparation");
            if (sky) DynamicNeed(net.SkyActive(0), "B05 expected active sky terminal");
            if (r10)
            {
                foreach (string flag in new[]{"B05_AFFINE", "B05_JET_FAULT", "B06_PROJECTION", "DYNAMIC_PORT_PROTOCOL"})
                    DynamicNeed(string.IsNullOrEmpty(GuardedPortRequest(flag)), "B06 R10 conflicting protocol " + flag);
                DynamicNeed(net.Grilles.Length == 2 && net.ComponentCount == 1 && net.Fans.Length == 0
                    && net.GrilleIsOpen(0) && net.GrilleIsOpen(1)
                    && net.Grilles[0].Floor && net.Grilles[1].Floor
                    && net.Grilles[0].Port == 2578 && net.Grilles[1].Port == 2585
                    && net.F0s.Length == 2,
                    "B06 R10 passive C response");
                // A passive network retains grille/chain inertia across cycles.
                // F0 is a real affine intercept, not evidence of an external source.
                double f0 = net.F0s[0], f1 = net.F0s[1];
                DynamicNeed(!double.IsNaN(f0) && !double.IsInfinity(f0)
                    && !double.IsNaN(f1) && !double.IsInfinity(f1)
                    && Math.Abs(f0 + f1) <= 1e-10 * Math.Max(1d, Math.Max(Math.Abs(f0), Math.Abs(f1))),
                    "B06 R10 finite balanced passive intercept");
            }
        }

        private void B05AppendControlExtras(StringBuilder b, DuctNetwork net)
        {
            b.Append(",\"scenario\":"); MatrixTraceString(b, GuardedPortRequest("SCENARIO"));
            b.Append(",\"ambientPa\":"); MatrixTraceNumber(b, AmbientSurfacePressurePa);
            b.Append(",\"dt\":"); MatrixTraceNumber(b, net.LastDt);
            b.Append(",\"roof\":"); MatrixTraceArray(b, Size, i => RoofMask[i]);
            b.Append(",\"airComponent\":"); MatrixTraceArray(b, Size, i => airMoverComponents[i]);
            b.Append(",\"enclosure\":"); MatrixTraceArray(b, Size, i => enclosureOf[i]);
            b.Append(",\"skyTerminals\":[");
            for (int k = 0; k < net.Skies.Length; k++)
            {
                if (k != 0) b.Append(',');
                b.Append("{\"id\":").Append(net.Skies[k].Id).Append(",\"duct\":").Append(net.Skies[k].Duct)
                    .Append(",\"key\":").Append(net.SkyKey[k]).Append(",\"grille\":").Append(net.SkyGrille[k])
                    .Append(",\"active\":").Append(net.SkyActive(k) ? "true" : "false");
                b.Append(",\"opening\":"); MatrixTraceNumber(b, net.SkyOpen[k]);
                b.Append(",\"windHeadPa\":"); MatrixTraceNumber(b, net.SkyWindHeadPa[k]); b.Append('}');
            }
            // SkyQ at this stage is not the current FinishStep output.
            // Synchronized scenario.csv retains the actual post-Finish sky rate.
            b.Append(']');
            B05AppendNozzleState(b);
        }

        private void B05AppendNozzleState(StringBuilder b)
        {
            b.Append(",\"nozzlePaPerUnit\":"); MatrixTraceNumber(b, nozzlePaPerUnit);
            b.Append(",\"nozzleAmbientPa\":"); MatrixTraceNumber(b, nozzleAmbientPa);
            b.Append(",\"nozzlePumps\":[");
            for (int k = 0; k < nozzlePumps.Count; k++)
            {
                if (k != 0) b.Append(','); var p = nozzlePumps[k];
                b.Append("{\"inlet\":").Append(p.Inlet).Append(",\"outlet\":").Append(p.Outlet)
                    .Append(",\"pinInlet\":").Append(p.PinInlet ? "true" : "false")
                    .Append(",\"pinOutlet\":").Append(p.PinOutlet ? "true" : "false");
                b.Append(",\"pinInletPressure\":"); MatrixTraceNumber(b, p.PinInletPressure);
                b.Append(",\"pinOutletPressure\":"); MatrixTraceNumber(b, p.PinOutletPressure);
                b.Append(",\"requested\":"); MatrixTraceNumber(b, p.Requested);
                b.Append(",\"head\":"); MatrixTraceNumber(b, p.Head);
                b.Append(",\"rate\":"); MatrixTraceNumber(b, p.Rate);
                b.Append(",\"sweptPerPa\":"); MatrixTraceNumber(b, p.SweptPerPa);
                b.Append(",\"footprint\":"); MatrixTraceArray(b, p.InletCells == null ? 0 : p.InletCells.Length, i => p.InletCells[i]);
                b.Append(",\"weights\":"); MatrixTraceArray(b, p.InletWeights == null ? 0 : p.InletWeights.Length, i => p.InletWeights[i]);
                b.Append('}');
            }
            b.Append(']');
        }

        private void B04CaptureControlRows(bool after, DuctNetwork net, int iterations, bool sor,
            ExperimentalDuctSolverMode mode, float[] omega, float[] alpha, float[] beta, float[] pn,
            float[] rhs, CoupledDiagnosticRun run)
        {
            bool b05 = GuardedPortRequest("B05_CONTROL_ROWS") == "v1";
            bool r10 = GuardedPortRequest("B05_CONTROL_ROWS") == "v2-r10";
            if (!b05 && !r10 && GuardedPortRequest("B04_CONTROL_ROWS") != "v1") return;
            var session = matrixTraceSolve;
            if (session == null || !session.Enabled || !(r10 ? B06R10ControlSelected(session.SolvesStarted)
                : b05 ? B05ControlSelected(session.SolvesStarted) : B04ControlSelected(session.SolvesStarted))) return;
            try
            {
                string root = GuardedPortRequest("ROOT");
                DynamicNeed(session.ControlMarkerError == null, "control marker setup: " + session.ControlMarkerError);
                DynamicNeed(run != null && run.Ordinal == session.SolvesStarted && sor && iterations == 24
                    && mode == ExperimentalDuctSolverMode.CoupledCoarse && UseEnclosureDeflation
                    && !ExperimentalMultiAggregateBasis && !DynamicGuardedRequested && !FrozenPostSmoothActive
                    && GuardedPortRequest("OPERATION") == "run"
                    && (b05 || r10 || (GuardedPortRequest("FIXTURE") == "B" && GuardedPortRequest("SCENARIO") == "Default"))
                    && GuardedPortRequest("PROFILE") == "Off"
                    && GuardedPortRequest("WARMUP") == "0" && GuardedPortRequest("MEASURE") == "40"
                    && GuardedPortRequest("MATRIX_TRACE") == "1" && GuardedPortRequest("GUARDED_PORT") == "0"
                    && GuardedPortRequest("B03B_LIVE") == "0" && !string.IsNullOrEmpty(root)
                    && root == session.ControlRoot && session.ControlMarkerExists, "B04 control observation scope");
                if (b05 || r10) B05RequireControlScope(net, after, r10, session);
                else DynamicNeed(net != null && net.Prepared && net.Recorded == after && net.Skies.Length == 0
                    && nozzlePumps.Count == 0 && net.RegressionImpedanceDivisor == 1
                    && Size <= GuardedPortBlock.MaxCells, "B04 control preparation");
                var response = CaptureDynamicResponse(net);
                var b = new StringBuilder();
                b.Append("{\"solve\":").Append(session.SolvesStarted).Append(",\"stage\":\"")
                    .Append(after ? "recorded" : "setup").Append("\",\"airStamp\":").Append(response.AirStamp);
                b.Append(",\"paPerUnit\":"); MatrixTraceNumber(b, response.PaPerUnit);
                b.Append(",\"fPerQ\":"); MatrixTraceNumber(b, response.FPerQ);
                Action<string, float[]> field = (name, a) => {
                    DynamicNeed(a != null && a.Length == Size, "B04 observation field shape " + name);
                    b.Append(",\"").Append(name).Append("\":"); MatrixTraceArray(b, a.Length, i => a[i]);
                };
                Action<string, int[]> integers = (name, a) => {
                    b.Append(",\"").Append(name).Append("\":"); MatrixTraceArray(b, a.Length, i => a[i]);
                };
                Action<string, double[]> doubles = (name, a) => {
                    b.Append(",\"").Append(name).Append("\":"); MatrixTraceArray(b, a.Length, i => a[i]);
                };
                field("pressure", Pressure.Read);
                // The control does not update the base stencil between setup and Record.
                // Capture both ends independently, rather than assume this is true.
                field("mask", ObstacleMask); field("x", FaceOpenX); field("z", FaceOpenZ);
                field("alpha", alpha); field("beta", beta); field("pn", pn); field("rhs", rhs); field("omega", omega);
                integers("portIds", response.PortIds); integers("portCells", response.PortCells);
                integers("components", response.Components); integers("order", response.Order);
                integers("counts", response.Counts); integers("starts", response.Starts); integers("offsets", response.Offsets);
                b.Append(",\"open\":"); MatrixTraceArray(b, response.Open.Length, i => response.Open[i] ? 1 : 0);
                doubles("packedY", response.Y); doubles("f0", response.F0);
                doubles("workingFlow", net.Fs);
                var exact = new double[net.Grilles.Length]; net.EvaluateFlows(Pressure.Read, exact, null);
                doubles("exactFlow", exact);
                if (after) { doubles("recordedFlow", net.FRecorded); doubles("recordedPressure", net.PortEvalUnits); }
                if (b05 || r10) B05AppendControlExtras(b, net);
                b.Append('}');
                if (r10)
                {
                    if (session.B06R10ControlRows == null) session.B06R10ControlRows = new List<string>();
                    DynamicNeed(session.B06R10ControlRows.Count < 6, "B06 R10 observation capacity");
                    session.B06R10ControlRows.Add(b.ToString());
                    return;
                }
                if (b05)
                {
                    if (session.B05ControlRows == null) session.B05ControlRows = new List<string>();
                    DynamicNeed(session.B05ControlRows.Count < 6, "B05 observation capacity");
                    session.B05ControlRows.Add(b.ToString());
                    return;
                }
                if (session.B04ControlRows == null) session.B04ControlRows = new List<string>();
                DynamicNeed(session.B04ControlRows.Count < 12, "B04 observation capacity");
                session.B04ControlRows.Add(b.ToString());
            }
            catch (Exception ex) { MatrixTraceError(session, ex); }
        }
    }
}
