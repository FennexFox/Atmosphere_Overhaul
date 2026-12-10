using System;
using System.Collections.Generic;
using System.Globalization;
using System.Text;

namespace AtmosphereOverhaul.Simulation
{
    public sealed partial class LocalAtmosphereEngine
    {
        // Developer-only bounded trace of the *same* prepared linearization used
        // by the solver. No pressure/flow writes; no diagnostic I/O on the worker.
        // Start/stop/export on the map thread under engineLock (or at regression
        // synchronization boundaries). IDs are local to each snapshot.
        private const int MatrixTraceMaxSolves = 40, MatrixTraceMaxCorrections = 120, MatrixTraceMaxPorts = 64;
        private MatrixTraceSession matrixTrace;
        private MatrixTraceSession matrixTraceSolve;

        private sealed class MatrixTraceSession
        {
            internal int StartTick, SolvesStarted, Errors;
            internal bool Enabled = true;
            internal string LastError;
            internal bool CBaseSweep;
            internal string ControlRoot, ControlMarkerError;
            internal bool ControlMarkerExists, ControlMarkerValid;
            internal int[] CBaseCells, CBaseHalo;
            internal string CBaseBefore, CBaseAfter;
            internal Dictionary<string, int[]> Regions;
            internal readonly List<string> Corrections = new List<string>();
            internal readonly List<string> Solves = new List<string>();
            internal List<string> B04ControlRows;
            internal List<string> B05ControlRows;
            internal List<string> B06R10ControlRows;
        }

        private sealed class MatrixTraceCorrection
        {
            internal MatrixTraceSession Session;
            internal CoupledCoarseSystem System;
            internal DuctNetwork Net;
            internal StringBuilder Json;
        }

        internal void StartMatrixTrace(int tick, Dictionary<string, int[]> regions = null)
        {
            matrixTrace = new MatrixTraceSession { StartTick = tick, Regions = regions,
                CBaseSweep = Environment.GetEnvironmentVariable("AO_REGRESSION_C_BASE_SWEEP") == "1" };
            // This session is created on the map thread before its first worker.
            PrepareControlMarker(matrixTrace);
        }

        internal void StopMatrixTrace() { if (matrixTrace != null) matrixTrace.Enabled = false; }
        // Read-only test observation of the actual capture session.
        internal bool RegressionMatrixTraceEnabled => matrixTrace != null && matrixTrace.Enabled;

        internal string ExportMatrixTrace(int mapId, int tick)
        {
            var s = matrixTrace;
            if (s == null) return null;
            var b = new StringBuilder();
            b.Append("{\"schema\":\"ao.coarse-matrix-trace.v1\",\"assemblyMvid\":\"")
                .Append(typeof(LocalAtmosphereEngine).Assembly.ManifestModule.ModuleVersionId.ToString("D"))
                .Append("\",\"mapId\":").Append(mapId).Append(",\"width\":").Append(Width)
                .Append(",\"height\":").Append(Height).Append(",\"startTick\":").Append(s.StartTick)
                .Append(",\"exportTick\":").Append(tick).Append(",\"solvesStarted\":").Append(s.SolvesStarted)
                .Append(",\"maxSolves\":").Append(MatrixTraceMaxSolves).Append(",\"maxCorrections\":").Append(MatrixTraceMaxCorrections)
                .Append(",\"errors\":").Append(s.Errors).Append(",\"lastError\":");
            MatrixTraceString(b, s.LastError);
            b.Append(",\"corrections\":[").Append(string.Join(",", s.Corrections)).Append("],\"solveEnds\":[")
                .Append(string.Join(",", s.Solves)).Append(']');
            if (s.B04ControlRows != null)
                b.Append(",\"b04ControlRows\":{\"schema\":\"ao.b04.control-rows.v1\",\"samples\":[")
                    .Append(string.Join(",", s.B04ControlRows)).Append("]}");
            if (s.B05ControlRows != null)
                b.Append(",\"b05ControlRows\":{\"schema\":\"ao.b05.control-rows.v1\",\"samples\":[")
                    .Append(string.Join(",", s.B05ControlRows)).Append("]}");
            if (s.B06R10ControlRows != null)
                b.Append(",\"b06R10ControlRows\":{\"schema\":\"ao.b06.r10-control-rows.v1\",\"samples\":[")
                    .Append(string.Join(",", s.B06R10ControlRows)).Append("]}");
            if (s.CBaseSweep)
            {
                b.Append(",\"baseSweep\":{\"schema\":\"ao.c.base-sweep.v1\",\"before\":")
                    .Append(s.CBaseBefore ?? "null").Append(",\"after\":")
                    .Append(s.CBaseAfter ?? "null").Append('}');
            }
            return b.Append('}').ToString();
        }

