"""Offline hot-loop comparison. Only the staged copy sees these kernels."""


def apply(base, project, sim, patch):
    import grid
    import sweep
    grid.apply(base, project, sim, patch)
    sweep.apply(base, project, sim, patch)
    gmres = project/'GeneralizedGmres.cs'
    patch(gmres, 'using System.Linq;', '''using System.Linq;
using V = System.Numerics.Vector<double>;
using F = System.Numerics.Vector<float>;''')
    # Derive contiguous active spans once per factor. Never touch inactive
    # lanes, including the halo. Preserve the order of every scalar reduction.
    patch(gmres, 'private readonly int width;', '''private readonly int width;
    private readonly (int start, int end)[] runs;
    private static (int,int)[] Runs(int[] rows)
    {
        var spans = new List<(int,int)>();
        for (int i=0; i<rows.Length;)
        {
            int lo=rows[i++], end=lo+1;
            while (i<rows.Length && rows[i]==end) { i++; end++; }
            spans.Add((lo,end));
        }
        return spans.ToArray();
    }''')
    patch(gmres, 'diagonal = new double[n];', '''if (Probe.Fast) runs=Runs(cells);
        diagonal = new double[n];''')
    dot = 'foreach (int c in cells) sum += x[c] * y[c];'
    patch(gmres, dot, '''if (Probe.Fast)
        {
            foreach (var (lo,end) in runs)
                for (int i=lo; i<end; i++) sum += x[i]*y[i];
        }
        else '''+dot)
    axpy = 'foreach (int c in cells) y[c] += alpha * x[c];'
    patch(gmres, axpy, '''if (Probe.Fast)
        {
            var scale = new V(alpha);
            foreach (var (lo,end) in runs)
            {
                int i=lo;
                for (; i<=end-V.Count; i+=V.Count)
                    (new V(y,i) + scale * new V(x,i)).CopyTo(y,i);
                for (; i<end; i++) y[i] += alpha*x[i];
            }
        }
        else '''+axpy)
    # Widen face coefficients before arithmetic. Keep sparse projections
    # on the scalar path and retain the original port loop after the stencil.
    site = 'foreach (int c in rows)\n            result[c] = diagonal[c]'
    patch(gmres, site, '''if (Probe.Fast && ReferenceEquals(rows,cells))
        {
            var east=a.X;
            var north=a.Z;
            int w=a.Width;
            foreach (var (lo,end) in runs)
            {
                int i=lo;
                for (; i<=end-F.Count; i+=F.Count)
                {
                    System.Numerics.Vector.Widen(new F(east,i-1),out V l0,out V l1);
                    System.Numerics.Vector.Widen(new F(east,i),out V r0,out V r1);
                    System.Numerics.Vector.Widen(new F(north,i-w),out V d0,out V d1);
                    System.Numerics.Vector.Widen(new F(north,i),out V u0,out V u1);
                    int j=i+V.Count;
                    (new V(diagonal,i)*new V(x,i)-l0*new V(x,i-1)-r0*new V(x,i+1)
                        -d0*new V(x,i-w)-u0*new V(x,i+w)).CopyTo(result,i);
                    (new V(diagonal,j)*new V(x,j)-l1*new V(x,j-1)-r1*new V(x,j+1)
                        -d1*new V(x,j-w)-u1*new V(x,j+w)).CopyTo(result,j);
                }
                for (; i<end; i++)
                    result[i]=diagonal[i]*x[i]-(double)east[i-1]*x[i-1]-(double)east[i]*x[i+1]
                        -(double)north[i-w]*x[i-w]-(double)north[i]*x[i+w];
            }
        }
        else '''+site)
