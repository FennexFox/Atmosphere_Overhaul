using System;
using System.Collections.Generic;
using System.Text;

namespace AtmosphereOverhaul.Simulation
{
    public sealed partial class LocalAtmosphereEngine
    {
        // B v4 observation only. No writes to solver, duct or vent arrays.
        private static readonly string[] VentTransitionStages = {
            "beforeVent", "setup", "solved", "conductanceUpdated", "gradient",
            "projectionEnd", "beforeClamp", "afterClamp", "afterJets", "finalized", "observed"
        };
        private sealed class VentTransitionSession
        {
            internal bool Enabled = true;
            internal int Vent, Started, Bytes, Sweeps;
            internal int[] Cells;
            internal float Dt, Acceleration, H, ToSolver;
            internal string Error, Path;
            internal List<string> Stages;
            internal readonly List<string> Cycles = new List<string>();
        }
        private VentTransitionSession ventTransition;
        internal void StartVentTransition(int vent, int[] cells)
        {
            if (ventTransition != null && ventTransition.Enabled)
                throw new InvalidOperationException("Vent transition already active.");
            if (cells == null || cells.Length != 31 || vent < 0 || vent >= Size)
                throw new InvalidOperationException("Unsupported vent transition geometry.");
            int previous = -1; bool found = false;
            foreach (int c in cells)
            {
                if (c <= previous || !CoupledCoarseInterior(c))
                    throw new InvalidOperationException("Invalid vent transition membership.");
                previous = c; found |= c == vent;
            }
            if (!found) throw new InvalidOperationException("Missing vent cell.");
            ventTransition = new VentTransitionSession { Vent = vent, Cells = (int[])cells.Clone() };
        }
        internal void StopVentTransition()
        {
            if (ventTransition != null) ventTransition.Enabled = false;
        }
        private static void VentTransitionFail(VentTransitionSession s, Exception ex)
        {
            s.Error = ex.GetType().Name + ": " + ex.Message;
        }
        private void VentTransitionBegin(float dt, float acceleration, float h, float toSolver)
        {
            var s = ventTransition;
            if (s == null || !s.Enabled || s.Error != null) return;
            try
            {
                if (s.Stages != null || s.Started != s.Cycles.Count || s.Started >= 40)
                    throw new InvalidOperationException("Unexpected vent transition solve boundary.");
                s.Started++; s.Dt = dt; s.Acceleration = acceleration; s.H = h; s.ToSolver = toSolver;
                s.Stages = new List<string>();
                s.Path = null; s.Sweeps = 0;
                VentTransitionStage("beforeVent");
            }
            catch (Exception ex) { VentTransitionFail(s, ex); }
        }
        private void VentTransitionSolved(LocalAtmosphereSolverPath path)
        {
            var s = ventTransition;
            if (s == null || !s.Enabled || s.Error != null) return;
            s.Path = path.ToString(); s.Sweeps = LastSolveSweeps;
            VentTransitionStage("solved", true);
        }
        // Coefficients are meaningful only at setup/solved. Later solver-unit
        // pressure is observational, not a replacement for StoredPressurePa.
        private void VentTransitionStage(string stage, bool coefficients = false)
        {
            var s = ventTransition;
            if (s == null || !s.Enabled || s.Error != null) return;
            try
            {
                if (s.Stages == null || s.Stages.Count >= VentTransitionStages.Length ||
                    VentTransitionStages[s.Stages.Count] != stage ||
                    coefficients != (stage == "setup" || stage == "solved"))
                    throw new InvalidOperationException("Unexpected vent transition stage: " + stage);
                var b = new StringBuilder();
                b.Append("{\"stage\":"); MatrixTraceString(b, stage);
                b.Append(",\"ambientPa\":"); MatrixTraceNumber(b, AmbientSurfacePressurePa);
                b.Append(",\"chokeActive\":").Append(chokeActive ? "true" : "false");
                b.Append(",\"chokeFactor\":");
                if (chokeActive) MatrixTraceArray(b, 2, k => chokeX[s.Vent - 1 + k]);
                else b.Append("null");
                int v = -1;
                if (Vents != null)
                    for (int k = 0; k < Vents.Count; k++)
                        if (Vents.Cell[k] == s.Vent)
                        {
                            if (v >= 0 || !Vents.AxisX[k])
                                throw new InvalidOperationException("Unexpected vent orientation or duplicate.");
                            v = k;
                        }
                b.Append(",\"ventLimit\":");
                if (v < 0) b.Append("null");
                else MatrixTraceNumber(b, Vents.Limit[v]);
                b.Append(",\"ventFaces\":");
                if (v < 0) b.Append("null");
                else MatrixTraceArray(b, 2, k => Vents.Face[2*v+k]);
                b.Append(",\"conductance\":");
                if (v < 0) b.Append("null");
                else MatrixTraceArray(b, 2, k => Vents.Conductance[2*v+k]);
                b.Append(",\"rows\":[");
                var p = Pressure.Read;
                for (int k = 0; k < s.Cells.Length; k++)
                {
                    if (k > 0) b.Append(',');
                    int c = s.Cells[k];
                    double[] row = { c, ObstacleMask[c], RoofMask[c], StoredPressurePa[c], p[c],
                        VelocityX.Read[c], VelocityZ.Read[c], Temperature.Read[c],
                        FaceOpenX[c-1], FaceOpenX[c], FaceOpenZ[c-Width], FaceOpenZ[c],
                        p[c-1], p[c+1], p[c-Width], p[c+Width],
                        coefficients ? compAlpha[c] : 0d, coefficients ? compBeta[c] : 0d,
                        coefficients ? compPn[c] : 0d, coefficients ? compRhs[c] : 0d };
                    MatrixTraceArray(b, coefficients ? 20 : 16, i => row[i]);
                }
                b.Append(']');
                if (coefficients)
                {
                    var net = Ducts;
                    if (net == null || !net.Prepared || net.Grilles.Length == 0 ||
                        net.Grilles.Length > 64 || nozzlePumps.Count != 0)
                        throw new InvalidOperationException("Unsupported vent transition duct/nozzle state.");
                    int n = net.Grilles.Length;
                    b.Append(",\"ports\":"); MatrixTraceArray(b, n, k => net.Grilles[k].Port);
                    b.Append(",\"F0\":"); MatrixTraceArray(b, n, k => net.F0s[k]);
                    b.Append(",\"Y\":"); MatrixTraceMatrix(b, MatrixTracePortMatrix(net));
                    b.Append(",\"portPressure\":"); MatrixTraceArray(b, n, k => p[net.Grilles[k].Port]);
                    b.Append(",\"workingFlow\":"); MatrixTraceArray(b, n, k => net.Fs[k]);
                    b.Append(",\"recordedFlow\":"); MatrixTraceArray(b, n, k => net.FRecorded[k]);
                    b.Append(",\"recordedPressure\":"); MatrixTraceArray(b, n, k => net.PortEvalUnits[k]);
                    b.Append(",\"recorded\":").Append(net.Recorded ? "true" : "false");
                    b.Append(",\"paPerUnit\":"); MatrixTraceNumber(b, net.PaPerUnit);
                    b.Append(",\"fPerQ\":"); MatrixTraceNumber(b, net.FPerQ);
                }
                string json = b.Append('}').ToString();
                int bytes = Encoding.UTF8.GetByteCount(json);
                if (bytes > 128000 || bytes > 14*1024*1024 - s.Bytes)
                    throw new InvalidOperationException("Vent transition byte cap.");
                s.Stages.Add(json); s.Bytes += bytes;
            }
            catch (Exception ex) { VentTransitionFail(s, ex); }
        }
        // At the same synchronized observation as vent.csv, after the
        // map-component's remaining transport and velocity-delta operations.
        internal void VentTransitionObserved(int cycle, int tick, bool open)
        {
            var s = ventTransition;
            if (s == null || !s.Enabled || s.Error != null || cycle == 0) return;
            try
            {
                if (cycle != s.Started || cycle != s.Cycles.Count + 1 || s.Path == null || s.Sweeps <= 0)
                    throw new InvalidOperationException("Vent transition observation identity.");
                VentTransitionStage("observed");
                if (s.Error != null) return;
                var b = new StringBuilder();
                b.Append("{\"cycle\":").Append(cycle).Append(",\"gameTick\":").Append(tick)
                    .Append(",\"open\":").Append(open ? "true" : "false")
                    .Append(",\"sweeps\":").Append(s.Sweeps).Append(",\"path\":"); MatrixTraceString(b, s.Path);
                b.Append(",\"dt\":"); MatrixTraceNumber(b, s.Dt);
                b.Append(",\"acceleration\":"); MatrixTraceNumber(b, s.Acceleration);
                b.Append(",\"h\":"); MatrixTraceNumber(b, s.H);
                b.Append(",\"toSolver\":"); MatrixTraceNumber(b, s.ToSolver);
                b.Append(",\"stages\":[").Append(string.Join(",", s.Stages)).Append("]}");
                s.Cycles.Add(b.ToString()); s.Stages = null;
            }
            catch (Exception ex) { VentTransitionFail(s, ex); }
        }
        internal string ExportVentTransition(string runId, int mapId)
        {
            var s = ventTransition;
            if (s == null || s.Enabled) throw new InvalidOperationException("Missing stopped vent transition session.");
            var b = new StringBuilder();
            b.Append("{\"schema\":\"ao.vent-transition.v1\",\"runId\":"); MatrixTraceString(b, runId);
            b.Append(",\"assemblyMvid\":");
            MatrixTraceString(b, typeof(LocalAtmosphereEngine).Assembly.ManifestModule.ModuleVersionId.ToString("D"));
            b.Append(",\"mapId\":").Append(mapId).Append(",\"width\":").Append(Width)
                .Append(",\"height\":").Append(Height).Append(",\"vent\":").Append(s.Vent)
                .Append(",\"started\":").Append(s.Started).Append(",\"enabled\":false,\"error\":");
            MatrixTraceString(b, s.Error);
            b.Append(",\"unfinished\":").Append(s.Stages != null ? "true" : "false");
            b.Append(",\"columns\":[\"cell\",\"mask\",\"roof\",\"storedPa\",\"p\",\"vx\",\"vz\",\"tempC\",")
                .Append("\"left\",\"right\",\"down\",\"up\",\"pLeft\",\"pRight\",\"pDown\",\"pUp\",\"alpha\",\"beta\",\"pn\",\"rhs\"]");
            b.Append(",\"cycles\":[").Append(string.Join(",", s.Cycles)).Append("]}");
            string json = b.ToString();
            if (Encoding.UTF8.GetByteCount(json) > 16*1024*1024-3)
                throw new InvalidOperationException("Vent transition export byte cap.");
            return json;
        }
    }
}