        private static void MatrixTraceString(StringBuilder b, string value)
        {
            if (value == null) { b.Append("null"); return; }
            b.Append('"');
            foreach (char c in value)
            {
                if (c == '"' || c == '\\') b.Append('\\').Append(c);
                else if (c < 32) b.Append("\\u").Append(((int)c).ToString("x4", CultureInfo.InvariantCulture));
                else b.Append(c);
            }
            b.Append('"');
        }

        private static void MatrixTraceNumber(StringBuilder b, double v)
        {
            b.Append(CoupledCoarseFinite(v) ? v.ToString("R", CultureInfo.InvariantCulture) : "null");
        }

        private static void MatrixTraceArray(StringBuilder b, int n, Func<int, double> value)
        {
            b.Append('[');
            for (int i = 0; i < n; i++) { if (i > 0) b.Append(','); MatrixTraceNumber(b, value(i)); }
            b.Append(']');
        }

        private static void MatrixTraceMatrix(StringBuilder b, double[,] a)
        {
            b.Append('[');
            for (int i = 0; i < a.GetLength(0); i++)
            {
                if (i > 0) b.Append(',');
                int row = i;
                MatrixTraceArray(b, a.GetLength(1), j => a[row, j]);
            }
            b.Append(']');
        }

        private static void MatrixTraceError(MatrixTraceSession s, Exception ex)
        {
            if (s == null) return;
            s.Errors++;
            s.LastError = ex.GetType().Name + ": " + ex.Message;
            s.Enabled = false; // Never turn a diagnostic failure into a solver failure.
        }

        private void MatrixTraceBeginSolve()
        {
            var s = matrixTrace;
            matrixTraceSolve = s != null && s.Enabled && s.SolvesStarted < MatrixTraceMaxSolves ? s : null;
            if (matrixTraceSolve != null) s.SolvesStarted++;
        }

        private static double[,] MatrixTracePortMatrix(DuctNetwork net)
        {
            int n = net.Grilles.Length;
            var y = new double[n, n];
            for (int k = 0; k < net.ComponentCount; k++)
            {
                int count = net.ComponentGrilleCount[k], start = net.ComponentGrilleStart[k], off = net.ComponentYOffset[k];
                for (int i = 0; i < count; i++)
                    for (int j = 0; j < count; j++)
                        y[net.ComponentGrilles[start + i], net.ComponentGrilles[start + j]] = net.Ys[off + i * count + j];
            }
            return y;
        }

