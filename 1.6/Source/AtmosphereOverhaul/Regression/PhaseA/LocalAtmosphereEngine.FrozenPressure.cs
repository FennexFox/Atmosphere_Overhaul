using System;
using System.Text;

namespace AtmosphereOverhaul.Simulation
{
    public sealed partial class LocalAtmosphereEngine
    {
        // One measured solve, isolated C Default replay only. Keep this session
        // separate from the existing matrix trace and never write to solver arrays.
        private sealed class FrozenPressureSession
        {
            internal int StartTick, Solves, Sweeps;
            internal bool Enabled = true;
            internal bool AtmosphericCorrection, PostSmooth, TerminalProjection;
            internal string AtmosphericReport;
            internal int[] Cells, Ports, DuctCells;
            internal double[][] DuctPhysicalFaces;
            internal float[] SupportPhysicalX, SupportPhysicalZ;
            internal readonly System.Collections.Generic.List<string> CoupledSnapshots = new System.Collections.Generic.List<string>();
            internal string Error, Path;
            internal double[][] PhysicalFaces, Before, After;
            internal float[] RoundoffOmega;
            internal string RoundoffError;
            internal readonly System.Collections.Generic.List<string> RoundoffStages = new System.Collections.Generic.List<string>();
            internal double Dt, Acceleration, H, ToSolver, Ambient, Reference;
        }
        private FrozenPressureSession frozenPressure;
        internal void StartFrozenPressure(int tick, int[] cells, int[] ductCells = null, bool atmosphericCorrection = false)
        {
            bool postSmooth = Environment.GetEnvironmentVariable("AO_REGRESSION_FROZEN_POST_SMOOTH") == "1";
            bool terminal = Environment.GetEnvironmentVariable("AO_REGRESSION_FROZEN_TERMINAL_PROJECTION") == "1";
            if (terminal && !postSmooth) throw new InvalidOperationException("Terminal projection requires frozen post-smoothing.");
            if (postSmooth && (!atmosphericCorrection || ductCells == null || cells.Length != 297 || ductCells.Length != 35))
                throw new InvalidOperationException("Post-smoothing requires the restricted frozen atmospheric correction capture.");
            frozenPressure = new FrozenPressureSession { StartTick = tick, Cells = (int[])cells.Clone(),
                DuctCells = ductCells == null ? null : (int[])ductCells.Clone(), AtmosphericCorrection = atmosphericCorrection, PostSmooth = postSmooth, TerminalProjection = terminal };
        }
        private bool FrozenPostSmoothActive => frozenPressure != null && frozenPressure.Enabled && frozenPressure.PostSmooth;
        internal bool FrozenAtmosphericCorrectionRequested => frozenPressure != null && frozenPressure.AtmosphericCorrection;
        internal void StopFrozenPressure() { if (frozenPressure != null) frozenPressure.Enabled = false; }

