using System;
using AtmosphereOverhaul.Simulation;

internal static partial class Cases
{
    // TR-0005: diagnostics only. Samples every 10 cuts, summary every 600,
    // reversals counted past the deadband and past the strong threshold.
    private static void RecoveryFlowLogCounts()
    {
        var log=new RecoveryFlowLog();
        var ids=new[]{11,12};
        string Port(int g)=>"p"+g;
        string last=null;
        int samples=0;
        for(int k=1;k<=600;k++)
        {
            // g11: +5/-5 every cut; g12: +0.5 then -0.5 (below strong), then exact zeros.
            double a=k%2==1?5:-5, b=k<=4?(k%2==1?.5:-.5):0;
            string text=log.Note(k*6,ids,new[]{a,b},Port,()=>"fans f9 speed=1");
            if(text!=null && text.Contains("flow sample")) samples++;
            if(k<600) Check(text==null || !text.Contains("flow summary"),"no early summary");
            last=text;
        }
        Check(samples==60,"one sample per 10 cuts: "+samples);
        Check(last.Contains("flow summary ticks 6-3600 (600 cuts")
            && last.Contains("g11 min/max -5.00/5.00 max|Q| 5.00 reversals 599 strong 599;")
            && last.Contains("g12 min/max -0.50/0.50 max|Q| 0.50 reversals 3 strong 0;"),"summary counts: "+last);
        Check(last.Contains("g11 Q=-5.00 p0;") && last.Contains("fans f9 speed=1"),"sample line: "+last);
        // A new window starts from the summary tick and a graph change resets it.
        Check(log.Note(3606,ids,new[]{1d,1d},Port,()=>"none")==null,"window restarted");
        bool summary=false;
        for(int k=2;k<=600;k++) summary|=log.Note(3600+6*k,new[]{11},new[]{1d},Port,()=>"none")?.Contains("flow summary")==true;
        Check(!summary && log.Note(7206,new[]{11},new[]{1d},Port,()=>"none").Contains("flow summary ticks 3612-7206 (600 cuts"),
            "grille change resets the window");
    }
}