        // Phase 3.5-C nominal probe. All grilles are included; the open
        // outside atmosphere is NOT treated as a complete enclosure. Capture
        // each 7x7 port patch and one stencil halo, plus old neighbours of halo
        // cells, so red/black dependencies can be independently replayed.
        // No solver writes, no extra sweep, no stiffness escalation.
        private void MatrixTraceCBaseSweep(bool before, float[] omega, float[] effectiveRhs)
        {
            var session = matrixTraceSolve;
            if (session == null || !session.Enabled || !session.CBaseSweep) return;
            try
            {
                var net = Ducts;
                if (session.SolvesStarted != 1 || net == null || !net.Prepared ||
                    net.Grilles.Length != 2 || net.ComponentCount != 1 || net.Skies.Length != 0 ||
                    net.RegressionImpedanceDivisor != 1 || nozzlePumps.Count != 0 ||
                    effectiveRhs == null || effectiveRhs.Length != Size)
                    throw new InvalidOperationException("C base sweep requires nominal passive two-port solve.");
                for (int f = 0; f < net.Fans.Length; f++)
                    if (net.FanSpeed[f] != 0 || net.RegressionFanSpin(f) != 0)
                        throw new InvalidOperationException("C base sweep requires passive fans.");
                var p = Pressure.Read;
                if (before)
                {
                    if (session.CBaseBefore != null || session.CBaseAfter != null || LastSolveSweeps != 0)
                        throw new InvalidOperationException("Duplicate C base sweep start.");
                    var cells = new SortedSet<int>();
                    foreach (var g in net.Grilles)
                    {
                        int c = g.Port, x = c % Width, z = c / Width;
                        if (x < 5 || x >= Width - 5 || z < 5 || z >= Height - 5 || !g.Floor || ObstacleMask[c] <= 0f)
                            throw new InvalidOperationException("C base sweep port boundary.");
                        for (int dz = -3; dz <= 3; dz++) for (int dx = -3; dx <= 3; dx++)
                        {
                            int i = c + dz * Width + dx;
                            if (ObstacleMask[i] > 0f) cells.Add(i);
                        }
                    }
                    var halo = new SortedSet<int>();
                    foreach (int c in cells)
                    {
                        int[] ns = { c - 1, c + 1, c - Width, c + Width };
                        float[] ws = { FaceOpenX[c - 1], FaceOpenX[c], FaceOpenZ[c - Width], FaceOpenZ[c] };
                        for (int j = 0; j < 4; j++) if (ws[j] != 0f && !cells.Contains(ns[j])) halo.Add(ns[j]);
                    }
                    if (cells.Count == 0 || cells.Count + halo.Count > 256)
                        throw new InvalidOperationException("C base sweep support cap.");
                    session.CBaseCells = new int[cells.Count]; cells.CopyTo(session.CBaseCells);
                    session.CBaseHalo = new int[halo.Count]; halo.CopyTo(session.CBaseHalo);
                }
                else if (session.CBaseBefore == null || session.CBaseAfter != null || LastSolveSweeps != 1)
                    throw new InvalidOperationException("Missing C base sweep start.");
                for (int g = 0; g < net.Grilles.Length; g++)
                    if (!net.GrilleIsOpen(g) || net.GrilleComponent[g] != 0 || Array.BinarySearch(session.CBaseCells, net.Grilles[g].Port) < 0)
                        throw new InvalidOperationException("C base sweep port support changed.");
                var b = new StringBuilder();
                b.Append("{\"sweep\":").Append(LastSolveSweeps).Append(",\"method\":"); MatrixTraceString(b, omega == null ? "Jacobi" : "Sor");
                b.Append(",\"ports\":"); MatrixTraceArray(b, net.Grilles.Length, g => net.Grilles[g].Port);
                b.Append(",\"Y\":"); MatrixTraceMatrix(b, MatrixTracePortMatrix(net));
                b.Append(",\"F0\":"); MatrixTraceArray(b, net.Grilles.Length, g => net.F0s[g]);
                b.Append(",\"paPerUnit\":"); MatrixTraceNumber(b, net.PaPerUnit);
                b.Append(",\"fPerQ\":"); MatrixTraceNumber(b, net.FPerQ);
                b.Append(",\"flowRelaxation\":"); MatrixTraceNumber(b, CoupledDuctRhsRelaxation);
                b.Append(",\"workingFlow\":"); MatrixTraceArray(b, net.Grilles.Length, g => net.Fs[g]);
                var exact = new double[net.Grilles.Length]; net.EvaluateFlows(p, exact, null);
                b.Append(",\"exactFlow\":"); MatrixTraceArray(b, exact.Length, g => exact[g]);
                b.Append(",\"recorded\":").Append(net.Recorded ? "true" : "false");
                b.Append(",\"recordedFlow\":"); MatrixTraceArray(b, net.Grilles.Length, g => net.FRecorded[g]);
                b.Append(",\"recordedPressure\":"); MatrixTraceArray(b, net.Grilles.Length, g => net.PortEvalUnits[g]);
                b.Append(",\"rows\":"); MatrixTraceCBaseRows(b, session.CBaseCells, p, omega, effectiveRhs);
                b.Append(",\"halo\":"); MatrixTraceCBaseRows(b, session.CBaseHalo, p, omega, effectiveRhs);
                string frame = b.Append('}').ToString();
                if (frame.Length > 256 * 1024) throw new InvalidOperationException("C base sweep frame cap.");
                if (before) session.CBaseBefore = frame; else session.CBaseAfter = frame;
            }
            catch (Exception ex) { MatrixTraceError(session, ex); }
        }

