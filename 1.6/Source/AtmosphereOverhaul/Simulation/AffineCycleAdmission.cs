namespace AtmosphereOverhaul.Simulation
{
    // Candidate decision contract. Topology assessment is now used on live
    // isolated launch selection; it never grants production execution rights.
    internal static class AffineCycleAdmission
    {
        internal enum Eligibility { Unknown, Supported, UnsupportedTopology, ResourceLimit, InvalidOperator }
        internal enum Route { Reject, ExistingSelection, AffineCandidate }
        // Mark a mutation stage BEFORE its first write. Setup may already
        // have consumed sources, and even a successful local restore is partial.
        internal enum Stage { Unknown, BeforeMutation, CycleMutation, Solve, Record, Finish, Queue, GasDrain, Synchronization }
        internal enum Failure { ContainUnknown, DeferWhileUnsettled, RejectBeforeMutation, ContainSolveLocalRestore, ContainPartialCycle }

        internal static Route Select(bool optedIn, bool activeDuct, Eligibility eligibility)
        {
            // ExistingSelection preserves the pre-existing selector, not a
            // recommendation to fall back to Legacy after a failed affine solve.
            if (!optedIn || !activeDuct) return Route.ExistingSelection;
            return eligibility == Eligibility.Supported ? Route.AffineCandidate : Route.Reject;
        }

        internal enum TopologyReason { NoRequest, NoCoupling, UnknownTopology, GridLimit, GrilleLimit,
            NonFloorGrille, FanInstalled, SkyBranch, AirMoverPresent, TemporalActive, UnsupportedSchedule, PassiveCandidate, SkyCandidate, FanCandidate, JetCandidate, JetSourceUnavailable, UnsupportedPoweredLayout }

        // Carried by value from registry through graph binding to the worker.
        // A zero target during coast-down still owns the powered policy.
        internal readonly struct PoweredCommand
        {
            internal readonly int OpenCount;
            internal readonly float Target;
            internal readonly int? RampCycle;
            internal bool Active => OpenCount!=0;
            internal PoweredCommand(int count,float target,int? cycle)
            { OpenCount=count; Target=target; RampCycle=cycle; }
            internal bool Matches(PoweredCommand other) =>
                OpenCount==other.OpenCount && Target==other.Target && RampCycle==other.RampCycle;
            internal bool MatchesPrepared(bool[] open)
            {
                if(!Active || open?.Length!=4) return false;
                int count=0;
                foreach(bool value in open) if(value) count++;
                return count==OpenCount;
            }
        }

        internal readonly struct TopologyDecision
        {
            internal readonly Route SelectedRoute;
            internal readonly Eligibility Eligibility;
            internal readonly TopologyReason Reason;
            internal readonly PoweredCommand Powered;
            internal TopologyDecision(bool optedIn,bool potential,Eligibility eligibility,TopologyReason reason,PoweredCommand powered=default)
            { Powered=powered; SelectedRoute=Select(optedIn,potential,eligibility); Eligibility=eligibility; Reason=reason; }
        }

        // Pure necessary conditions, from actual registry/graph facts. An
        // unknown coupling is treated as potential coupling, never as no duct.
        // This is NOT a numerical/physical certificate or an execution grant.
        internal static TopologyDecision AssessTopology(bool optedIn,bool known,bool compressible,
            int width,int height,int nodes,int grilles,int nonFloor,int fans,int skies,
            bool airMovers,bool temporal,bool schedule,bool allowSky=false,bool allowFan=false,bool allowJet=false,bool allClosed=false)
        {
            if(!optedIn)return new TopologyDecision(false,false,Eligibility.Unknown,TopologyReason.NoRequest);
            if(!known || nodes<0 || grilles<0 || nonFloor<0 || nonFloor>grilles || fans<0 || skies<0)
                return new TopologyDecision(true,true,Eligibility.Unknown,TopologyReason.UnknownTopology);
            if(!compressible || grilles==0)
                return new TopologyDecision(true,false,Eligibility.Unknown,TopologyReason.NoCoupling);
            if(nodes==0 || width<3 || height<3)
                return new TopologyDecision(true,true,Eligibility.Unknown,TopologyReason.UnknownTopology);
            if((long)width*height>GuardedPortBlock.MaxCells)
                return new TopologyDecision(true,true,Eligibility.ResourceLimit,TopologyReason.GridLimit);
            if(grilles>GuardedPortBlock.MaxPorts)
                return new TopologyDecision(true,true,Eligibility.ResourceLimit,TopologyReason.GrilleLimit);
            if(nonFloor!=0)return new TopologyDecision(true,true,Eligibility.UnsupportedTopology,TopologyReason.NonFloorGrille);
            if(fans!=0 && (!allowFan || fans!=1 || skies!=0))return new TopologyDecision(true,true,Eligibility.UnsupportedTopology,TopologyReason.FanInstalled);
            if(skies!=0 && (!allowSky || skies>grilles))return new TopologyDecision(true,true,Eligibility.UnsupportedTopology,TopologyReason.SkyBranch);
            if(airMovers && (!allowJet || fans!=0 || skies!=0))return new TopologyDecision(true,true,Eligibility.UnsupportedTopology,TopologyReason.AirMoverPresent);
            if(allowJet && !airMovers)return new TopologyDecision(true,true,Eligibility.UnsupportedTopology,TopologyReason.JetSourceUnavailable);
            if(temporal)return new TopologyDecision(true,true,Eligibility.UnsupportedTopology,TopologyReason.TemporalActive);
            if(!schedule)return new TopologyDecision(true,true,Eligibility.InvalidOperator,TopologyReason.UnsupportedSchedule);
            // Only a known, passive, all-closed graph is a certified inactive
            // selection. A closed grille does not disable a cowl or source.
            if(allClosed && fans==0 && skies==0 && !airMovers)
                return new TopologyDecision(true,false,Eligibility.Unknown,TopologyReason.NoCoupling);
            return new TopologyDecision(true,true,Eligibility.Supported,airMovers?TopologyReason.JetCandidate:fans!=0?TopologyReason.FanCandidate:skies==0?TopologyReason.PassiveCandidate:TopologyReason.SkyCandidate);
        }

        // Null selects the fixed full-speed request. A ramp must match its
        // authenticated stage even when the fan is still spinning down.
        internal static bool PoweredSpeedMatches(float speed,int? rampCycle)
        {
            if(!rampCycle.HasValue) return speed==1f;
            int n=rampCycle.Value;
            return n>=1 && n<=40 && speed==(n<=8 ? 0f : n<=16 ? .1f : n<=24 ? .5f : n<=32 ? 1f : 0f);
        }

        // Restrict only the authenticated powered Immediate requests. A missing
        // fan or grille must not reroute that request through inactive dispatch.
        internal static TopologyDecision RestrictPowered(TopologyDecision decision,
            int grilles, int openCommands, float speed, bool layoutValid, int? rampCycle=null)
        {
            if(decision.SelectedRoute==Route.Reject) return decision;
            if(decision.SelectedRoute==Route.AffineCandidate && decision.Reason==TopologyReason.FanCandidate &&
                grilles==4 && (openCommands==4 || (!rampCycle.HasValue && openCommands==3)) &&
                PoweredSpeedMatches(speed,rampCycle) && layoutValid)
                return new TopologyDecision(true,true,decision.Eligibility,decision.Reason,
                    new PoweredCommand(openCommands,speed,rampCycle));
            return new TopologyDecision(true,true,Eligibility.UnsupportedTopology,TopologyReason.UnsupportedPoweredLayout);
        }

        internal static bool PoweredPortInBounds(int cell,int width,int height)
        {
            return width>2 && height>2 && cell>=0 && cell<(long)width*height &&
                cell%width>0 && cell%width<width-1 && cell/width>0 && cell/width<height-1;
        }

        internal static Failure OnFailure(Stage stage, bool workersSettled, bool solveLocalRestored)
        {
            if (!workersSettled) return Failure.DeferWhileUnsettled;
            switch (stage)
            {
                case Stage.BeforeMutation: return Failure.RejectBeforeMutation;
                case Stage.Solve: return solveLocalRestored ? Failure.ContainSolveLocalRestore : Failure.ContainPartialCycle;
                case Stage.CycleMutation:
                case Stage.Record:
                case Stage.Finish:
                case Stage.Queue:
                case Stage.GasDrain:
                case Stage.Synchronization: return Failure.ContainPartialCycle;
                default: return Failure.ContainUnknown;
            }
        }

    }
}
