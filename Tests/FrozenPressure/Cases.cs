using System;
using AtmosphereOverhaul.Simulation;

internal static class Cases
{
    private static void Check(bool ok) { if (!ok) throw new Exception("Assertion failed."); }
    private static void Reject(Action action)
    {
        try { action(); } catch (InvalidOperationException) { return; }
        throw new Exception("Invalid capture accepted.");
    }
    private static void Main()
    {
        const int w = 5, h = 5, n = w*h;
        int[] cells = { 6,7,8 }, ports = { 16,16 };
        var mask = new float[n]; var roof = new float[n]; var fx = new float[n]; var fz = new float[n];
        var alpha = new float[n]; var beta = new float[n]; var pn = new float[n]; var rhs = new float[n];
        var p = new float[n]; var stored = new float[n]; var div = new float[n]; var temp = new float[n];
        var enc = new int[n]; var agg = new int[n]; int[] ec = { 0,3 }, ac = { 0,2,1 };
        foreach (int i in cells) { mask[i]=roof[i]=1; alpha[i]=0.125f; enc[i]=1; agg[i]=i==8?2:1; p[i]=i; }
        fx[6]=1; fx[7]=0.5f;
        Func<double[][]> capture = () => FrozenPressureRows.Capture(w,h,cells,mask,roof,fx,fz,ports,
            alpha,beta,pn,rhs,p,stored,enc,agg,ec,ac,div,temp);
        var rows=capture(); Check(rows.Length==3 && rows[0].Length==FrozenPressureRows.Columns);
        Check(rows[0][7]==6 && rows[1][13]==1.625 && rows[2][15]==2);
        p[6]=12; Check(rows[0][7]==6 && capture()[0][7]==12); // detached snapshot
        fx[5]=0.1f; Reject(()=>capture()); fx[5]=0;
        fx[7]=0; Reject(()=>capture()); fx[7]=0.5f;
        ports[1]=7; Reject(()=>capture()); ports[1]=16;
        cells[1]=6; Reject(()=>capture()); cells[1]=7;
        ac[1]=3; Reject(()=>capture()); ac[1]=2;
        ec[1]=4; Reject(()=>capture()); ec[1]=3;
        beta[7]=0.1f; Reject(()=>capture()); beta[7]=0;
        alpha[7]=0.25f; Reject(()=>capture()); alpha[7]=0.125f;
        p[7]=float.NaN; Reject(()=>capture()); p[7]=7;
        roof[7]=0; Reject(()=>capture()); roof[7]=1;
        Check(capture().Length==3);
        Console.WriteLine("PASS: source-linked frozen pressure row extraction and support guards.");
    }
}