        private void MatrixTraceCBaseRows(StringBuilder b, int[] cells, float[] p, float[] omega, float[] effectiveRhs)
        {
            b.Append('[');
            for (int k = 0; k < cells.Length; k++)
            {
                if (k != 0) b.Append(',');
                int i = cells[k];
                float fl = FaceOpenX[i - 1], fr = FaceOpenX[i], fd = FaceOpenZ[i - Width], fu = FaceOpenZ[i];
                float diag = fl + fr + fd + fu + compAlpha[i] + compBeta[i];
                double[] row = { i, ObstacleMask[i], compAlpha[i], compBeta[i], compPn[i], compRhs[i], effectiveRhs[i], p[i],
                    omega == null ? 1f : omega[i], fl, fr, fd, fu, diag, p[i - 1], p[i + 1], p[i - Width], p[i + Width] };
                MatrixTraceArray(b, row.Length, j => row[j]);
            }
            b.Append(']');
        }

        private MatrixTraceCorrection MatrixTraceBefore(string kind, int sweep)
        {
            var session = matrixTraceSolve;
            DuctNetwork net = Ducts;
            if (session == null || !session.Enabled || session.Corrections.Count >= MatrixTraceMaxCorrections
                || net == null || !net.Prepared || net.Grilles.Length == 0) return null;
            try
            {
                int n = net.Grilles.Length;
                if (n > MatrixTraceMaxPorts) throw new InvalidOperationException("Matrix trace port limit exceeded.");
                var p = Pressure.Read;
                string skip;
                var s = BuildCoupledCoarseSystem(net, p, out skip);
                var y = MatrixTracePortMatrix(net);
                var b = new StringBuilder();
                b.Append("{\"solve\":").Append(session.SolvesStarted).Append(",\"sweep\":").Append(sweep)
                    .Append(",\"kind\":"); MatrixTraceString(b, kind);
                b.Append(",\"paPerUnit\":"); MatrixTraceNumber(b, net.PaPerUnit);
                b.Append(",\"fPerQ\":"); MatrixTraceNumber(b, net.FPerQ);
                b.Append(",\"ambientPa\":"); MatrixTraceNumber(b, AmbientSurfacePressurePa);
                b.Append(",\"stiffnessDivisor\":").Append(net.RegressionImpedanceDivisor);
                b.Append(",\"dt\":"); MatrixTraceNumber(b, net.LastDt);
                b.Append(",\"nozzleCount\":").Append(nozzlePumps.Count).Append(",\"ductComponents\":").Append(net.ComponentCount)
                    .Append(",\"ductNodes\":").Append(net.NodeCount).Append(",\"basisSkip\":"); MatrixTraceString(b, skip);
                b.Append(",\"skyPorts\":").Append(net.Skies.Length);
                if (session.Regions != null) { b.Append(",\"nozzles\":"); MatrixTraceNozzles(b); }
                b.Append(",\"chains\":[");
                for (int k = 0; k < net.ChainCount; k++)
                {
                    if (k > 0) b.Append(',');
                    int a = net.ChainStart[k], z = net.ChainEnd[k];
                    b.Append("{\"startKey\":").Append(a).Append(",\"endKey\":").Append(z)
                        .Append(",\"startCell\":").Append(net.NodeCell[net.KeyNode[a]])
                        .Append(",\"endCell\":").Append(net.NodeCell[net.KeyNode[z]])
                        .Append(",\"component\":").Append(net.KeyComponent[a])
                        .Append(",\"length\":"); MatrixTraceNumber(b, net.ChainLength[k]);
                    b.Append(",\"turns\":").Append(net.ChainTurns[k]).Append(",\"fanCount\":").Append(net.ChainFanCount[k]).Append('}');
                }
                b.Append("],\"fans\":[");
                for (int f = 0; f < net.Fans.Length; f++)
                {
                    if (f > 0) b.Append(',');
                    var fan = net.Fans[f];
                    b.Append("{\"cell\":").Append(fan.Cell).Append(",\"dirX\":").Append(fan.DirX)
                        .Append(",\"dirZ\":").Append(fan.DirZ).Append(",\"chain\":").Append(net.FanChain[f])
                        .Append(",\"command\":"); MatrixTraceNumber(b, net.FanSpeed[f]);
                    b.Append(",\"spin\":"); MatrixTraceNumber(b, net.RegressionFanSpin(f)); b.Append('}');
                }
                b.Append("],\"ports\":[");
                for (int g = 0; g < n; g++)
                {
                    if (g > 0) b.Append(',');
                    int c = net.Grilles[g].Port;
                    int comp = (uint)c < (uint)Size ? AirMoverComponentOf(c) : 0;
                    int e = enclosureOf == null || (uint)c >= (uint)Size ? 0 : enclosureOf[c];
                    int a = aggregateOf == null || (uint)c >= (uint)Size ? 0 : aggregateOf[c];
                    b.Append("{\"x\":").Append(c % Width).Append(",\"z\":").Append(c / Width)
                        .Append(",\"ductCell\":").Append(net.Grilles[g].Duct).Append(",\"ductKey\":").Append(net.GrilleKey[g]).Append(",\"ductComponent\":").Append(net.GrilleComponent[g])
                        .Append(",\"floor\":").Append(net.Grilles[g].Floor ? "true" : "false")
                        .Append(",\"hidden\":").Append(net.Grilles[g].Hidden ? "true" : "false")
                        .Append(",\"airComponent\":").Append(comp).Append(",\"airCells\":")
                        .Append(comp > 0 && comp < airMoverComponentCount.Count ? airMoverComponentCount[comp] : 0)
                        .Append(",\"airOpen\":").Append(comp > 0 && comp < airMoverOpenComponents.Count && airMoverOpenComponents[comp] ? "true" : "false")
                        .Append(",\"enclosure\":").Append(e).Append(",\"enclosureCells\":").Append(e > 0 && e < enclosureCount.Count ? enclosureCount[e] : 0)
                        .Append(",\"aggregate\":").Append(a).Append(",\"group\":").Append(s == null ? -1 : s.PortGroup[g])
                        .Append(",\"roomResistance\":"); MatrixTraceNumber(b, net.GrilleRoomResistance == null ? double.NaN : net.GrilleRoomResistance[g]);
                    b.Append(",\"open\":").Append(net.GrilleIsOpen(g) ? "true" : "false");
                    b.Append(",\"opening\":"); MatrixTraceNumber(b, net.GrilleOpening[g]);
                    b.Append(",\"portDiagonal\":"); MatrixTraceNumber(b, CoupledCoarseInterior(c) ? DuctPortDiagonal(c) : double.NaN);
                    b.Append('}');
                }
                b.Append("],\"Y\":"); MatrixTraceMatrix(b, y);
                b.Append(",\"F0\":"); MatrixTraceArray(b, n, g => net.F0s[g]);
                b.Append(",\"groups\":[");
                if (s != null)
                {
                    int m = s.Groups.Length;
                    for (int i = 0; i < m; i++)
                    {
                        if (i > 0) b.Append(',');
                        var group = s.Groups[i];
                        b.Append("{\"component\":").Append(group.Component).Append(",\"cells\":").Append(group.Cells.Length)
                            .Append(",\"anchorCell\":").Append(group.Cells[0]);
                        if (ExperimentalMultiAggregateBasis)
                        {
                            b.Append(",\"basisIndex\":").Append(i).Append(",\"aggregate\":").Append(group.Aggregate);
                            b.Append(",\"cellIds\":"); MatrixTraceArray(b, group.Cells.Length, k => group.Cells[k]);
                        }
                        else if (B04ControlSelected(session.SolvesStarted) || B05ControlSelected(session.SolvesStarted)
                            || B06R10ControlSelected(session.SolvesStarted))
                        {
                            b.Append(",\"cellIds\":"); MatrixTraceArray(b, group.Cells.Length, k => group.Cells[k]);
                        }
                        b.Append('}');
                    }
                    var yd = new double[m, m];
                    for (int i = 0; i < n; i++) for (int j = 0; j < n; j++)
                        if (s.PortGroup[i] >= 0 && s.PortGroup[j] >= 0) yd[s.PortGroup[i], s.PortGroup[j]] += y[i, j];
                    var a = new double[m, m];
                    for (int i = 0; i < m; i++) for (int j = 0; j < m; j++) a[i, j] = s.Matrix[i, j] - yd[i, j];
                    b.Append("],\"ZtAZ\":"); MatrixTraceMatrix(b, a);
                    b.Append(",\"ZtSYSZ\":"); MatrixTraceMatrix(b, yd);
                    b.Append(",\"C\":"); MatrixTraceMatrix(b, s.Matrix);
                }
                else b.Append(']');
                b.Append(",\"before\":"); MatrixTraceState(b, net, s);
                if (ExperimentalMultiAggregateBasis)
                {
                    b.Append(",\"basisRowsBefore\":");
                    MatrixTraceBasisRows(b, s);
                }
                return new MatrixTraceCorrection { Session = session, System = s, Net = net, Json = b };
            }
            catch (Exception ex) { MatrixTraceError(session, ex); return null; }
        }