        private static void FrozenFail(FrozenPressureSession s, Exception ex)
        {
            s.Error = ex.GetType().Name + ": " + ex.Message; s.Enabled = false;
        }
        private int[] FrozenPortCells()
        {
            var net = Ducts;
            if (net == null || !net.Prepared || net.Grilles.Length == 0 || !HasActiveDuctCoupling())
                throw new InvalidOperationException("Expected active prepared duct network outside support.");
            if (net.Grilles.Length > FrozenPressureRows.MaxPorts)
                throw new InvalidOperationException("Frozen port cap exceeded.");
            var ports = new int[net.Grilles.Length];
            for (int i = 0; i < ports.Length; i++) ports[i] = net.Grilles[i].Port;
            return ports;
        }
        private void FrozenPressureBeforeVent()
        {
            var s = frozenPressure;
            if (s == null || !s.Enabled) return;
            try
            {
                if (++s.Solves != 1) throw new InvalidOperationException("Expected exactly one captured solve.");
                if (nozzlePumps.Count != 0) throw new InvalidOperationException("Nozzles unsupported in initial capture.");
                s.Ports = FrozenPortCells();
                FrozenPressureRows.CheckSupport(Width, Height, s.Cells, ObstacleMask, RoofMask, FaceOpenX, FaceOpenZ, s.Ports);
                s.PhysicalFaces = new double[s.Cells.Length][];
                for (int k = 0; k < s.Cells.Length; k++)
                {
                    int i = s.Cells[k];
                    s.PhysicalFaces[k] = new double[] { FaceOpenX[i - 1], FaceOpenX[i], FaceOpenZ[i - Width], FaceOpenZ[i] };
                }
                FrozenCoupledPhysical(s);
            }
            catch (Exception ex) { FrozenFail(s, ex); }
        }
        private double[][] FrozenReadRows(FrozenPressureSession s)
        {
            var ports = FrozenPortCells();
            if (ports.Length != s.Ports.Length || nozzlePumps.Count != 0)
                throw new InvalidOperationException("Changed port/nozzle support.");
            for (int i = 0; i < ports.Length; i++) if (ports[i] != s.Ports[i])
                throw new InvalidOperationException("Changed port membership.");
            return FrozenPressureRows.Capture(Width, Height, s.Cells, ObstacleMask, RoofMask, FaceOpenX, FaceOpenZ, ports,
                compAlpha, compBeta, compPn, compRhs, Pressure.Read, StoredPressurePa,
                enclosureOf, aggregateOf, enclosureCount, aggregateCount, externalDivergence, Temperature.Read);
        }
        private void FrozenPressureBegin(float dt, float acceleration, float h, float toSolver, float standard)
        {
            var s = frozenPressure;
            if (s == null || !s.Enabled) return;
            try
            {
                if (s.Solves != 1 || s.Before != null) throw new InvalidOperationException("Invalid capture sequence.");
                s.Dt = dt; s.Acceleration = acceleration; s.H = h; s.ToSolver = toSolver;
                s.Ambient = AmbientSurfacePressurePa; s.Reference = standard;
                s.Before = FrozenReadRows(s);
                FrozenCoupledSnapshot(s, "initial", 0, null, null, null);
            }
            catch (Exception ex) { FrozenFail(s, ex); }
        }
        private void FrozenPressureEnd(LocalAtmosphereSolverPath path)
        {
            var s = frozenPressure;
            if (s == null || !s.Enabled) return;
            try
            {
                if (s.Before == null || s.After != null) throw new InvalidOperationException("Invalid capture sequence.");
                if (AmbientSurfacePressurePa != s.Ambient) throw new InvalidOperationException("Ambient changed inside solve.");
                s.Path = path.ToString(); s.Sweeps = LastSolveSweeps;
                s.After = FrozenReadRows(s);
                FrozenCoupledSnapshot(s, "final", LastSolveSweeps, null, null, null);
            }
            catch (Exception ex) { FrozenFail(s, ex); }
        }
        // Restricted observation only; no writes to native pressure or coefficients.
        // For the offline propagation audit, record every complete red/black sweep
        // and coarse update, and check the effective RHS at the sweep boundary.
        private void FrozenRoundoffStage(string stage, int sweep, float[] omega = null, float[] effectiveRhs = null)
        {
            var s = frozenPressure;
            if (s == null || !s.Enabled || s.RoundoffError != null || s.Cells.Length != 297 ||
                (s.DuctCells != null && !s.AtmosphericCorrection)) return;
            using (E4Timing.Scope timing = E4Timing.Begin(E4Timing.Event.FrozenHistory))
            try
            {
                if (stage == "beforeSweep")
                {
                    if (omega == null || effectiveRhs == null) throw new InvalidOperationException("Missing sweep inputs.");
                    if (s.RoundoffOmega == null)
                    {
                        s.RoundoffOmega = new float[s.Cells.Length];
                        for (int k = 0; k < s.Cells.Length; k++) s.RoundoffOmega[k] = omega[s.Cells[k]];
                    }
                    for (int k = 0; k < s.Cells.Length; k++)
                    {
                        int i = s.Cells[k];
                        if (omega[i] != s.RoundoffOmega[k] || !(omega[i] > 0f && omega[i] < 2f)
                            || effectiveRhs[i] != compRhs[i])
                            throw new InvalidOperationException("Changed or unsupported isolated sweep input.");
                    }
                }
                if (s.RoundoffOmega == null || s.RoundoffStages.Count >= 80 || s.Cells.Length > 512)
                    throw new InvalidOperationException("Roundoff history capture bounds.");
                var rows = FrozenReadRows(s);
                for (int k = 0; k < rows.Length; k++)
                    for (int j = 0; j < rows[k].Length; j++)
                        if (j != 7 && rows[k][j] != s.Before[k][j])
                            throw new InvalidOperationException("Roundoff history operator/input changed.");
                var b = new StringBuilder();
                b.Append("{\"stage\":"); MatrixTraceString(b, stage);
                b.Append(",\"sweep\":").Append(sweep).Append(",\"p\":");
                MatrixTraceArray(b, rows.Length, k => rows[k][7]);
                s.RoundoffStages.Add(b.Append('}').ToString());
            }
            catch (Exception ex) { s.RoundoffError = ex.GetType().Name + ": " + ex.Message; }
        }

