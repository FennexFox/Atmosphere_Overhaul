"""Specialize guarded grid loops only in the temporary .NET cost probe."""


def apply(base, project, sim, patch):
    file = sim / 'GuardedPortBlock.cs'
    # The older disposable transform copies individual loops. Recover only
    # the original branches before inserting its own comparison paths.
    import re
    source = file.read_text(encoding='utf8')
    source = re.sub(r"^#if AO_B10_STRUCTURE\n(.*?)^#endif\n",
                    lambda m: m[1].partition("#else\n")[2], source, flags=re.M | re.S)
    file.write_text(source, encoding='utf8')

    # Unroll the four adjacent products in their original accumulation order.
    start = source.index('        private static double[] Residual(')
    end = source.index('        // Limited roundoff', start)
    original = source[start:end]
    fast = original.replace('Residual(', 'DirectResidual(').replace(
        'for(int k=0;k<4;k++)r+=(double)Face(a,c,k)*p[Neighbour(c,a.Width,k)];',
        '''r+=(double)a.X[c-1]*p[c-1];
                r+=(double)a.X[c]*p[c+1];
                r+=(double)a.Z[c-a.Width]*p[c-a.Width];
                r+=(double)a.Z[c]*p[c+a.Width];''')
    slow = original.replace('var portFlow=', 'if(Probe.Fast)return DirectResidual(a,p,flow);\n            var portFlow=')
    if 'r+=(double)Face(' in fast or slow == original:
        raise ValueError('Unexpected sweep source')
    patch(file, original, fast + slow)

    # Traverse only the requested parity, retaining slot and fixed-cell checks.
    start = source.index('        private static void Smooth(')
    end = source.index('        // Build the Galerkin', start)
    original = source[start:end]
    fast = original.replace('Smooth(', 'ColorSmooth(').replace(
        'for(int x=1;x<w-1;x++)', 'for(int x=1+((1+z+color)&1);x<w-1;x+=2)').replace(
        'color>=0 && ((x+z)&1)!=color || ', '')
    slow = original.replace('int w=a.Width;', '''if(Probe.Fast && color>=0) { ColorSmooth(a,read,write,slot,color); return; }
            int w=a.Width;''')
    if 'x+=2' not in fast or 'color>=0' in fast or slow == original:
        raise ValueError('Unexpected sweep source')
    patch(file, original, fast + slow)

    # Match I.Add's error-free transform on singleton intervals. Four finite
    # floats cannot overflow a double. On any inexact addition rerun the
    # full interval calculation, preserving the outward rounding certificate.
    marker = '        private static float Diag(Input a,int c)'
    patch(file, marker, '''        private static bool ExactFaceAdd(double x,double y,out double v)
        {
            v=x+y;
            double z=v-x;
            return (x-(v-z))+(y-z)==0d;
        }
        private static I FaceSum(float l,float r,float d,float u)
        {
            Need(float.IsFinite(l)&&l>=0 && float.IsFinite(r)&&r>=0 &&
                 float.IsFinite(d)&&d>=0 && float.IsFinite(u)&&u>=0,"invalid face");
            if(ExactFaceAdd(l,r,out double lr) && ExactFaceAdd(lr,d,out double lrd) &&
               ExactFaceAdd(lrd,u,out double total) && total!=0d) return new I(total);
            I sum=new I(0);
            sum=I.Add(sum,new I(l));
            sum=I.Add(sum,new I(r));
            sum=I.Add(sum,new I(d));
            return I.Add(sum,new I(u));
        }
''' + marker)
    start = source.index('            for(int c=0;c<size;c++)', source.index('// Check all active native rows'))
    # ValidateRows now ends before SolveCore starts its first timing span.
    end = source.index('            return result;\n        }\n        private static Result SolveCore(', start)
    original = source[start:end]
    fast = original.replace('for(int c=0;c<size;c++)',
                            'for(int z=0;z<a.Height;z++) for(int x=0;x<a.Width;x++)').replace(
        'Need(Finite(a.Mask[c])', 'int c=z*a.Width+x;\n                Need(Finite(a.Mask[c])').replace(
        '                int x=c%a.Width,z=c/a.Width;\n', '')
    left = fast.index('                I sum=new I(0);')
    right = fast.index('                Need(Finite(Diag', left)
    fast = fast[:left] + '                I sum=FaceSum(a.X[c-1],a.X[c],a.Z[c-a.Width],a.Z[c]);\n' + fast[right:]
    patch(file, original, '            if(Probe.Fast)\n' + fast + '            else\n' + original)
