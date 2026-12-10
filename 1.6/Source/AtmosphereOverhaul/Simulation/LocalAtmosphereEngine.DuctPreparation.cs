using System;

namespace AtmosphereOverhaul.Simulation
{
    public sealed partial class LocalAtmosphereEngine
    {
        // Only the explicitly requested dynamic guarded path owns these tokens.
        // Existing engineLock serializes callers; no transport ownership change.
        private DuctPreparationIdentity dynamicPreparation;
        private DuctPreparationIdentity.Lease dynamicPreparationLease;
        private DuctPreparationIdentity.Receipt dynamicPreparationReceipt;

        // Freeze the selected regression affine route, not its authorization.
        // All existing fixture, numerical and publication gates still run.
        // Null preserves the ordinary selector (including non-affine probes).
        internal sealed class AffineDispatch
        {
            internal readonly bool RequiresPreparation, JointBasis, Projection;
            internal readonly int Mode;
            private readonly bool b04, b05;
            private readonly object engine, diagnostic, trace;
            private readonly string protocol, arm, boundary, projection, tracer, repeat;
            internal AffineDispatch(object engine, object diagnostic, object trace, int mode,
                bool b04, bool b05, bool b06, string protocol, string arm, string boundary,
                string projection, string tracer, string repeat)
            {
                this.engine=engine; this.diagnostic=diagnostic; this.trace=trace; Mode=mode;
                this.b04=b04; this.b05=b05; Projection=b06;
                this.protocol=protocol; this.arm=arm; this.boundary=boundary; this.projection=projection;
                this.tracer=tracer; this.repeat=repeat;
                bool active=b04 && arm!="R09";
                RequiresPreparation=active || b05 || b06;
                JointBasis=b05 || b06 || (active && (protocol=="v2" || protocol=="v3-b06-vent"));
            }
            internal bool Matches(AffineDispatch other)
                => other!=null && ReferenceEquals(engine,other.engine)
                    && ReferenceEquals(diagnostic,other.diagnostic) && ReferenceEquals(trace,other.trace)
                    && Mode==other.Mode && b04==other.b04 && b05==other.b05 && Projection==other.Projection
                    && protocol==other.protocol && arm==other.arm && boundary==other.boundary
                    && projection==other.projection && tracer==other.tracer && repeat==other.repeat;
        }
        internal AffineDispatch CaptureAffineDispatch()
        {
            bool b04=B04Requested, b05=B05Requested, b06=B06Requested;
            if(!b04 && !b05 && !b06)return null;
            return new AffineDispatch(this,ActiveCoupledDiagnosticsIdentity,ActiveRegressionSolveTrace,
                (int)ExperimentalDuctMode,b04,b05,b06,GuardedPortRequest("B04_AFFINE"),
                GuardedPortRequest("B04_ARM"),GuardedPortRequest("B05_AFFINE"),
                GuardedPortRequest("B06_PROJECTION"),GuardedPortRequest("B09_TRACER"),GuardedPortRequest("B09_TRACER_REPEAT"));
        }
        internal void ValidateAffineDispatch(AffineDispatch expected)
        {
            var actual=CaptureAffineDispatch();
            PreparationNeed(expected==null ? actual==null : expected.Matches(actual),"affine dispatch changed after selection");
        }
        // Only the serialized map worker installs a scope. No worker writes
        // its launch snapshot. Scope disposal never reauthorizes a failed step.
        private AffineDispatchScope affineDispatchScope;
        internal sealed class AffineDispatchScope : IDisposable
        {
            private LocalAtmosphereEngine owner;
            internal readonly AffineDispatch Dispatch;
            internal AffineDispatchScope(LocalAtmosphereEngine owner,AffineDispatch dispatch)
            { this.owner=owner; Dispatch=dispatch; }
            public void Dispose()
            {
                var e=owner; if(e==null)return;
                if(ReferenceEquals(e.affineDispatchScope,this))e.affineDispatchScope=null;
                owner=null;
            }
        }
        internal AffineDispatchScope EnterAffineDispatch(AffineDispatch expected)
        {
            PreparationNeed(affineDispatchScope==null,"overlapping affine dispatch scope");
            ValidateAffineDispatch(expected);
            return affineDispatchScope=new AffineDispatchScope(this,expected);
        }
        private AffineDispatch RequireAffineDispatch()
        {
            // Direct engine callers outside the map worker keep their prior
            // selection semantics; this is not production admission for them.
            if(affineDispatchScope==null)return CaptureAffineDispatch();
            ValidateAffineDispatch(affineDispatchScope.Dispatch);
            return affineDispatchScope.Dispatch;
        }