        // Immediately after the original enclosure residual/weight division,
        // before the combined aggregate+enclosure shifts are applied to p.
        private void MatrixTraceLegacyStage(MatrixTraceCorrection trace)
        {
            if (trace == null) return;
            try
            {
                var net = trace.Net; var b = trace.Json;
                var ids = new SortedSet<int>();
                foreach (var g in net.Grilles) if (enclosureOf[g.Port] > 0) ids.Add(enclosureOf[g.Port]);
                b.Append(",\"legacyEnclosures\":["); bool first = true;
                foreach (int e in ids)
                {
                    if (!first) b.Append(','); first = false;
                    b.Append("{\"id\":").Append(e).Append(",\"cells\":").Append(enclosureCount[e]).Append(",\"weight\":");
                    MatrixTraceNumber(b, enclosureWeight[e]); b.Append(",\"residual\":"); MatrixTraceNumber(b, enclosureResidual[e]);
                    b.Append(",\"shiftUnits\":"); MatrixTraceNumber(b, coarseEnclosureShift[e]); b.Append('}');
                }
                b.Append("],\"portAggregateShiftUnits\":"); MatrixTraceArray(b, net.Grilles.Length, g => {
                    int a = aggregateOf[net.Grilles[g].Port]; return a > 0 ? aggregateShift[a] : 0d;
                });
                b.Append(",\"stageRecordedFlow\":"); MatrixTraceArray(b, net.Grilles.Length, g => net.FRecorded[g]);
            }
            catch (Exception ex) { MatrixTraceError(trace.Session, ex); }
        }

