namespace AtmosphereOverhaul.Simulation
{
    internal enum AffineRegressionProtocol
    {
        None, Unknown, Boundary, Zero, Source, Jet, R10, Admission, Detached, FirstTransport, InitialCoarse, RecordEnvelope, HighSeedDetached, HighSeedTracer
    }

    // Pure classification of the legacy B05 request. Not an admission token.
    // Null/empty protocol are both absent; only the exact string "1" sets a flag.
    internal readonly struct AffineRegressionRequest
    {
        internal AffineRegressionProtocol Kind { get; }
        internal bool Tracer { get; }
        internal bool Repeat { get; }
        private AffineRegressionRequest(AffineRegressionProtocol kind, bool tracer, bool repeat)
        { Kind = kind; Tracer = tracer; Repeat = repeat; }

        internal static AffineRegressionProtocol Classify(string protocol)
        {
            switch (protocol)
            {
                case null:
                case "": return AffineRegressionProtocol.None;
                case "v1": return AffineRegressionProtocol.Boundary;
                case "v2-zero": return AffineRegressionProtocol.Zero;
                case "v3-source": return AffineRegressionProtocol.Source;
                case "v4-jet": return AffineRegressionProtocol.Jet;
                case "v6-r10-aggregate": return AffineRegressionProtocol.R10;
                case "v7-r01-admission": return AffineRegressionProtocol.Admission;
                case "v8-r01-detached": return AffineRegressionProtocol.Detached;
                case "v9-r01-first-transport": return AffineRegressionProtocol.FirstTransport;
                case "v10-r01-initial-coarse": return AffineRegressionProtocol.InitialCoarse;
                case "v11-r01-record-envelope": return AffineRegressionProtocol.RecordEnvelope;
                case "v12-r01-high-seed-detached": return AffineRegressionProtocol.HighSeedDetached;
                case "v13-r01-high-seed-tracer": return AffineRegressionProtocol.HighSeedTracer;
                default: return AffineRegressionProtocol.Unknown;
            }
        }
        internal static AffineRegressionRequest Parse(string protocol, string tracer, string repeat)
            => new AffineRegressionRequest(Classify(protocol), tracer == "1", repeat == "1");

        internal bool IsZero => Kind == AffineRegressionProtocol.Zero;
        internal bool IsSource => Kind == AffineRegressionProtocol.Source;
        internal bool IsJet => Kind == AffineRegressionProtocol.Jet;
        internal bool IsNozzle => IsZero || IsSource || IsJet;
        internal bool IsHighSeedDetached => Kind == AffineRegressionProtocol.HighSeedDetached;
        internal bool IsHighSeedTracer => Kind == AffineRegressionProtocol.HighSeedTracer;
        internal bool IsDetached => Kind == AffineRegressionProtocol.Detached || IsHighSeedDetached;
        internal bool IsAdmission => Kind == AffineRegressionProtocol.Admission || IsDetached;
        internal bool IsRecordEnvelope => Kind == AffineRegressionProtocol.RecordEnvelope || IsHighSeedTracer;
        internal bool IsInitialization => Kind == AffineRegressionProtocol.InitialCoarse || IsRecordEnvelope;
        internal bool IsTransport => Kind == AffineRegressionProtocol.FirstTransport || IsInitialization;
        internal bool IsHighPressure => IsAdmission || IsTransport;
        internal bool IsR10 => Kind == AffineRegressionProtocol.R10 || IsHighPressure;
        internal bool IsAffine => Kind == AffineRegressionProtocol.Boundary || IsNozzle || IsR10;
    }
}
