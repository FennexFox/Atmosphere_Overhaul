using System;
using System.IO;
using System.Text;
using System.Globalization;

namespace AtmosphereOverhaul.Simulation
{
    internal sealed class B03bLiveProjectionStop : InvalidOperationException
    { internal B03bLiveProjectionStop() : base("B03b live pilot deliberate stop before gradient/transport") { } }

    public sealed partial class LocalAtmosphereEngine
    {
        internal const float B03bLiveAmbientPa = 2000f;
        internal const float B03bNominalAmbientPa = 90883.6484375f;
        // The alternate seed pair is an isolated, projection-only request.
        internal static bool B03bNominalRequested => GuardedPortRequest("DYNAMIC_PORT")=="1"
            && GuardedPortRequest("LOBE_PRESSURE_DIFFERENCE_PA")=="200";
        internal static float B03bExpectedAmbientPa => B03bNominalRequested ? B03bNominalAmbientPa : B03bLiveAmbientPa;
        internal static bool B03bNominalScopeAllowed => !B03bNominalRequested ||
            (GuardedPortRequest("DYNAMIC_PORT_COARSE")=="1" && GuardedPortRequest("B03B_TRANSPORT")=="0"
             && GuardedPortRequest("DYNAMIC_PORT_FAULT")=="None"
             && ((GuardedPortRequest("JACOBI_SWEEPS")=="0" && GuardedPortRequest("B03B_WEIGHTED_JACOBI")=="0")
                 || (GuardedPortRequest("JACOBI_SWEEPS")=="23" && GuardedPortRequest("B03B_WEIGHTED_JACOBI")=="1")));
        private const double B03bLiveMaxGaugePa = 2000d, B03bLiveMinAbsPa = 1000d, B03bLiveMaxStandardQ = .1d;
        internal bool B03bLiveOwned;
        internal float[] B03bLiveExpectedGauge;
        internal void B03bLiveCheckExpectedStored()
        {
            B03bNeed(B03bLiveExpectedGauge != null && B03bLiveExpectedGauge.Length == Size
                && StoredPressurePa != null && StoredPressurePa.Length == Size, "live initialized pressure shape");
            for (int i = 0; i < Size; i++)
                B03bNeed(StoredPressurePa[i] == B03bLiveExpectedGauge[i], "live initialized pressure changed cell=" + i);
        }
        private void B03bLiveCheckInitialSolve(float[] p, double paPerUnit)
        {
            B03bLiveCheckExpectedStored();
            B03bNeed(compPn != null && compPn.Length == Size, "live initial pn shape");
            for (int i = 0; i < Size; i++)
            {
                double gauge = B03bLiveExpectedGauge[i];
                B03bNeed(LiveFinite(compPn[i]) && Math.Abs(compPn[i] * paPerUnit - gauge) <= .001d
                    && Math.Abs(p[i] * paPerUnit - gauge) <= .001d, "live initial solve differs cell=" + i);
            }
        }
        private bool b03bLiveObservationComplete;
        private static bool LiveFinite(double v) => !double.IsNaN(v) && !double.IsInfinity(v);
        private void B03bLiveCheckPressure(float[] p, double paPerUnit, string stage)
        {
            float ambient=B03bExpectedAmbientPa;
            B03bNeed(AmbientSurfacePressurePa == ambient && LiveFinite(paPerUnit) && paPerUnit > 0d
                && p != null && p.Length == Size, "live pressure scale/ambient");
            for (int i=0;i<Size;i++)
            {
                double gauge = p[i] * paPerUnit;
                if (!LiveFinite(gauge) || Math.Abs(gauge) > B03bLiveMaxGaugePa ||
                    (ObstacleMask[i] > 0f && ambient + gauge < B03bLiveMinAbsPa))
                    throw new InvalidOperationException("B03b live pilot: pressure guard " + stage + " cell=" + i
                        + " gaugePa=" + gauge.ToString("R",CultureInfo.InvariantCulture));
            }
        }
        internal void B03bLiveCheckStoredField() => B03bLiveCheckPressure(StoredPressurePa, 1d, "stored");
        private void B03bLiveCheckOperator(float[] beta,float[] rhs)
        {
            if (!B03bLiveOwned) return;
            for (int i=0;i<Size;i++)
            {
                if (!LiveFinite(rhs[i]) || !LiveFinite(compAlpha[i]) || compAlpha[i] < 0f || !LiveFinite(compPn[i])
                    || !LiveFinite(FaceOpenX[i]) || FaceOpenX[i] < 0f || !LiveFinite(FaceOpenZ[i]) || FaceOpenZ[i] < 0f
                    || !LiveFinite(beta[i]) || beta[i] < 0f || !LiveFinite(chokeX[i]) || !LiveFinite(chokeZ[i]) || !LiveFinite(chokeSky[i])
                    || chokeX[i] < .0001f || chokeX[i] > 1f || chokeZ[i] < .0001f || chokeZ[i] > 1f || chokeSky[i] < .0001f || chokeSky[i] > 1f
                    || FaceOpenX[i] != chokeBaseX[i]*chokeX[i] || FaceOpenZ[i] != chokeBaseZ[i]*chokeZ[i] || beta[i] != chokeBaseSky[i]*chokeSky[i])
                    throw new InvalidOperationException("B03b live pilot: represented operator guard cell=" + i);
            }
        }
        private void B03bLiveCheckSample(DuctNetwork net,float[] p,double[] exact,int stage,int sweep)
        {
            if (!B03bLiveOwned) return;
            B03bLiveCheckPressure(p,net.PaPerUnit,"sample " + stage + "/" + sweep);
            if (stage == 0) B03bLiveCheckInitialSolve(p,net.PaPerUnit);
            B03bLiveCheckOperator(compBeta,compRhs);
            B03bNeed(LiveFinite(net.FPerQ) && net.FPerQ>0d,"live flow scale");
            foreach (double[] v in new[] { exact,net.Fs,net.FRecorded })
                foreach (double f in v)
                    if (!LiveFinite(f) || Math.Abs(f)/net.FPerQ>B03bLiveMaxStandardQ)
                        throw new InvalidOperationException("B03b live pilot: standard flow guard stage="+stage+" sweep="+sweep
                            +" q="+(f/net.FPerQ).ToString("R",CultureInfo.InvariantCulture));
        }
        private void B03bLiveStopAfterSolve()
        {
            if (B06Requested) { B06StopAfterRecord(); return; }
            bool candidate = DynamicGuardedRequested;
            B03bNeed(B03bLiveOwned && (candidate ? b03bCandidateComplete : b03bLiveObservationComplete)
                && Ducts!=null && Ducts.Prepared && Ducts.Recorded,
                "live stop without complete observation/record");
            B03bNeed(B03bNominalScopeAllowed,"nominal control must stop before transport");
            if (GuardedPortRequest("B03B_TRANSPORT") == "1") { B03bAuthorizeTransport(candidate); return; }
            string root=GuardedPortRequest("ROOT");
            string path=Path.Combine(root,"result","b03b-live-stop.json");
            string json="{\"schema\":\"ao.b03b-live-stop.v1\",\"runId\":\""
                +Path.GetFileName(root.TrimEnd(Path.DirectorySeparatorChar,Path.AltDirectorySeparatorChar))
                +"\",\"assemblyMvid\":\""+typeof(LocalAtmosphereEngine).Assembly.ManifestModule.ModuleVersionId.ToString("D")
                +"\",\"stage\":\""+(candidate?"afterDynamicRecordBeforeGradient":"afterMatrixTraceBeforeGradient")
                +"\",\"ambientPa\":"+((double)B03bExpectedAmbientPa).ToString("R",CultureInfo.InvariantCulture)+",\"sweeps\":"+LastSolveSweeps
                +",\"recorded\":true,\"transportAuthorized\":false}";
            GuardedWriteEvidence(path,json);
            throw new B03bLiveProjectionStop();
        }
    }
}