        private void MatrixTraceState(StringBuilder b, DuctNetwork net, CoupledCoarseSystem s)
        {
            int n = net.Grilles.Length; float[] p = Pressure.Read;
            var exact = new double[n]; net.EvaluateFlows(p, exact, null);
            b.Append("{\"portPressureUnits\":"); MatrixTraceArray(b, n, g => p[net.Grilles[g].Port]);
            b.Append(",\"exactFlow\":"); MatrixTraceArray(b, n, g => exact[g]);
            b.Append(",\"workingFlow\":"); MatrixTraceArray(b, n, g => net.Fs[g]);
            b.Append(",\"recorded\":").Append(net.Recorded ? "true" : "false");
            b.Append(",\"recordedFlow\":"); MatrixTraceArray(b, n, g => net.FRecorded[g]);
            b.Append(",\"recordedPressureUnits\":"); MatrixTraceArray(b, n, g => net.PortEvalUnits[g]);
            if (s != null)
            {
                var r = EvaluateCoupledCoarseResidual(net, s);
                b.Append(",\"projectedResidual\":"); MatrixTraceArray(b, r.Length, i => r[i]);
                b.Append(",\"groupMeanPressureUnits\":"); MatrixTraceArray(b, s.Groups.Length, i => {
                    double sum = 0; foreach (int c in s.Groups[i].Cells) sum += p[c]; return sum / s.Groups[i].Cells.Length;
                });
            }
            b.Append('}');
        }