        private static void PreparationNeed(bool condition, string reason)
        {
            if (!condition) throw new InvalidOperationException("NativeDuctPreparation: " + reason);
        }

        private DuctPreparationIdentity.Response CaptureDynamicResponse(DuctNetwork net)
        {
            PreparationNeed(net != null && net.Prepared && !airMoverConnectivityDirty
                && enclosureStamp >= 0 && enclosureStamp == airMoverConnectivityStamp,
                "missing prepared response or stale air topology");
            var ids = Array.ConvertAll(net.Grilles, g => g.Id);
            var cells = Array.ConvertAll(net.Grilles, g => g.Port);
            var open = new bool[cells.Length];
            for (int g = 0; g < open.Length; g++) open[g] = net.GrilleIsOpen(g);
            return new DuctPreparationIdentity.Response {
                AirStamp = airMoverConnectivityStamp, PortIds = ids, PortCells = cells,
                Components = net.GrilleComponent, Open = open, Order = net.ComponentGrilles,
                Counts = net.ComponentGrilleCount, Starts = net.ComponentGrilleStart,
                Offsets = net.ComponentYOffset, Y = net.Ys, F0 = net.F0s,
                PaPerUnit = net.PaPerUnit, FPerQ = net.FPerQ
            };
        }

        private bool PrepareDynamicDucts(DuctNetwork net, Func<bool> prepare, bool affineBudget)
        {
            if (dynamicPreparation == null) dynamicPreparation = new DuctPreparationIdentity();
            // If an active solve/receipt still exists, Begin rejects BEFORE Native writes.
            var attempt = dynamicPreparation.Begin(net);
            dynamicPreparationLease = null;
            dynamicPreparationReceipt = null;
            try
            {
                if (affineBudget && net != null
                    && compressibleActive && net.HasGrilles && StoredPressurePa != null)
                {
                    GuardedPortBlock.RequireAffineGridBudget(Width,Height);
                    GuardedPortBlock.RequireFullPortBudget(net.Grilles.Length);
                }
                bool prepared = prepare();
                if (!prepared)
                {
                    if (attempt != null) dynamicPreparation.Cancel(attempt);
                    return false;
                }
                PreparationNeed(attempt != null && ReferenceEquals(net, Ducts)
                    && net.Prepared && !net.Recorded, "invalid Native preparation publication");
                var response = CaptureDynamicResponse(net);
                if (affineBudget)
                    AffinePortLayout.RequireResponseBudget(response);
                RequireAffineDispatch();
                dynamicPreparationLease = dynamicPreparation.Publish(attempt, net, response);
                return true;
            }
            catch
            {
                if (dynamicPreparation.CurrentStage == DuctPreparationIdentity.Stage.Preparing)
                    dynamicPreparation.Cancel(attempt);
                AbandonDynamicPreparation();
                Ducts = null;
                throw;
            }
        }

        private long AcquireDynamicPreparation(DuctNetwork net)
        {
            PreparationNeed(dynamicPreparationLease != null && ReferenceEquals(net, Ducts)
                && net != null && !net.Recorded, "missing current solve lease");
            dynamicPreparation.AcquireSolve(dynamicPreparationLease, net, CaptureDynamicResponse(net));
            return dynamicPreparationLease.Generation;
        }

