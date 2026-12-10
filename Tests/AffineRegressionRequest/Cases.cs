using System;
using AtmosphereOverhaul.Simulation;

internal static class Cases
{
    private static string context;
    private static void Need(bool ok, string reason)
    { if (!ok) throw new InvalidOperationException(reason + " [" + context + "]"); }

    public static void Main()
    {
        string[] protocols = { null, "", "unknown", "V1", "v1 ", "v5", "v1", "v2-zero", "v3-source", "v4-jet", "v6-r10-aggregate", "v7-r01-admission", "v8-r01-detached", "v9-r01-first-transport", "v10-r01-initial-coarse", "v11-r01-record-envelope", "v12-r01-high-seed-detached", "v13-r01-high-seed-tracer" };
        string[] flags = { null, "", "0", "1", "true", " 1" };
        int count = 0, policyCount = 0;
        foreach (string p in protocols)
        foreach (string t in flags)
        foreach (string r in flags)
        {
            context=$"protocol={p ?? "<null>"}, tracer={t ?? "<null>"}, repeat={r ?? "<null>"}";
            string requestContext=context;
            bool zero=p=="v2-zero", positive=p=="v3-source", jet=p=="v4-jet";
            bool high=p=="v12-r01-high-seed-detached", highTracer=p=="v13-r01-high-seed-tracer";
            bool detached=p=="v8-r01-detached" || high;
            bool admission=p=="v7-r01-admission" || detached;
            bool record=p=="v11-r01-record-envelope" || highTracer;
            bool initialization=p=="v10-r01-initial-coarse" || record;
            bool transport=p=="v9-r01-first-transport" || initialization;
            bool r10=p=="v6-r10-aggregate" || admission || transport;
            bool affine=p=="v1" || zero || positive || jet || r10;
            var a=AffineRegressionRequest.Parse(p,t,r);
            Need(a.IsZero==zero && a.IsSource==positive && a.IsJet==jet && a.IsNozzle==(zero||positive||jet), "nozzle classification");
            Need(a.IsHighSeedDetached==high && a.IsHighSeedTracer==highTracer && a.IsDetached==detached && a.IsAdmission==admission, "admission classification");
            Need(a.IsRecordEnvelope==record && a.IsInitialization==initialization && a.IsTransport==transport && a.IsHighPressure==(admission||transport) && a.IsR10==r10 && a.IsAffine==affine, "family classification");
            Need(a.Tracer==(t=="1") && a.Repeat==(r=="1"), "exact flag semantics");
            Need((a.Kind==AffineRegressionProtocol.None)==string.IsNullOrEmpty(p) && (a.Kind==AffineRegressionProtocol.Unknown)==(!string.IsNullOrEmpty(p)&&!affine), "unknown/absent distinction");
            // Classification alone is intentionally not validation; compare the old two flag guards.
            bool valid=(!(r=="1") || (highTracer && t=="1")) && (!(t=="1") || record) && (!highTracer || t=="1");
            Need(valid==((!a.Repeat || (a.IsHighSeedTracer && a.Tracer)) && (!a.Tracer || a.IsRecordEnvelope) && (!a.IsHighSeedTracer || a.Tracer)), "flag guard equivalence");
            foreach (long ordinal in new long[]{0,1,2,40,41})
            {
                context=requestContext+", ordinal="+ordinal;
                bool allowed=affine && valid && ordinal>=1 && ordinal<=40 && (!admission || ordinal==1)
                    && (!highTracer || ordinal==1 || r=="1");
                AffineRegressionSolvePolicy policy=default(AffineRegressionSolvePolicy);
                bool constructed=true;
                try { policy=AffineRegressionSolvePolicy.ForValidatedScope(a,ordinal); }
                catch(InvalidOperationException) { constructed=false; }
                Need(constructed==allowed,"per-Solve scope");
                if(constructed)
                {
                    var expectedStage=high ? AffineRegressionStopStage.DetachedBeforeRecordScreen
                        : detached ? AffineRegressionStopStage.DetachedAfterRecordScreen
                        : admission ? AffineRegressionStopStage.BeforeSweep : AffineRegressionStopStage.ConditionalRecord;
                    Need(policy.StopStage==expectedStage && policy.CanRecord==!admission,"publication/stop stage");
                    bool init=(initialization||high) && ordinal==1;
                    bool first=transport && !initialization && ordinal==1;
                    Need(policy.InitialCoarse==init && policy.CheckInitialCoarse==(initialization||high)
                        && policy.HighSeedEnvelope==(high || (highTracer && init)),"seed/cadence");
                    Need(policy.FirstTransport==first && policy.Transport==transport && policy.HighSeedTracer==highTracer
                        && policy.AdmissionWitness==admission && policy.DetachedWitness==detached && policy.HighSeedWitness==high,"scope fields");
                    Need(policy.ScratchLimitQ==(high||highTracer?40d:detached||first?64d:20d)
                        && policy.RecordLimitQ==(highTracer?40d:record?20d:6d),"envelopes");
                }
                policyCount++;
            }
            count++;
        }
        context="coverage/default policy";
        Need(count==648 && policyCount==3240,"coverage count");
        Need(!default(AffineRegressionSolvePolicy).CanRecord,"default publication denied");
        Console.WriteLine("PASS: " + count + " B05 protocol/flag combinations; " + policyCount + " per-Solve combinations");
    }
}
