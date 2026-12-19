using System;
using AtmosphereOverhaul.Simulation;

internal static partial class Cases
{
    private static void ExpectWarmupFailure(Action act,string reason)
    {
        try { act(); } catch(InvalidOperationException e) { Check(e.Message.Contains(reason),"warm-up reason: "+e.Message); return; }
        throw new Exception("warm-up accepted: "+reason);
    }

    // fan-rated GeneralDuct screen and the session-local warm-up.
    private static void RecoveryWarmupScreen()
    {
        // Rating is 1.5 Q per fan at full speed, factor 1.5: one fan stays at 4 Q.
        Check(RecoveryWarmup.FanRatedLimit(4,40,0)==4,"no fan keeps the default");
        Check(RecoveryWarmup.FanRatedLimit(4,40,1)==4,"one fan 2.25 Q stays at the default");
        Check(RecoveryWarmup.FanRatedLimit(4,40,2)==4.5,"two fans 4.5 Q");
        Check(RecoveryWarmup.FanRatedLimit(4,40,12)==27,"twelve fans 27 Q");
        Check(RecoveryWarmup.FanRatedLimit(4,40,100)==40,"working limit cap");
        Check(RecoveryWarmup.FanRatedLimit(4,400,1000)==GuardedPortBlock.MaxQ,"MaxQ cap");
        Check(RecoveryWarmup.FanRatedLimit(4,2,5)==4,"invalid working limit keeps the default");
        Check(RecoveryWarmup.FanRatedLimit(4,40,0,1)==4,"a light cowl stays at the default");
        Check(RecoveryWarmup.FanRatedLimit(4,40,0,10)==15,"one 10 Q cowl");
        Check(RecoveryWarmup.FanRatedLimit(4,40,2,10)==19.5,"cowl and fans add up");
        Check(RecoveryWarmup.FanRatedLimit(4,40,0,100)==40,"cowl working limit cap");
        Check(RecoveryWarmup.FanRatedLimit(4,40,0,double.NaN)==4,"invalid cowl flow keeps the default");

        // Unarmed (cold load or no activation): normal screen, no log.
        var w=new RecoveryWarmup();
        Check(w.Limit(new[]{20d},new[]{30d},1,4,40)==4 && w.TakeLog()==null && w.State()=="none","unarmed warm-up");

        // Tiia shape: 34 -> 7.6 -> 3 settles; later cuts use the normal screen.
        w.Arm();
        Check(w.Limit(new[]{7.615,-5.891},new[]{30.4,-34.2},1,4,40)==40 && w.State()=="active 1/10","first warm-up cut");
        Check(w.Limit(new[]{6.0},new[]{7.615},1,4,40)==40,"second warm-up cut");
        Check(w.Limit(new[]{3.0*2},new[]{6.0},2,4,40)==4 && w.State()=="settled","settled warm-up");
        Check(w.TakeLog().Contains("settled") && w.TakeLog()==null,"warm-up log");
        Check(w.Limit(new[]{9d},new[]{3d},1,4,40)==4,"normal screen after settling");

        // Any increase quarantines.
        w.Arm(); w.Limit(new[]{8d},new[]{10d},1,4,40);
        ExpectWarmupFailure(()=>w.Limit(new[]{8d},new[]{8d},1,4,40),"did not decrease");
        Check(w.State()=="none" && w.TakeLog().Contains("FAILED"),"failed warm-up disarms");

        // Above the working limit quarantines.
        w.Arm();
        ExpectWarmupFailure(()=>w.Limit(new[]{41d},new[]{60d},1,4,40),"working limit");

        // Not settled within ten cuts quarantines.
        w.Arm();
        double q=30;
        for(int i=0;i<RecoveryWarmup.Cuts;i++) { Check(w.Limit(new[]{q-1},new[]{q},1,4,40)==40,"warm-up cut "+i); q-=1; }
        ExpectWarmupFailure(()=>w.Limit(new[]{q-1},new[]{q},1,4,40),"within 10 cuts");

        // Joining a room 389 Pa away gave 8.2 Q with nearly still ducts. The
        // joining cut may rise; after that the usual rule applies.
        w=new RecoveryWarmup(); w.ArmJoin();
        Check(w.Limit(new[]{-8.206,5.92},new[]{0,-.305},1,4,40)==40 && w.TakeLog().Contains("joined terminals"),"joining cut");
        Check(w.Limit(new[]{5d},new[]{8.206},1,4,40)==40,"falling after the join");
        Check(w.Limit(new[]{3d},new[]{5d},1,4,40)==4 && w.State()=="settled","settled after the join");
        w.ArmJoin(); w.Limit(new[]{8d},new[]{0d},1,4,40);
        ExpectWarmupFailure(()=>w.Limit(new[]{8.5},new[]{8d},1,4,40),"did not decrease");
        w.ArmJoin();
        ExpectWarmupFailure(()=>w.Limit(new[]{41d},new[]{0d},1,4,40),"working limit");
        w=new RecoveryWarmup(); w.ArmJoin();
        Check(w.Limit(new[]{1d},new[]{0d},1,4,40)==4 && w.TakeLog()==null && !w.Active,"ordinary opening stays silent");
        Check(w.Limit(new[]{9d},new[]{1d},1,4,40)==4,"normal screen on the cut after an ordinary opening");

        var j=new RecoveryJoinWatch();
        bool Cut(int[] ids,params int[] parts) => j.Update(ids,parts,out _);
        Check(!j.Update(new[]{1,2},new[]{0,0},out bool first) && first,"first cut never reports");
        Check(!j.Update(new[]{1,2},new[]{0,0},out first) && !first,"unchanged");
        Check(Cut(new[]{1,2,3},0,0,0) && !Cut(new[]{1,2,3},0,0,0),"new or opened grille reports once");
        Check(!Cut(new[]{1,2},0,0) && Cut(new[]{1,2,3},0,0,0),"closing is silent, reopening reports");
        Check(!Cut(new[]{1,2,3},1,1,0) && !Cut(new[]{1,2,3},0,0,1),"split and renumbered networks");
        Check(Cut(new[]{1,2,3},0,0,0),"pipe joins two networks");
        Check(!Cut(new[]{1,2,3,4},0,0,0,1),"an isolated grille joins nothing");
        Check(Cut(new[]{1,2,3,4,-1},0,0,0,1,0),"opened cowl");
        j.Reset(); Check(!j.Update(new[]{1,5},new[]{0,0},out first) && first,"reset");
    }
}
