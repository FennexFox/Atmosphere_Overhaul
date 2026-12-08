using System;
using System.Collections.Generic;
using System.Globalization;

namespace AtmosphereOverhaul.Simulation
{
    // Phase 3.5-C: managed reference candidate. No Unity/native state writes.
    // A is the native float-rounded diagonal and shared face coefficients.
    // A block is grouped by cell, not grille. No lagged RHS or coarse basis.
    internal static class GuardedPortBlock
    {
        internal const int MaxPorts = 16, MaxCells = 262144;
        internal const double MaxPa = 2000d, MaxQ = 200d;
        internal sealed class Input
        {
            internal int Width, Height, Sweeps;
            internal float[] Pressure, Mask, Alpha, Beta, Pn, Rhs, X, Z, Omega;
            // Independent of Omega: nonunit Jacobi relaxation is opt-in.
            internal float JacobiWeight = 1f;
            internal int[] Ports;
            internal double[,] Y;
            internal double[] F0, InitialFlow;
            internal double PaPerUnit, FPerQ;
            internal double PressureLimitPa = MaxPa, FlowLimitQ = MaxQ;
            // R14: certify the combined represented operator instead of
            // requiring Y alone to have an exactly nonnegative rounded row sum.
            internal bool CertifyCombinedDominance;
            // Optional existing native closed-component basis; only bounded R14 replay uses it.
            internal int[][] CoarseGroups;
            // Native EvaluateFlows is observational (writes only the supplied output).
            internal Action<float[], double[]> Evaluate;
        }
        internal sealed class Frame
        {
            internal double[] Before, After, Neighbours, Flow;
            internal double MaxPressurePa, MaxFlowQ, EnergyUpper;
            internal double[][] CoarseRows;
            internal double[] CoarseShift, CoarseFlow, CoarsePorts;
            internal double CoarseEnergyUpper;
        }
        internal sealed class Result
        {
            internal float[] Pressure;
            internal double[] Flow;
            internal int[] Cells;
            internal double[][] Rows;
            internal double InitialMaxPa, InitialMaxQ;
            internal double[] InitialResidual, FinalResidual;
            internal readonly List<Frame> Frames = new List<Frame>();
        }
        private static bool Finite(double x) => !double.IsNaN(x) && !double.IsInfinity(x);
        private static void Need(bool condition, string message)
        { if (!condition) throw new InvalidOperationException("GuardedPortBlock: " + message); }
        // Outward binary64 interval operations. Inputs are exact represented
        // float/double values. No tolerance may turn an uncertain ascent into PASS.
        private struct I
        {
            internal double Lo, Hi;
            internal I(double lo, double hi) { Lo = lo; Hi = hi; }
            internal I(double x) : this(x,x) { }
            private static double Up(double x)
            {
                Need(Finite(x), "interval overflow");
                if (x == 0d) return double.Epsilon;
                return BitConverter.Int64BitsToDouble(BitConverter.DoubleToInt64Bits(x) + (x > 0 ? 1 : -1));
            }
            private static double Down(double x) => -Up(-x);
            internal static I Add(I a, I b)
            {
                if (a.Lo == 0 && a.Hi == 0) return b;
                if (b.Lo == 0 && b.Hi == 0) return a;
                if(a.Lo==a.Hi&&b.Lo==b.Hi)
                {
                    double v=a.Lo+b.Lo,z=v-a.Lo;
                    double err=(a.Lo-(v-z))+(b.Lo-z);
                    if(Finite(v)&&err==0d)return new I(v);
                }
                return new I(Down(a.Lo+b.Lo), Up(a.Hi+b.Hi));
            }
            internal static I Neg(I a) => new I(-a.Hi,-a.Lo);
            internal static I Mul(I a, I b)
            {
                if ((a.Lo == 0 && a.Hi == 0) || (b.Lo == 0 && b.Hi == 0)) return new I(0);
                double x=a.Lo*b.Lo,y=a.Lo*b.Hi,z=a.Hi*b.Lo,w=a.Hi*b.Hi;
                return new I(Down(Math.Min(Math.Min(x,y),Math.Min(z,w))), Up(Math.Max(Math.Max(x,y),Math.Max(z,w))));
            }
        }
        private static float Diag(Input a,int c)
            => a.X[c-1]+a.X[c]+a.Z[c-a.Width]+a.Z[c]+a.Alpha[c]+a.Beta[c];
        private static int Neighbour(int c,int w,int k) => k==0?c-1:k==1?c+1:k==2?c-w:c+w;
        private static float Face(Input a,int c,int k) => k==0?a.X[c-1]:k==1?a.X[c]:k==2?a.Z[c-a.Width]:a.Z[c];
        private static double[] Affine(Input a,float[] p)
        {
            int n=a.Ports.Length; var f=new double[n];
            for(int g=0;g<n;g++) { double v=a.F0[g]; for(int h=0;h<n;h++) v+=a.Y[g,h]*p[a.Ports[h]]; f[g]=v; }
            return f;
        }
        private static double[] Observe(Input a,float[] p,ref double maxPa,ref double maxQ)
        {
            for(int i=0;i<p.Length;i++)
            {
                double pa=Math.Abs((double)p[i])*a.PaPerUnit;
                if(!Finite(pa)||pa>a.PressureLimitPa)Need(false,"pressure envelope cell="+i+" Pa="+pa.ToString("R",CultureInfo.InvariantCulture));
                maxPa=Math.Max(maxPa,pa);
            }
            var f=Affine(a,p); var native=new double[f.Length];
            if(a.Evaluate!=null) a.Evaluate(p,native); else Array.Copy(f,native,f.Length);
            for(int g=0;g<f.Length;g++)
            {
                double q=Math.Abs(native[g])/a.FPerQ;
                if(!Finite(q)||q>a.FlowLimitQ||!Finite(f[g])||Math.Abs(f[g])/a.FPerQ>a.FlowLimitQ)
                    Need(false,"working flow envelope port="+g+" Q="+q.ToString("R",CultureInfo.InvariantCulture));
                Need(Math.Abs(native[g]-f[g])<=1e-12*Math.Max(1d,Math.Abs(f[g])),"native affine disagreement");
                maxQ=Math.Max(maxQ,Math.Max(q,Math.Abs(f[g])/a.FPerQ));
            }
            return native;
        }
        // Full interior active-row residual in diagonal-scaled Pa units. This
        // is a native diagnostic, not the pressure error or a mass ledger.
        private static double[] Residual(Input a,float[] p,double[] flow)
        {
            var portFlow=new double[p.Length];
            for(int g=0;g<a.Ports.Length;g++)portFlow[a.Ports[g]]+=flow[g];
            double sum=0,max=0;int count=0;
            for(int z=1;z<a.Height-1;z++)for(int x=1;x<a.Width-1;x++)
            {
                int c=z*a.Width+x;if(a.Mask[c]<=0)continue;
                double d=Diag(a,c), r=(double)a.Rhs[c]+(double)a.Alpha[c]*a.Pn[c]-d*p[c]-portFlow[c];
                for(int k=0;k<4;k++)r+=(double)Face(a,c,k)*p[Neighbour(c,a.Width,k)];
                double v=Math.Abs(r/d)*a.PaPerUnit;
                Need(Finite(v),"nonfinite full-row residual");sum+=v*v;max=Math.Max(max,v);count++;
            }
            Need(count>0&&Finite(sum),"invalid full-row residual");
            return new[]{(double)count,Math.Sqrt(sum/count),max};
        }
        private static double[,] Factor(double[,] b)
        {
            int n=b.GetLength(0); var l=new double[n,n]; double scale=0;
            for(int i=0;i<n;i++) scale=Math.Max(scale,b[i,i]);
            for(int i=0;i<n;i++) for(int j=0;j<=i;j++)
            {
                double v=b[i,j]; for(int k=0;k<j;k++) v-=l[i,k]*l[j,k];
                if(i==j) { Need(Finite(v)&&v>1e-10*scale,"singular or weak port pivot"); l[i,j]=Math.Sqrt(v); }
                else { l[i,j]=v/l[j,j]; Need(Finite(l[i,j]),"factor overflow"); }
            }
            return l;
        }
        private static double[] SolveFactor(double[,] l,double[] r)
        {
            int n=r.Length; var x=(double[])r.Clone();
            for(int i=0;i<n;i++) { for(int j=0;j<i;j++) x[i]-=l[i,j]*x[j]; x[i]/=l[i,i]; }
            for(int i=n-1;i>=0;i--) { for(int j=i+1;j<n;j++) x[i]-=l[j,i]*x[j]; x[i]/=l[i,i]; }
            return x;
        }
        internal static bool ValidJacobiWeight(Input a) => a.JacobiWeight>0f && a.JacobiWeight<=1f
            && (a.Omega==null || a.JacobiWeight==1f);
        private static void Smooth(Input a,float[] read,float[] write,int[] slot,int color)
        {
            int w=a.Width;
            for(int z=1;z<a.Height-1;z++) for(int x=1;x<w-1;x++)
            {
                int c=z*w+x;
                if(color>=0 && ((x+z)&1)!=color || slot[c]>=0) continue;
                if(a.Mask[c]<=0f) { write[c]=0; continue; }
                float d=Diag(a,c);
                float gs=(a.Rhs[c]+a.Alpha[c]*a.Pn[c]+read[c-1]*a.X[c-1]+read[c+1]*a.X[c]
                          +read[c-w]*a.Z[c-w]+read[c+w]*a.Z[c])/d;
                // Preserve the original direct store for unit Jacobi and the SOR path.
                write[c]=color<0?(a.JacobiWeight==1f?gs:read[c]+a.JacobiWeight*(gs-read[c]))
                    :read[c]+a.Omega[c]*(gs-read[c]);
            }
        }
        // Build the Galerkin matrix for the same represented operator as the
        // implicit port block. Reuse native group membership, not the legacy
        // alpha+beta diagonal identity (float32 diagonal rounding matters).
        private sealed class Coarse
        {
            internal int[] Group;
            internal int[][] Cells;
            internal double[,] Factor;
        }
        private static Coarse BuildCoarse(Input a)
        {
            if(a.CoarseGroups==null)return null;
            int n=a.CoarseGroups.Length, size=a.Pressure.Length, total=0;
            Need(n>0&&n<=16,"coarse group count");
            var c=new Coarse{Group=new int[size],Cells=a.CoarseGroups};
            for(int i=0;i<size;i++)c.Group[i]=-1;
            for(int g=0;g<n;g++)
            {
                Need(c.Cells[g]!=null&&c.Cells[g].Length>0,"empty coarse group");
                total+=c.Cells[g].Length;Need(total<=4096,"coarse evidence cell cap");
                foreach(int i in c.Cells[g])
                {
                    Need(i>=0&&i<size&&i%a.Width>0&&i%a.Width<a.Width-1&&i/a.Width>0&&i/a.Width<a.Height-1&&a.Mask[i]>0&&c.Group[i]<0,"invalid coarse membership");
                    c.Group[i]=g;
                }
            }
            var mat=new double[n,n];
            for(int g=0;g<n;g++)foreach(int i in c.Cells[g])
            {
                double diag=Diag(a,i);
                for(int k=0;k<4;k++)
                {
                    int j=c.Group[Neighbour(i,a.Width,k)];double f=Face(a,i,k);
                    if(j==g)diag-=f;
                    else if(j>g)mat[g,j]-=f;
                }
                mat[g,g]+=diag;
            }
            for(int g=0;g<a.Ports.Length;g++)for(int h=0;h<a.Ports.Length;h++)
            {
                int i=c.Group[a.Ports[g]],j=c.Group[a.Ports[h]];
                if(i>=0&&j>=i)mat[i,j]+=a.Y[g,h];
            }
            for(int i=0;i<n;i++)for(int j=i+1;j<n;j++)mat[j,i]=mat[i,j];
            c.Factor=Factor(mat);return c;
        }
        private static double[] ApplyCoarse(Input a,Coarse c,float[] p,double[] flow,Frame frame)
        {
            int n=c.Cells.Length;
            var projected=new double[n];var old=(float[])p.Clone();var delta=new I[p.Length];
            var rows=new List<double[]>();var residual=new List<I>();
            for(int g=0;g<n;g++)foreach(int i in c.Cells[g])
            {
                double d=Diag(a,i),v=old[i];
                I r=I.Add(new I(a.Rhs[i]),I.Mul(new I(a.Alpha[i]),new I(a.Pn[i])));
                r=I.Add(r,I.Neg(I.Mul(new I(d),new I(v))));
                double sum=(double)a.Rhs[i]+(double)a.Alpha[i]*a.Pn[i]-d*v;
                var row=new double[]{i,g,d,a.Rhs[i],a.Alpha[i],a.Pn[i],a.Beta[i],Face(a,i,0),Face(a,i,1),Face(a,i,2),Face(a,i,3),v,0,0,0,0,0};
                for(int k=0;k<4;k++)
                {
                    double f=Face(a,i,k),near=old[Neighbour(i,a.Width,k)];row[13+k]=near;
                    sum+=f*near;r=I.Add(r,I.Mul(new I(f),new I(near)));
                }
                for(int j=0;j<a.Ports.Length;j++)if(a.Ports[j]==i)
                {
                    sum-=flow[j];r=I.Add(r,new I(-a.F0[j]));
                    for(int h=0;h<a.Ports.Length;h++)r=I.Add(r,I.Neg(I.Mul(new I(a.Y[j,h]),new I(old[a.Ports[h]]))));
                }
                projected[g]+=sum;rows.Add(row);residual.Add(r);
            }
            var shift=SolveFactor(c.Factor,projected);
            foreach(var row in rows)
            {
                int i=(int)row[0],g=(int)row[1];float v=(float)(old[i]+shift[g]);
                Need(Finite(v),"nonfinite coarse store");p[i]=v;row[12]=v;
                delta[i]=v==old[i]?new I(0):I.Add(new I(v),new I(-old[i]));
            }
            I energy=new I(0);
            for(int k=0;k<rows.Count;k++)
            {
                var row=rows[k];int i=(int)row[0];I bd=I.Mul(new I(row[2]),delta[i]);
                for(int j=0;j<4;j++)bd=I.Add(bd,I.Mul(new I(-Face(a,i,j)),delta[Neighbour(i,a.Width,j)]));
                for(int j=0;j<a.Ports.Length;j++)if(a.Ports[j]==i)
                    for(int h=0;h<a.Ports.Length;h++)bd=I.Add(bd,I.Mul(new I(a.Y[j,h]),delta[a.Ports[h]]));
                energy=I.Add(energy,I.Mul(delta[i],I.Add(I.Neg(residual[k]),I.Mul(new I(.5),bd))));
            }
            Need(Finite(energy.Hi)&&energy.Hi<=0,"uncertified stored coarse energy");
            frame.CoarseRows=rows.ToArray();frame.CoarseShift=shift;frame.CoarseEnergyUpper=energy.Hi;
            frame.CoarsePorts=new double[a.Ports.Length];for(int g=0;g<a.Ports.Length;g++)frame.CoarsePorts[g]=p[a.Ports[g]];
            frame.CoarseFlow=Observe(a,p,ref frame.MaxPressurePa,ref frame.MaxFlowQ);
            return frame.CoarseFlow;
        }
        internal static Result Solve(Input a,int rejectAfter=0)
            => SolveCore(a,rejectAfter,false);

