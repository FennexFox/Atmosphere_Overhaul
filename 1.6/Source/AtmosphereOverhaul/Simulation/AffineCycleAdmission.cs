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

        // A settled map can opt in to a narrower domain than the detached
        // numerical probes. The kind is pinned across command changes.
        internal enum MapKind { Off, PassivePair, FullFan, OpenFan, StagedFan, EndpointFan, StoppedFan }

        internal static MapKind MapDomain(int components,int grilles,int fans,int skies,bool settled)
        {
            if(!settled || components!=1 || skies!=0) return MapKind.Off;
            if(fans==0 && grilles==2) return MapKind.PassivePair;
            if(fans==1 && grilles==4) return MapKind.FullFan;
            return MapKind.Off;
        }

        internal static bool MapFanCommand(MapKind kind,PoweredCommand command) =>
            kind==MapKind.StoppedFan ? command.Matches(default) :
            command.BoundedEligible && (kind==MapKind.FullFan && command.Policy==PoweredPolicy.FixedFull ||
                kind==MapKind.StagedFan && command.Policy==PoweredPolicy.StagedFan ||
                command.Policy==PoweredPolicy.EndpointFan &&
                (kind==MapKind.EndpointFan || kind==MapKind.OpenFan && command.OpenCount==4));

        internal static bool MapSupportShape(MapKind kind,int grilles,int ductGroups)
        {
            if(kind==MapKind.PassivePair) return grilles==2 && ductGroups==1;
            if(kind==MapKind.Off || grilles!=4) return false;
            return ductGroups==3 || (ductGroups==2 && kind!=MapKind.StagedFan && kind!=MapKind.StoppedFan);
        }

        internal static bool MapSupports(MapKind kind,int components,int grilles,int ductGroups,
            bool hasJointSupport,PoweredCommand command,bool stoppedSplit=false)
        {
            if(components!=1 && !(components==2 && kind==MapKind.StoppedFan && stoppedSplit)) return false;
            if(!hasJointSupport || !MapSupportShape(kind,grilles,ductGroups)) return false;
            return kind==MapKind.PassivePair ? command.Policy==PoweredPolicy.None && !command.Active
                : MapFanCommand(kind,command);
        }

        internal enum PoweredPolicy { None, FixedFull, HistoricalRamp, EndpointFan, StagedFan }

        // A count alone cannot distinguish two different closed grilles.
        // Store ordered identities by value, independent of mutable comp lists.
        internal readonly struct PoweredLayout
        {
            private readonly int fan, a, b, c, d;
            internal readonly int OpenMask;
            internal bool Bound => OpenMask!=0;
            internal PoweredLayout(int fanId,int[] ids,int mask)
            {
                if(ids==null || ids.Length!=4 || mask<1 || mask>15)
                    throw new System.ArgumentException("Invalid powered command layout");
                fan=fanId; a=ids[0]; b=ids[1]; c=ids[2]; d=ids[3]; OpenMask=mask;
            }
            internal bool Valid(int count)
            {
                if(!Bound)return true; // Historical detached controls have no game IDs.
                int n=0;
                for(int i=0;i<4;i++)n+=(OpenMask>>i)&1;
                return n==count && a!=b && a!=c && a!=d && b!=c && b!=d && c!=d &&
                    fan!=a && fan!=b && fan!=c && fan!=d;
            }
            // Registry and graph order may differ. A sealed command follows
            // the observed device, never a slot in the current registry.
            internal float OpeningFor(int id)
            {
                int bit=id==a?1:id==b?2:id==c?4:id==d?8:0;
                if (!Bound || bit==0) throw new System.InvalidOperationException("Unknown sealed grille.");
                return (OpenMask & bit)==0 ? 0f : 1f;
            }
            internal float SpeedFor(int id, float target)
            {
                if (!Bound || fan!=id) throw new System.InvalidOperationException("Unknown sealed fan.");
                return target;
            }
            internal bool MatchesDevices(int fanId,int first,int second,int third,int fourth) =>
                Bound && fan==fanId && a==first && b==second && c==third && d==fourth;
            internal bool ValidStaged(int count,float target) =>
                count==4 && OpenMask==15 && fan>0 && a>0 && b>0 && c>0 && d>0 && Valid(count) &&
                (target==0f || target==0.1f || target==0.5f || target==1f);
            internal bool ValidEndpoint(int count,float target,int closeGrilleId)
            {
                if(fan<=0 || a<=0 || b<=0 || c<=0 || d<=0 || !Valid(count))return false;
                int closeBit=closeGrilleId==a?1:closeGrilleId==b?2:closeGrilleId==c?4:closeGrilleId==d?8:0;
                return closeBit!=0 && ((target==0f && OpenMask==15)
                    || (target==1f && (OpenMask==15 || OpenMask==(15^closeBit))));
            }
            internal bool Matches(PoweredLayout other) => fan==other.fan && OpenMask==other.OpenMask &&
                a==other.a && b==other.b && c==other.c && d==other.d;
        }

        // Carried by value from registry through graph binding to the worker.
        // A zero target during coast-down still owns the powered policy.
        internal readonly struct PoweredCommand
        {
            internal readonly int OpenCount;
            internal readonly float Target;
            internal readonly int? RampCycle;
            internal readonly PoweredPolicy Policy;
            internal readonly int CloseGrilleId;
            internal bool Active => OpenCount!=0;
            internal readonly PoweredLayout Layout;
            internal PoweredCommand(int count,float target,int? cycle,PoweredLayout layout=default)
                : this(count,target,cycle,layout,cycle.HasValue?PoweredPolicy.HistoricalRamp:PoweredPolicy.FixedFull,0) {}
            internal PoweredCommand(int count,float target,PoweredLayout layout,int closeGrilleId)
                : this(count,target,null,layout,PoweredPolicy.EndpointFan,closeGrilleId) {}
            internal PoweredCommand(float target,PoweredLayout layout)
                : this(4,target,null,layout,PoweredPolicy.StagedFan,0) {}
            private PoweredCommand(int count,float target,int? cycle,PoweredLayout layout,PoweredPolicy policy,int closeGrilleId)
            {
                OpenCount=count; Target=target; RampCycle=cycle; Layout=layout;
                Policy=policy; CloseGrilleId=closeGrilleId;
            }
            internal bool BoundedEligible => Layout.Bound && !RampCycle.HasValue &&
                (Policy==PoweredPolicy.FixedFull && Target==1f && (OpenCount==3 || OpenCount==4) && Layout.Valid(OpenCount)
                || Policy==PoweredPolicy.StagedFan && Layout.ValidStaged(OpenCount,Target)
                || Policy==PoweredPolicy.EndpointFan && Layout.ValidEndpoint(OpenCount,Target,CloseGrilleId));
            internal bool Matches(PoweredCommand other) =>
                OpenCount==other.OpenCount && Target==other.Target && RampCycle==other.RampCycle &&
                Policy==other.Policy && CloseGrilleId==other.CloseGrilleId && Layout.Matches(other.Layout);
            internal bool MatchesPrepared(bool[] open)
            {
                if(!Active || open?.Length!=4) return false;
                int count=0, mask=0;
                for(int i=0;i<open.Length;i++) if(open[i]) { count++; mask|=1<<i; }
                return count==OpenCount && (!Layout.Bound || Layout.OpenMask==mask);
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
            int grilles, int openCommands, float speed, bool layoutValid, int? rampCycle=null,PoweredLayout layout=default)
        {
            if(decision.SelectedRoute==Route.Reject) return decision;
            if(decision.SelectedRoute==Route.AffineCandidate && decision.Reason==TopologyReason.FanCandidate &&
                grilles==4 && (openCommands==4 || (!rampCycle.HasValue && openCommands==3)) &&
                PoweredSpeedMatches(speed,rampCycle) && layoutValid && layout.Valid(openCommands))
                return new TopologyDecision(true,true,decision.Eligibility,decision.Reason,
                    new PoweredCommand(openCommands,speed,rampCycle,layout));
            return new TopologyDecision(true,true,Eligibility.UnsupportedTopology,TopologyReason.UnsupportedPoweredLayout);
        }

        // An issued target, independent of stage order, spin or fixture time.
        internal static TopologyDecision RestrictStagedFan(TopologyDecision decision,
            int grilles,int openCommands,float speed,bool layoutValid,PoweredLayout layout)
        {
            if(decision.SelectedRoute==Route.Reject) return decision;
            if(decision.SelectedRoute==Route.AffineCandidate && decision.Reason==TopologyReason.FanCandidate
                && grilles==4 && layoutValid && layout.ValidStaged(openCommands,speed))
                return new TopologyDecision(true,true,decision.Eligibility,decision.Reason,
                    new PoweredCommand(speed,layout));
            return new TopologyDecision(true,true,Eligibility.UnsupportedTopology,TopologyReason.UnsupportedPoweredLayout);
        }

        // Endpoint operation is independent of solve ordinal and of whether
        // the same fan is resting or still spinning at a zero target.
        internal static TopologyDecision RestrictEndpointFan(TopologyDecision decision,
            int grilles,int openCommands,float speed,bool layoutValid,PoweredLayout layout,int closeGrilleId)
        {
            if(decision.SelectedRoute==Route.Reject) return decision;
            if(decision.SelectedRoute==Route.AffineCandidate && decision.Reason==TopologyReason.FanCandidate
                && grilles==4 && layoutValid && layout.ValidEndpoint(openCommands,speed,closeGrilleId))
                return new TopologyDecision(true,true,decision.Eligibility,decision.Reason,
                    new PoweredCommand(openCommands,speed,layout,closeGrilleId));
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