        private void MatrixTraceAfter(MatrixTraceCorrection trace, CoupledCoarseResult? outcome = null)
        {
            if (trace == null || !trace.Session.Enabled) return;
            try
            {
                trace.Json.Append(",\"after\":"); MatrixTraceState(trace.Json, trace.Net, trace.System);
                if (ExperimentalMultiAggregateBasis)
                {
                    trace.Json.Append(",\"basisRowsAfter\":");
                    MatrixTraceBasisRows(trace.Json, trace.System);
                }
                if (outcome.HasValue)
                {
                    var value = outcome.Value;
                    trace.Json.Append(",\"coarseOutcome\":{\"status\":"); MatrixTraceString(trace.Json, value.Status.ToString());
                    trace.Json.Append(",\"reason\":"); MatrixTraceString(trace.Json, value.Reason);
                    trace.Json.Append('}');
                }
                trace.Session.Corrections.Add(trace.Json.Append('}').ToString());
            }
            catch (Exception ex) { MatrixTraceError(trace.Session, ex); }
        }

        // Detached restricted stencil. Only the B vent experiment enables
        // this extension; all rows and both pressure states are exported.
        private void MatrixTraceBasisRows(StringBuilder b, CoupledCoarseSystem s)
        {
            if (s == null) { b.Append("[]"); return; }
            int total = 0;
            foreach (var group in s.Groups) total += group.Cells.Length;
            if (total > CoupledCoarseMaxRefinedCells)
                throw new InvalidOperationException("Multi-aggregate trace cell limit.");
            b.Append('['); bool first = true;
            foreach (var group in s.Groups)
                foreach (int c in group.Cells)
                {
                    if (!first) b.Append(','); first = false;
                    double[] row = { c, s.Alpha[c], s.Beta[c], s.Pn[c], s.Rhs[c], s.P[c],
                        s.Fx[c-1], s.Fx[c], s.Fz[c-Width], s.Fz[c],
                        s.P[c-1], s.P[c+1], s.P[c-Width], s.P[c+Width] };
                    MatrixTraceArray(b, row.Length, k => row[k]);
                }
            b.Append(']');
        }