        // Explicit B04c entry. Existing C and B03b callers retain the passive
        // gate; no affine opt-in is stored on the shared Input object.
        internal static Result SolveAffine(Input a,int rejectAfter=0)
            => SolveCore(a,rejectAfter,true);

        private static Result SolveCore(Input a,int rejectAfter,bool affine)
        {
            Need(a!=null&&a.Width>=3&&a.Height>=3&&(long)a.Width*a.Height<=MaxCells,"grid bounds");
            Need(!affine || a.CertifyCombinedDominance,"combined dominance required for affine source");
            int size=a.Width*a.Height,n=a.Ports==null?0:a.Ports.Length;
            Need(n>0&&n<=MaxPorts&&a.Sweeps>0&&a.Sweeps<=64,"port/sweep bounds");
            Need(Finite(a.PaPerUnit)&&a.PaPerUnit>0&&Finite(a.FPerQ)&&a.FPerQ>0,"scales");
            Need(Finite(a.PressureLimitPa)&&a.PressureLimitPa>0&&a.PressureLimitPa<=MaxPa
                &&Finite(a.FlowLimitQ)&&a.FlowLimitQ>0&&a.FlowLimitQ<=MaxQ,"guard envelope configuration");
            foreach(var arr in new[]{a.Pressure,a.Mask,a.Alpha,a.Beta,a.Pn,a.Rhs,a.X,a.Z})
                Need(arr!=null&&arr.Length==size,"grid shape");
            Need(a.Omega==null||a.Omega.Length==size,"omega shape");
            Need(ValidJacobiWeight(a),"invalid Jacobi weight");
            Need(a.Y!=null&&a.Y.GetLength(0)==n&&a.Y.GetLength(1)==n&&a.F0!=null&&a.F0.Length==n&&a.InitialFlow!=null&&a.InitialFlow.Length==n,"response shape");
            var cells=new SortedSet<int>();
            foreach(int c in a.Ports) { Need(c>=0&&c<size&&c%a.Width>0&&c%a.Width<a.Width-1&&c/a.Width>0&&c/a.Width<a.Height-1&&a.Mask[c]>0,"invalid port cell"); cells.Add(c); }
            var result=new Result {Cells=new int[cells.Count]}; cells.CopyTo(result.Cells);
            var slot=new int[size]; for(int c=0;c<size;c++) slot[c]=-1;
            int m=result.Cells.Length;
            for(int i=0;i<m;i++) slot[result.Cells[i]]=i;
            // Require symmetric graph response. Only the explicit affine
            // entry accepts finite forcing; the Hessian checks are unchanged.
            for(int g=0;g<n;g++)
            {
                if(affine) Need(Finite(a.F0[g]),"nonfinite affine source");
                else Need(a.F0[g]==0d,"nonpassive affine source");
                // Exact row sum via a lower bound, with exact pair cancellation
                // allowed for the common two-port null mode.
                double diag=a.Y[g,g]; Need(Finite(diag)&&diag>=0,"response diagonal");
                I sum=new I(0); int offCount=0; double only=0;
                for(int h=0;h<n;h++) if(g!=h)
                {
                    double y=a.Y[g,h]; Need(Finite(y)&&y<=0&&y==a.Y[h,g],"asymmetric/nonpassive response");
                    if(y!=0) {offCount++;only=y;sum=I.Add(sum,new I(-y));}
                }
                if(!a.CertifyCombinedDominance)
                    Need(offCount==0||(offCount==1?diag>=-only:diag>=sum.Hi),"response not certified PSD");
            }
            // Check all active native rows, not just the measured 79-cell patch.
            for(int c=0;c<size;c++)
            {
                Need(Finite(a.Mask[c])&&Finite(a.Pressure[c]),"invalid initial field");
                int x=c%a.Width,z=c/a.Width;
                if(x==0||x==a.Width-1||z==0||z==a.Height-1||a.Mask[c]<=0)
                { Need(a.Pressure[c]==0f,"nonzero fixed cell"); continue; }
                Need(Finite(a.Alpha[c])&&a.Alpha[c]>0&&Finite(a.Beta[c])&&a.Beta[c]>=0&&Finite(a.Pn[c])&&Finite(a.Rhs[c]),"invalid atmospheric coefficients");
                I sum=new I(0);
                for(int k=0;k<4;k++) { float f=Face(a,c,k); Need(Finite(f)&&f>=0,"invalid face"); sum=I.Add(sum,new I(f)); }
                Need(Finite(Diag(a,c))&&Diag(a,c)>sum.Hi,"nonpositive native row storage");
                if(a.CertifyCombinedDominance&&slot[c]>=0)
                {
                    // All cross-cell coefficients are nonpositive. With exact
                    // symmetry, positive combined row sums certify SPD even
                    // if Y has a negative rounding-sized row-sum defect.
                    I margin=I.Add(new I(Diag(a,c)),I.Neg(sum));
                    for(int g=0;g<n;g++)if(a.Ports[g]==c)
                        for(int h=0;h<n;h++)margin=I.Add(margin,new I(a.Y[g,h]));
                    Need(margin.Lo>0,"combined operator not certified SPD");
                }
                Need(a.Omega==null||Finite(a.Omega[c])&&a.Omega[c]>0&&a.Omega[c]<2,"invalid omega");
            }
            var b=new double[m,m]; result.Rows=new double[m][];
            for(int i=0;i<m;i++)
            {
                int c=result.Cells[i]; b[i,i]=Diag(a,c);
                result.Rows[i]=new double[]{c,Diag(a,c),a.Rhs[c],a.Alpha[c],a.Pn[c],a.Beta[c],Face(a,c,0),Face(a,c,1),Face(a,c,2),Face(a,c,3)};
                for(int k=0;k<4;k++) { int j=slot[Neighbour(c,a.Width,k)]; if(j>=0) b[i,j]-=Face(a,c,k); }
            }
            for(int g=0;g<n;g++) for(int h=0;h<n;h++) b[slot[a.Ports[g]],slot[a.Ports[h]]]+=a.Y[g,h];
            // Exact symmetry of the source is already checked; if summation
            // order makes the assembled matrix asymmetric, reject rather than average.
            for(int i=0;i<m;i++) for(int j=0;j<m;j++) Need(Finite(b[i,j])&&b[i,j]==b[j,i],"assembled block symmetry");
            var l=Factor(b);
            // Small, bounded block: estimate infinity condition via inverse columns.
            double bn=0,invn=0; var sums=new double[m];
            for(int i=0;i<m;i++) { double s=0;for(int j=0;j<m;j++)s+=Math.Abs(b[i,j]);bn=Math.Max(bn,s); var unit=new double[m];unit[i]=1;var inv=SolveFactor(l,unit);for(int j=0;j<m;j++)sums[j]+=Math.Abs(inv[j]); }
            foreach(double s in sums)invn=Math.Max(invn,s);
            Need(Finite(bn*invn)&&bn*invn<=1e10,"ill-conditioned port block");
            var coarse=BuildCoarse(a);
            var p=(float[])a.Pressure.Clone(); var flow=Observe(a,p,ref result.InitialMaxPa,ref result.InitialMaxQ);
            for(int g=0;g<n;g++) Need(a.InitialFlow[g]==flow[g],"initial native flow mismatch");
            result.InitialResidual=Residual(a,p,flow);
            for(int sweep=1;sweep<=a.Sweeps;sweep++)
            {
                var frame=new Frame {Before=new double[m],After=new double[m],Neighbours=new double[m*4]};
                if(a.Omega==null) { var q=(float[])p.Clone(); Smooth(a,p,q,slot,-1);p=q; }
                else { Smooth(a,p,p,slot,0); Observe(a,p,ref frame.MaxPressurePa,ref frame.MaxFlowQ); Smooth(a,p,p,slot,1); }
                flow=Observe(a,p,ref frame.MaxPressurePa,ref frame.MaxFlowQ);
                var residual=new double[m]; var exactR=new I[m];
                for(int i=0;i<m;i++)
                {
                    int c=result.Cells[i]; double old=p[c];frame.Before[i]=old;
                    double r=(double)a.Rhs[c]+(double)a.Alpha[c]*a.Pn[c]-(double)Diag(a,c)*old;
                    I ri=I.Add(new I(a.Rhs[c]), I.Mul(new I(a.Alpha[c]),new I(a.Pn[c])));
                    ri=I.Add(ri,I.Neg(I.Mul(new I(Diag(a,c)),new I(old))));
                    for(int k=0;k<4;k++) { double v=p[Neighbour(c,a.Width,k)],f=Face(a,c,k); frame.Neighbours[i*4+k]=v; r+=f*v;ri=I.Add(ri,I.Mul(new I(f),new I(v))); }
                    for(int g=0;g<n;g++) if(slot[a.Ports[g]]==i)
                    {
                        r-=flow[g];ri=I.Add(ri,new I(-a.F0[g]));
                        for(int h=0;h<n;h++)ri=I.Add(ri,I.Neg(I.Mul(new I(a.Y[g,h]),new I(p[a.Ports[h]]))));
                    }
                    residual[i]=r;exactR[i]=ri;
                }
                var delta=SolveFactor(l,residual);var d=new I[m];
                for(int i=0;i<m;i++)
                {
                    float q=(float)(frame.Before[i]+delta[i]);Need(Finite(q),"nonfinite port store"); frame.After[i]=q;
                    d[i]=q==frame.Before[i]?new I(0):I.Add(new I(q),new I(-frame.Before[i]));
                }
                I e=new I(0);
                for(int i=0;i<m;i++)
                {
                    int c=result.Cells[i];I v=I.Mul(new I(Diag(a,c)),d[i]);
                    for(int k=0;k<4;k++) {int j=slot[Neighbour(c,a.Width,k)];if(j>=0)v=I.Add(v,I.Mul(new I(-Face(a,c,k)),d[j]));}
                    for(int g=0;g<n;g++)if(slot[a.Ports[g]]==i)for(int h=0;h<n;h++)v=I.Add(v,I.Mul(new I(a.Y[g,h]),d[slot[a.Ports[h]]]));
                    e=I.Add(e,I.Mul(d[i],I.Add(I.Neg(exactR[i]),I.Mul(new I(.5),v))));
                }
                Need(Finite(e.Hi)&&e.Hi<=0,"uncertified stored block energy"); frame.EnergyUpper=e.Hi;
                for(int i=0;i<m;i++)p[result.Cells[i]]=(float)frame.After[i];
                frame.Flow=Observe(a,p,ref frame.MaxPressurePa,ref frame.MaxFlowQ);
                flow=frame.Flow;
                if(coarse!=null&&(sweep%8==0||sweep==a.Sweeps))
                {
                    try { flow=ApplyCoarse(a,coarse,p,flow,frame); }
                    catch(InvalidOperationException ex) { throw new InvalidOperationException("GuardedPortBlock: coarse at sweep "+sweep+": "+ex.Message,ex); }
                }
                result.Frames.Add(frame);
                Need(rejectAfter!=sweep,"injected rejection after scratch sweep");
            }
            result.Pressure=p;result.Flow=flow;
            result.FinalResidual=Residual(a,p,flow);return result;
        }
    }
}