        private void RequireDynamicPreparation(DuctNetwork net)
        {
            PreparationNeed(dynamicPreparationLease != null && ReferenceEquals(net, Ducts)
                && net != null && !net.Recorded, "invalid solve owner");
            dynamicPreparation.RequireSolve(dynamicPreparationLease, net, CaptureDynamicResponse(net));
        }

        // Shared publication boundary. Caller owns the accepted operator,
        // terminal boundary law and outer checkpoint; this method owns no
        // regression session, evidence, retry or rollback. All checks precede
        // the first write. Keep recordStarted true on any subsequent failure.
        private void PublishAffineRecord(DuctNetwork net,AffineDynamicSolve.Result result,
            double[] exact,AffineDynamicSolve.RecordPolicy policy,int iterations,
            Action publishBoundaryRates,ref bool recordStarted)
        {
            RequireDynamicPreparation(net);
            PreparationNeed(!recordStarted && result!=null && result.Generation==dynamicPreparationLease.Generation,
                "stale or repeated affine Record");
            var final=result.Solve?.Final;
            PreparationNeed(final!=null && final.Sweeps==iterations && final.Pressure!=null
                && final.Pressure.Length==Size && Pressure.Read.Length==Size && exact!=null
                && exact.Length==net.Grilles.Length && net.Fs.Length==exact.Length
                && result.PortUnits!=null && result.PortUnits.Length==exact.Length
                && GuardedSame(exact,result.FullFlow),"invalid affine Record operands");
            policy.RequirePublish(exact,net.FPerQ);
            for(int g=0;g<exact.Length;g++)
                PreparationNeed(result.PortUnits[g]==final.Pressure[net.Grilles[g].Port],"affine Record port pressure mismatch");
            recordStarted=true;
            publishBoundaryRates?.Invoke();
            Array.Copy(final.Pressure,Pressure.Read,Size); Array.Copy(exact,net.Fs,exact.Length);
            LastSolveSweeps=iterations; ductLastWasCoarse=false; DuctsEndSolve(Pressure.Read);
            PreparationNeed(net.Recorded && GuardedSame(net.FRecorded,exact) && GuardedSame(net.PortEvalUnits,result.PortUnits)
                && GuardedSame(Pressure.Read,final.Pressure),"Record mismatch");
            MarkDynamicRecorded(net);
        }

        private void MarkDynamicRecorded(DuctNetwork net)
        {
            PreparationNeed(dynamicPreparationLease != null && ReferenceEquals(net, Ducts)
                && net != null && net.Recorded, "missing Native Record");
            dynamicPreparationReceipt = dynamicPreparation.MarkRecorded(dynamicPreparationLease, net, CaptureDynamicResponse(net));
        }

        private void ConsumeDynamicFinish(DuctNetwork net)
        {
            AffineDispatch dispatch;
            try { dispatch=RequireAffineDispatch(); }
            catch { AbandonDynamicPreparation(); throw; }
            PreparationNeed(dispatch==null || !dispatch.Projection, "B06 projection must not Finish");
            // No identity work on untouched Legacy / fixed-operator paths.
            if (dynamicPreparationLease == null)
            {
                PreparationNeed(!DynamicGuardedRequested && (dispatch==null || !dispatch.RequiresPreparation), "dynamic Finish without Record receipt");
                return;
            }
            try
            {
                PreparationNeed(net != null && net.Recorded && dynamicPreparationReceipt != null,
                    "missing Native Finish receipt");
                dynamicPreparation.ConsumeFinish(dynamicPreparationReceipt, net, CaptureDynamicResponse(net));
                dynamicPreparationLease = null;
                dynamicPreparationReceipt = null;
            }
            catch { AbandonDynamicPreparation(); throw; }
        }

        private void AbandonDynamicPreparation()
        {
            if (dynamicPreparationLease != null) dynamicPreparation.Reject(dynamicPreparationLease);
            dynamicPreparationLease = null;
            dynamicPreparationReceipt = null;
        }
    }
}
