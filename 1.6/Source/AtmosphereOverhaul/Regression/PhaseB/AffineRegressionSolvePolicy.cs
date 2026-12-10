using System;

namespace AtmosphereOverhaul.Simulation
{
    internal enum AffineRegressionStopStage
    {
        Invalid, BeforeSweep, DetachedAfterRecordScreen, DetachedBeforeRecordScreen, ConditionalRecord
    }

    // B05 regression-only execution policy. Construct after existing fixture/scope checks
    // and ordinal assignment. Neither classification nor this value is a production admission token.
    internal readonly struct AffineRegressionSolvePolicy
    {
        internal const double EntryScratchQ=20d, HistoricalRecordQ=6d, FirstTransportQ=64d, HighScratchQ=40d;
        internal AffineRegressionStopStage StopStage { get; }
        internal double ScratchLimitQ { get; }
        internal double RecordLimitQ { get; }
        internal bool CheckInitialCoarse { get; }
        internal bool InitialCoarse { get; }
        internal bool HighSeedEnvelope { get; }
        internal bool HighSeedTracer { get; }
        internal bool FirstTransport { get; }
        internal bool Transport { get; }
        internal bool AdmissionWitness => StopStage==AffineRegressionStopStage.BeforeSweep || DetachedWitness;
        internal bool DetachedWitness => StopStage==AffineRegressionStopStage.DetachedAfterRecordScreen || HighSeedWitness;
        internal bool HighSeedWitness => StopStage==AffineRegressionStopStage.DetachedBeforeRecordScreen;
        internal bool CanRecord => StopStage==AffineRegressionStopStage.ConditionalRecord;

        internal static double RecordLimitFor(AffineRegressionRequest request)
            => request.IsHighSeedTracer ? HighScratchQ : request.IsRecordEnvelope ? EntryScratchQ : HistoricalRecordQ;

        private AffineRegressionSolvePolicy(AffineRegressionRequest request, long ordinal)
        {
            StopStage=request.IsHighSeedDetached ? AffineRegressionStopStage.DetachedBeforeRecordScreen
                : request.IsDetached ? AffineRegressionStopStage.DetachedAfterRecordScreen
                : request.IsAdmission ? AffineRegressionStopStage.BeforeSweep : AffineRegressionStopStage.ConditionalRecord;
            CheckInitialCoarse=request.IsInitialization || request.IsHighSeedDetached;
            InitialCoarse=(request.IsInitialization || request.IsHighSeedDetached) && ordinal==1;
            HighSeedEnvelope=(request.IsHighSeedDetached || request.IsHighSeedTracer) && ordinal==1;
            HighSeedTracer=request.IsHighSeedTracer;
            Transport=request.IsTransport;
            FirstTransport=request.Kind==AffineRegressionProtocol.FirstTransport && ordinal==1;
            ScratchLimitQ=request.IsHighSeedDetached || request.IsHighSeedTracer ? HighScratchQ
                : request.IsDetached || (request.Kind==AffineRegressionProtocol.FirstTransport && ordinal==1) ? FirstTransportQ : EntryScratchQ;
            RecordLimitQ=RecordLimitFor(request);
        }

        internal static AffineRegressionSolvePolicy ForValidatedScope(AffineRegressionRequest request, long ordinal)
        {
            if (!request.IsAffine || ordinal<1 || ordinal>40 || (request.IsAdmission && ordinal!=1)
                || (request.Repeat && !(request.IsHighSeedTracer && request.Tracer))
                || (request.Tracer && !request.IsRecordEnvelope)
                || (request.IsHighSeedTracer && (!request.Tracer || (ordinal!=1 && !request.Repeat))))
                throw new InvalidOperationException("B05 invalid per-Solve policy scope");
            return new AffineRegressionSolvePolicy(request,ordinal);
        }
    }
}
