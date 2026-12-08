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

        private void B04CaptureControlRows(bool after, DuctNetwork net, int iterations, bool sor,
            ExperimentalDuctSolverMode mode, float[] omega, float[] alpha, float[] beta, float[] pn,
            float[] rhs, CoupledDiagnosticRun run)
        {
            if (GuardedPortRequest("B04_CONTROL_ROWS") != "v1") return;
            var session = matrixTraceSolve;
            if (session == null || !session.Enabled || !B04ControlSelected(session.SolvesStarted)) return;
            try
            {
                string root = GuardedPortRequest("ROOT");
                DynamicNeed(run != null && run.Ordinal == session.SolvesStarted && sor && iterations == 24
                    && mode == ExperimentalDuctSolverMode.CoupledCoarse && UseEnclosureDeflation
                    && !ExperimentalMultiAggregateBasis && !DynamicGuardedRequested && !FrozenPostSmoothActive
                    && GuardedPortRequest("OPERATION") == "run" && GuardedPortRequest("FIXTURE") == "B"
                    && GuardedPortRequest("SCENARIO") == "Default" && GuardedPortRequest("PROFILE") == "Off"
                    && GuardedPortRequest("WARMUP") == "0" && GuardedPortRequest("MEASURE") == "40"
                    && GuardedPortRequest("MATRIX_TRACE") == "1" && GuardedPortRequest("GUARDED_PORT") == "0"
                    && GuardedPortRequest("B03B_LIVE") == "0" && !string.IsNullOrEmpty(root)
                    && File.Exists(Path.Combine(root, "ao-regression.marker")), "B04 control observation scope");
                DynamicNeed(net != null && net.Prepared && net.Recorded == after && net.Skies.Length == 0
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
                b.Append('}');
                if (session.B04ControlRows == null) session.B04ControlRows = new List<string>();
                DynamicNeed(session.B04ControlRows.Count < 12, "B04 observation capacity");
                session.B04ControlRows.Add(b.ToString());
            }
            catch (Exception ex) { MatrixTraceError(session, ex); }
        }
    }
}