        private static void FrozenWriteRows(StringBuilder b, double[][] rows)
        {
            if (rows == null) { b.Append("null"); return; }
            b.Append('[');
            for (int i = 0; i < rows.Length; i++)
            {
                if (i > 0) b.Append(','); double[] row = rows[i];
                MatrixTraceArray(b, row.Length, j => row[j]);
            }
            b.Append(']');
        }
        internal string ExportFrozenPressure(string runId, int mapId, int tick)
        {
            var s = frozenPressure;
            if (s == null) throw new InvalidOperationException("Missing frozen pressure session.");
            var b = new StringBuilder();
            b.Append("{\"schema\":\"ao.frozen-pressure-isolated.v1\",\"runId\":"); MatrixTraceString(b, runId);
            b.Append(",\"assemblyMvid\":"); MatrixTraceString(b, typeof(LocalAtmosphereEngine).Assembly.ManifestModule.ModuleVersionId.ToString("D"));
            b.Append(",\"mapId\":").Append(mapId).Append(",\"width\":").Append(Width).Append(",\"height\":").Append(Height)
                .Append(",\"startTick\":").Append(s.StartTick).Append(",\"exportTick\":").Append(tick)
                .Append(",\"solves\":").Append(s.Solves).Append(",\"sweeps\":").Append(s.Sweeps)
                .Append(",\"enabled\":").Append(s.Enabled ? "true" : "false").Append(",\"error\":"); MatrixTraceString(b, s.Error);
            b.Append(",\"path\":"); MatrixTraceString(b, s.Path);
            b.Append(",\"dt\":"); MatrixTraceNumber(b, s.Dt);
            b.Append(",\"acceleration\":"); MatrixTraceNumber(b, s.Acceleration);
            b.Append(",\"h\":"); MatrixTraceNumber(b, s.H);
            b.Append(",\"toSolver\":"); MatrixTraceNumber(b, s.ToSolver);
            b.Append(",\"ambientPa\":"); MatrixTraceNumber(b, s.Ambient);
            b.Append(",\"referencePa\":"); MatrixTraceNumber(b, s.Reference);
            b.Append(",\"ports\":"); if (s.Ports == null) b.Append("null"); else MatrixTraceArray(b, s.Ports.Length, i => s.Ports[i]);
            b.Append(",\"columns\":[\"cell\",\"mask\",\"roof\",\"alpha\",\"beta\",\"pn\",\"rhs\",\"p\",\"storedPa\",\"left\",\"right\",\"down\",\"up\",\"diag32\",\"enclosure\",\"aggregate\",\"enclosureCount\",\"aggregateCount\",\"externalDivergence\",\"tempC\"]");
            if (s.PostSmooth) b.Append(",\"frozenPostSmooth\":true");
            if (s.TerminalProjection) b.Append(",\"frozenTerminalProjection\":true");
            b.Append(",\"physicalFaces\":"); FrozenWriteRows(b, s.PhysicalFaces);
            b.Append(",\"before\":"); FrozenWriteRows(b, s.Before);
            b.Append(",\"after\":"); FrozenWriteRows(b, s.After);
            if (s.RoundoffOmega != null || s.RoundoffError != null)
            {
                b.Append(",\"roundoffHistory\":{\"schema\":\"ao.frozen-roundoff-history.v1\",\"error\":");
                MatrixTraceString(b, s.RoundoffError);
                b.Append(",\"omega\":");
                if (s.RoundoffOmega == null) b.Append("null");
                else MatrixTraceArray(b, s.RoundoffOmega.Length, k => s.RoundoffOmega[k]);
                b.Append(",\"stages\":[").Append(string.Join(",", s.RoundoffStages)).Append("]}");
            }
            b.Append('}');
            if (Encoding.UTF8.GetByteCount(b.ToString()) > 16 * 1024 * 1024 - 3)
                throw new InvalidOperationException("Frozen pressure byte cap exceeded.");
            return b.ToString();
        }
    }
}
