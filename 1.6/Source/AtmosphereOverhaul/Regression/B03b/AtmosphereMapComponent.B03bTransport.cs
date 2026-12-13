using System;
using System.IO;
using System.Globalization;
using System.Text;
using Verse;

namespace AtmosphereOverhaul.RimWorld
{
    public sealed partial class AtmosphereMapComponent
    {
        private bool b03bTransportWorkerComplete, b03bTransportSynchronizing, b03bTransportSyncComplete;
        // The authenticated, synchronized single-cycle C transport trials
        // use the frozen 0027 full-field envelope. All other
        // region observations retain the historical 50 m/s abort guard.
        private double B03bTransportRegionWindLimit(int cycle)
        {
            if (cycle != 1 || !b03bLiveOwned || !B03bTransportRequested || !b03bTransportSyncComplete
                || !b03bTransportWorkerComplete || !regressionLastCycleSucceeded || simulationTask != null
                || !ReferenceEquals(regressionOwner, this) || !engine.B03bTransportAuthorized
                || autoFixture == null || autoFixture.Name != "C" || fixtureScenario != "Default") return 50d;
            double cap = settings.MaxWindSpeed;
            B03bLiveNeed(cap > 0d && cap <= 120d, "transport regional wind cap");
            return cap + .001d;
        }
        private bool B03bTransportRequested => LiveRequest("B03B_TRANSPORT") == "1"
#if AO_B10_BOUNDED
            || engine?.B06EpochTransport == true
#endif
            ;
        private void B03bTransportCheckRequest(bool candidate)
        {
            if (!B03bTransportRequested) return;
            string weight = LiveRequest("B03B_WEIGHTED_JACOBI");
            bool weighted = weight == "1";
            B03bLiveNeed((weight == "0" || weight == "1")
                && (weighted ? candidate && LiveRequest("JACOBI_SWEEPS") == "23" : LiveRequest("JACOBI_SWEEPS") == "0")
                && LiveRequest("DYNAMIC_PORT_FAULT") == "None"
                && (!candidate || LiveRequest("DYNAMIC_PORT_COARSE") == "1"), "unsupported full-cycle request");
        }
        private void B03bTransportWorkerFinished()
        {
            B03bLiveNeed(B03bTransportRequested && engine.B03bTransportAuthorized && !b03bTransportWorkerComplete
                && ReferenceEquals(ductNetwork,b03bLiveNetwork) && engine.Ducts == null && !gasManager.HasRunningTask,
                "transport worker ownership");
            var net = b03bLiveNetwork;
            lock (net.GasLock)
            {
                B03bLiveNeed(net.PendingGas.Count == 1 && net.Recorded && !net.Prepared, "transport pending gas step count");
                var step = net.PendingGas[0];
                B03bLiveNeed(step.Substeps == 1 && step.Dt == net.LastDt && step.SkyQ == null
                    && step.ChainQ.Length == net.ChainQ.Length && step.GrilleQ.Length == 2
                    && step.Amount.Length == net.NodeCount && step.PortAbs.Length == 2, "transport pending gas shape");
                string path = Path.Combine(b03bLiveDirectory,"b03b-transport-gas.bin");
                using (var f = new FileStream(path + ".tmp",FileMode.CreateNew,FileAccess.Write))
                using (var w = new BinaryWriter(f))
                {
                    w.Write(0x42303354); w.Write(1); w.Write(4);
                    w.Write(typeof(AtmosphereMapComponent).Assembly.ManifestModule.ModuleVersionId.ToString("D"));
                    w.Write(Directory.GetParent(b03bLiveDirectory).Name); w.Write(net.PendingGas.Count);
                    w.Write(step.Dt); w.Write(step.Substeps);
                    foreach (var a in new[] {step.ChainQ, step.GrilleQ, step.Amount, step.PortAbs})
                    { w.Write(a.Length); foreach(double v in a) w.Write(v); }
                    w.Write((byte)255);
                }
                File.Move(path + ".tmp",path);
            }
            b03bTransportWorkerComplete = true;
        }
        private bool B03bTransportCanSynchronize()
        {
            return B03bTransportRequested && engine.B03bTransportAuthorized && b03bTransportWorkerComplete
                && simulationException == null && !simulationTask.IsFaulted && !simulationTask.IsCanceled;
        }
        private void B03bTransportSynchronize()
        {
            int before = completedSteps;
            b03bTransportSynchronizing = true;
            try
            {
                B03bLiveNeed(!gasManager.HasRunningTask && gasManager.HasPendingDuctGas,"transport sync entry");
                // Re-enter the ordinary synchronization exactly once. Its
                // existing gas consumer/publish/step notification remain intact.
                CompleteFinishedSimulation();
                B03bLiveNeed(completedSteps == before + 1 && regressionLastCycleSucceeded && simulationTask == null
                    && !gasManager.HasPendingDuctGas && !gasManager.HasRunningTask, "transport sync completion");
                var net = b03bLiveNetwork;
                lock (engineLock) engine.B03bTransportFinalField(settings,net);
                lock (net.GasLock)
                {
                    B03bLiveNeed(net.PendingGas.Count == 0 && net.GasAmountRef != null && net.GasAmountRef.Length == net.NodeCount,
                        "transport consumed gas amount reference");
                    foreach (var store in new[] {net.GasConc, net.GasTakeCarry, net.GasGiveCarry})
                        foreach (var a in store.Values)
                            foreach(double v in a) B03bLiveNeed(!double.IsNaN(v) && !double.IsInfinity(v) && v >= 0,"invalid gas concentration/carry");
                    var b = new StringBuilder(LiveIdentity("ao.b03b-transport-sync.v1"));
                    b.Append(",\"completedCycles\":1,\"pendingGas\":0,\"normalSynchronization\":true,\"gasAmountRef\":[");
                    for(int n=0;n<net.NodeCount;n++)
                    { if(n!=0)b.Append(','); b.Append(net.GasAmountRef[n].ToString("R",CultureInfo.InvariantCulture)); }
                    b.Append("],\"gasConcentrationFields\":").Append(net.GasConc.Count).Append('}');
                    LiveWrite("b03b-transport-sync.json",b.ToString());
                    b03bTransportSyncComplete = true;
                }
            }
            catch(Exception ex)
            {
                // The worker may already have committed a cycle. Do not claim
                // full-step rollback; fail the measurement and quarantine map.
                simulationException = ex;
                if(completedSteps == before) B03bLiveSynchronize();
                else
                {
                    regressionLastCycleSucceeded = false; simulationTask = null; simulationException = null;
                    try { LiveWrite("b03b-transport-sync-rejection.txt",ex.ToString()); } catch(Exception e) { Log.Error(e.ToString()); }
                    Find.TickManager?.Pause();
                }
            }
            finally { b03bTransportSynchronizing = false; }
        }
    }
}