        private void MatrixTraceNozzles(StringBuilder b)
        {
            b.Append('[');
            for (int k = 0; k < nozzlePumps.Count; k++)
            {
                if (k > 0) b.Append(','); var p = nozzlePumps[k];
                b.Append("{\"inlet\":").Append(p.Inlet).Append(",\"outlet\":").Append(p.Outlet)
                    .Append(",\"inletComponent\":").Append(AirMoverComponentOf(p.Inlet))
                    .Append(",\"outletComponent\":").Append(AirMoverComponentOf(p.Outlet)).Append(",\"requested\":");
                MatrixTraceNumber(b, p.Requested); b.Append(",\"rate\":"); MatrixTraceNumber(b, p.Rate);
                b.Append(",\"footprint\":"); MatrixTraceArray(b, p.InletCells == null ? 0 : p.InletCells.Length, i => p.InletCells[i]);
                b.Append(",\"footprintComponents\":"); MatrixTraceArray(b, p.InletCells == null ? 0 : p.InletCells.Length, i => AirMoverComponentOf(p.InletCells[i])); b.Append('}');
            }
            b.Append(']');
        }
        // Same frozen final stencil, same exact duct response, for both paths.
        // Explicitly excludes nozzle pressure-edge terms (not a full residual on R12).
        private void MatrixTraceRegions(StringBuilder b, MatrixTraceSession s, DuctNetwork net)
        {
            float[] p = Pressure.Read;
            var exact = new double[net.Grilles.Length]; net.EvaluateFlows(p, exact, null);
            var byCell = new Dictionary<int, double>();
            for (int g = 0; g < exact.Length; g++)
            { int c = net.Grilles[g].Port; double old; byCell.TryGetValue(c, out old); byCell[c] = old + exact[g]; }
            b.Append(",\"regionResiduals\":{"); bool first = true;
            foreach (var region in s.Regions)
            {
                var r = new CoupledDiagnosticResidual();
                foreach (int c in region.Value)
                {
                    if (!CoupledCoarseInterior(c) || ObstacleMask[c] <= 0f) { r.Invalid++; continue; }
                    double fl = FaceOpenX[c-1], fr = FaceOpenX[c], fd = FaceOpenZ[c-Width], fu = FaceOpenZ[c];
                    double f; byCell.TryGetValue(c, out f);
                    double rhs = (double)compRhs[c] + (double)compAlpha[c] * compPn[c];
                    double v = (double)compRhs[c] + (double)compAlpha[c] * ((double)compPn[c] - p[c]) - (double)compBeta[c] * p[c]
                        + fl * ((double)p[c-1] - p[c]) + fr * ((double)p[c+1] - p[c])
                        + fd * ((double)p[c-Width] - p[c]) + fu * ((double)p[c+Width] - p[c]) - f;
                    r.Add(v, rhs, AmbientSurfacePressurePa + p[c] * net.PaPerUnit);
                }
                if (!first) b.Append(','); first = false; MatrixTraceString(b, region.Key); b.Append(":{"); r.AppendJson(b); b.Append('}');
            }
            b.Append('}');
        }
        private void MatrixTraceEndSolve(LocalAtmosphereSolverPath path)
        {
            var s = matrixTraceSolve; matrixTraceSolve = null;
            if (s == null || !s.Enabled) return;
            try
            {
                var b = new StringBuilder();
                b.Append("{\"solve\":").Append(s.SolvesStarted).Append(",\"sweeps\":").Append(LastSolveSweeps).Append(",\"path\":");
                MatrixTraceString(b, path.ToString());
                if (Ducts != null && Ducts.Prepared && Ducts.Grilles.Length <= MatrixTraceMaxPorts)
                {
                    b.Append(",\"final\":"); MatrixTraceState(b, Ducts, null);
                    if (s.Regions != null)
                    {
                        MatrixTraceRegions(b, s, Ducts);
                        b.Append(",\"nozzles\":"); MatrixTraceNozzles(b);
                        // SkyQ is finalized later in FinishStep; record prepared activity here.
                        b.Append(",\"activeSkyPorts\":"); int active = 0;
                        for (int k = 0; k < Ducts.Skies.Length; k++) if (Ducts.SkyActive(k)) active++;
                        b.Append(active);
                    }
                }
                s.Solves.Add(b.Append('}').ToString());
            }
            catch (Exception ex) { MatrixTraceError(s, ex); }
        }
    }
}
