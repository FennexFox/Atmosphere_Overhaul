"""Bounded offline reference; never writes native pressure or transport."""
import numpy as np
from audit_c_base_coupling import checked_system, implicit_matrix


def guarded_sweep(A,S,Y,b,F0,colors,omega,method,p,flow,*,pa_per_unit,f_per_q,max_pa,max_q):
    """Return proposed buffers or unchanged copies. Limits are caller supplied.

    Frozen conditional system only. Flow is affine working flow, not transport.
    """
    old=np.array(p,copy=True); oldflow=np.array(flow,copy=True)
    def reject(reason): return old.copy(),oldflow.copy(),reason
    try:
        if not all(np.isfinite(x) and x>0 for x in (pa_per_unit,f_per_q,max_pa,max_q)):
            return reject('invalid limits')
        A,S,Y,b,F0,colors,omega,_,_=checked_system(A,S,Y,b,F0,colors,omega)
        _,B,ports=implicit_matrix(A,S,Y,colors,omega,method)
        rhs=b-S@F0
        if old.shape!=b.shape or oldflow.shape!=F0.shape: return reject('shape')
        if not np.array_equal(old,old.astype(np.float32).astype(float)): return reject('not binary32')
        def bounded(x,f):
            return (np.isfinite(x).all() and np.isfinite(f).all() and
                    np.all(np.abs(x)*pa_per_unit<=max_pa) and np.all(np.abs(f)/f_per_q<=max_q))
        if not bounded(old,oldflow): return reject('initial bounds')
        if not np.allclose(oldflow,F0+Y@S.T@old,rtol=1e-12,atol=1e-12): return reject('initial affine flow')
        non=np.ones(len(b),dtype=bool); non[ports]=False
        q=old.astype(float).copy()
        groups=[non] if method=='Jacobi' else [non&(colors==k) for k in (0,1)]
        if method=='Jacobi':
            # Unit Jacobi stores the direct target, not a residual increment.
            # Exclude the diagonal before multiplication to avoid cancellation.
            off=B.copy()
            np.fill_diagonal(off,0)
        for mask in groups:
            if method=='Jacobi':
                q[mask]=((rhs-off@q)[mask]/np.diag(B)[mask]).astype(np.float32)
            else:
                q[mask]=(q[mask]+omega[mask]*(rhs-B@q)[mask]/np.diag(B)[mask]).astype(np.float32)
            if not bounded(q,F0+Y@S.T@q): return reject('smoothing bounds')
        if len(ports):
            before=q.copy(); block=B[np.ix_(ports,ports)]
            q[ports]=(q[ports]+np.linalg.solve(block,(rhs-B@q)[ports])).astype(np.float32)
            # Exact rational check on actual stored increments and binary64 input coefficients.
            from fractions import Fraction as F
            d=[F(float(q[i]))-F(float(before[i])) for i in ports]
            r=[F(float(rhs[i]))-sum(F(float(B[i,j]))*F(float(before[j])) for j in range(len(b))) for i in ports]
            change=sum(d[i]*(-r[i]+sum(F(float(block[i,j]))*d[j] for j in range(len(d)))/2) for i in range(len(d)))
            if change>0: return reject('stored block energy ascent')
        f=F0+Y@S.T@q
        if not bounded(q,f): return reject('final bounds')
        return q,f,'accepted'
    except (ValueError,ArithmeticError,np.linalg.LinAlgError):
        return reject('unsupported system')
