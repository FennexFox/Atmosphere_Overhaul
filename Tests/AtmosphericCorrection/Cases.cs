using System;
using System.Linq;
using AtmosphereOverhaul.Simulation;

internal static class Cases
{
    private static int passed;
    private static void Check(bool ok,string message)
    { if(!ok)throw new Exception(message); passed++; }
    private static double[][] Rows()
    {
        // Two cells with alpha .125 and a shared face. Exact solution for
        // b=[1,-.5] has mean 2 and a pressure difference 1.5/2.125.
        var rows=new[]{new double[20],new double[20]};
        rows[0][0]=6;rows[1][0]=7;
        foreach(var r in rows) { r[1]=r[2]=1;r[3]=.125;r[13]=1.125;r[14]=1;r[16]=2;r[17]=1; }
        rows[0][15]=1;rows[1][15]=2;
        rows[0][10]=rows[1][9]=1;
        rows[0][6]=1;rows[1][6]=-.5;
        return rows;
    }
    private static void Reject(Action action,string message)
    {try {action();} catch(InvalidOperationException){passed++;return;}throw new Exception(message);}
    private static void Main()
    {
        var rows=Rows();var groups=new[]{new[]{6},new[]{7}};
        var p=RestrictedAtmosphericCorrection.Propose(5,rows,groups,12);
        Check(p.Status=="Accepted"&&p.Reason==null,"nominal accepted");
        Check(Math.Abs(p.Pressure.Average()-2)<1e-6,"constant mode");
        Check(Math.Abs((p.Pressure[0]-p.Pressure[1])-1.5/2.125)<.01,"aggregate GS");
        Check(p.EnergyChange<0&&Math.Abs(p.SignedAfter)<1e-6,"energy/signed residual");
        Check(rows[0][7]==0&&rows[1][7]==0,"read-only proposal");
        var single=RestrictedAtmosphericCorrection.Propose(5,rows,new[]{new[]{6,7}},12);
        Check(single.Status=="Accepted"&&single.Pressure.SequenceEqual(new[]{2f,2f}),"one aggregate direct shift");
        var capped=RestrictedAtmosphericCorrection.Propose(5,rows,groups,1e7);
        Check(capped.Status=="Rejected"&&capped.Pressure.SequenceEqual(new[]{0f,0f}),"shift guard atomic");
        var zero=Rows();zero[0][6]=zero[1][6]=0;
        var z=RestrictedAtmosphericCorrection.Propose(5,zero,groups,12);
        Check(z.Status=="Accepted"&&z.EnergyChange==0&&z.MaxShiftPa==0,"zero residual");
        Reject(()=>RestrictedAtmosphericCorrection.Propose(5,rows,new[]{new[]{6},new[]{6}},12),"duplicate aggregate");
        Reject(()=>RestrictedAtmosphericCorrection.Propose(5,rows,new[]{new[]{6}},12),"incomplete aggregate");
        var crossing=Rows();crossing[0][9]=1;
        Reject(()=>RestrictedAtmosphericCorrection.Propose(5,crossing,groups,12),"crossing face");
        var asym=Rows();asym[0][10]=.5;
        Reject(()=>RestrictedAtmosphericCorrection.Propose(5,asym,groups,12),"asymmetric face");
        var bad=Rows();bad[1][7]=double.NaN;
        Reject(()=>RestrictedAtmosphericCorrection.Propose(5,bad,groups,12),"nonfinite");
        Console.WriteLine("PASS: "+passed+" source-linked atmospheric correction assertions.");
    }
}
