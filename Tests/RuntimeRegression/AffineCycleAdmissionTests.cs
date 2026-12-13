using System;
using A = AtmosphereOverhaul.Simulation.AffineCycleAdmission;

internal static class AffineCycleAdmissionTests
{
    private static void Check(bool condition, string context)
    {
        if (!condition) throw new Exception("Affine cycle admission: " + context);
    }

    internal static void Selection()
    {
        foreach (A.Eligibility e in Enum.GetValues(typeof(A.Eligibility)))
        foreach (bool opt in new[] { false, true })
        foreach (bool active in new[] { false, true })
        {
            var expected = !opt || !active ? A.Route.ExistingSelection
                : e == A.Eligibility.Supported ? A.Route.AffineCandidate : A.Route.Reject;
            Check(A.Select(opt, active, e) == expected, $"selection {opt}/{active}/{e}");
        }
        Check(A.Select(true, true, (A.Eligibility)99) == A.Route.Reject, "invalid eligibility");
    }

    internal static void TopologyPreflight()
    {
        A.TopologyDecision Assess(bool opt=true,bool known=true,bool compressible=true,int w=250,int h=250,
            int nodes=8,int grilles=2,int nonFloor=0,int fans=0,int skies=0,
            bool movers=false,bool temporal=false,bool schedule=true,bool allowSky=false,bool allowFan=false,bool allowJet=false,bool allClosed=false)
            => A.AssessTopology(opt,known,compressible,w,h,nodes,grilles,nonFloor,fans,skies,movers,temporal,schedule,allowSky,allowFan,allowJet,allClosed);
        void Verify(A.TopologyDecision d,A.Route route,A.TopologyReason reason)
            => Check(d.SelectedRoute==route && d.Reason==reason,"topology "+reason);
        Verify(Assess(),A.Route.AffineCandidate,A.TopologyReason.PassiveCandidate);
        Verify(Assess(allClosed:true),A.Route.ExistingSelection,A.TopologyReason.NoCoupling);
        Verify(Assess(allClosed:true,known:false),A.Route.Reject,A.TopologyReason.UnknownTopology);
        Verify(Assess(allClosed:true,fans:1,allowFan:true),A.Route.AffineCandidate,A.TopologyReason.FanCandidate);
        Verify(Assess(allClosed:true,skies:1,allowSky:true),A.Route.AffineCandidate,A.TopologyReason.SkyCandidate);
        Verify(Assess(allClosed:true,movers:true,allowJet:true),A.Route.AffineCandidate,A.TopologyReason.JetCandidate);
        Verify(Assess(allClosed:true,temporal:true),A.Route.Reject,A.TopologyReason.TemporalActive);
        Verify(Assess(allClosed:true,grilles:17),A.Route.Reject,A.TopologyReason.GrilleLimit);
        Verify(Assess(opt:false,known:false,fans:5),A.Route.ExistingSelection,A.TopologyReason.NoRequest);
        Verify(Assess(compressible:false),A.Route.ExistingSelection,A.TopologyReason.NoCoupling);
        Verify(Assess(grilles:0),A.Route.ExistingSelection,A.TopologyReason.NoCoupling);
        Verify(Assess(known:false,grilles:0),A.Route.Reject,A.TopologyReason.UnknownTopology);
        Verify(Assess(nodes:0),A.Route.Reject,A.TopologyReason.UnknownTopology);
        Verify(Assess(nonFloor:3),A.Route.Reject,A.TopologyReason.UnknownTopology);
        Verify(Assess(w:512,h:512,grilles:16),A.Route.AffineCandidate,A.TopologyReason.PassiveCandidate);
        Verify(Assess(w:512,h:513),A.Route.Reject,A.TopologyReason.GridLimit);
        Verify(Assess(w:int.MaxValue,h:int.MaxValue),A.Route.Reject,A.TopologyReason.GridLimit);
        Verify(Assess(grilles:17),A.Route.Reject,A.TopologyReason.GrilleLimit);
        Verify(Assess(nonFloor:1),A.Route.Reject,A.TopologyReason.NonFloorGrille);
        Verify(Assess(fans:1),A.Route.Reject,A.TopologyReason.FanInstalled);
        Verify(Assess(fans:1,allowFan:true),A.Route.AffineCandidate,A.TopologyReason.FanCandidate);
        Verify(Assess(fans:2,allowFan:true),A.Route.Reject,A.TopologyReason.FanInstalled);
        Verify(Assess(fans:1,skies:1,allowFan:true,allowSky:true),A.Route.Reject,A.TopologyReason.FanInstalled);
        // Powered admission excludes a cowl or an air mover even with closed grilles.
        Verify(Assess(fans:1,allowFan:true,skies:1),A.Route.Reject,A.TopologyReason.FanInstalled);
        Verify(Assess(fans:1,allowFan:true,skies:1,allClosed:true),A.Route.Reject,A.TopologyReason.FanInstalled);
        Verify(Assess(fans:1,allowFan:true,movers:true,allClosed:true),A.Route.Reject,A.TopologyReason.AirMoverPresent);
        Verify(Assess(fans:1,allowFan:true,movers:true),A.Route.Reject,A.TopologyReason.AirMoverPresent);
        Verify(Assess(skies:1),A.Route.Reject,A.TopologyReason.SkyBranch);
        Verify(Assess(skies:1,allowSky:true),A.Route.AffineCandidate,A.TopologyReason.SkyCandidate);
        Verify(Assess(skies:3,allowSky:true),A.Route.Reject,A.TopologyReason.SkyBranch);
        Verify(Assess(skies:1,allowSky:true,fans:1),A.Route.Reject,A.TopologyReason.FanInstalled);
        Verify(Assess(skies:1,allowSky:true,movers:true),A.Route.Reject,A.TopologyReason.AirMoverPresent);
        Verify(Assess(movers:true),A.Route.Reject,A.TopologyReason.AirMoverPresent);
        Verify(Assess(movers:true,allowJet:true),A.Route.AffineCandidate,A.TopologyReason.JetCandidate);
        Verify(Assess(allowJet:true),A.Route.Reject,A.TopologyReason.JetSourceUnavailable);
        Verify(Assess(movers:true,allowJet:true,skies:1,allowSky:true),A.Route.Reject,A.TopologyReason.AirMoverPresent);
        Verify(Assess(movers:true,allowJet:true,fans:1,allowFan:true),A.Route.Reject,A.TopologyReason.AirMoverPresent);
        Verify(Assess(temporal:true),A.Route.Reject,A.TopologyReason.TemporalActive);
        Verify(Assess(schedule:false),A.Route.Reject,A.TopologyReason.UnsupportedSchedule);
    }

    internal static void FailureBoundary()
    {
        foreach (A.Stage stage in Enum.GetValues(typeof(A.Stage)))
        foreach (bool restored in new[] { false, true })
        {
            Check(A.OnFailure(stage, false, restored) == A.Failure.DeferWhileUnsettled, "unsettled " + stage);
            var expected = stage == A.Stage.BeforeMutation ? A.Failure.RejectBeforeMutation
                : stage == A.Stage.Unknown ? A.Failure.ContainUnknown
                : stage == A.Stage.Solve && restored ? A.Failure.ContainSolveLocalRestore
                : A.Failure.ContainPartialCycle;
            Check(A.OnFailure(stage, true, restored) == expected, $"failure {stage}/{restored}");
        }
        Check(A.OnFailure((A.Stage)99, true, true) == A.Failure.ContainUnknown, "invalid stage");
    }

}
