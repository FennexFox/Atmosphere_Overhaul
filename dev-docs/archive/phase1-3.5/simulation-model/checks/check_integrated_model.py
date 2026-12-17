"""E0 manufactured tests for the Phase 3.5-A design.

Requires NumPy. No C# implementation, live capture, or runtime validation.
"""
import unittest
import numpy as np


def assemble(n, edges, alpha, beta=None):
    alpha = np.broadcast_to(alpha, (n,))
    a = np.diag(alpha + (np.zeros(n) if beta is None else beta)).astype(float)
    for i, j, f in edges:
        a[i, i] += f
        a[j, j] += f
        a[i, j] -= f
        a[j, i] -= f
    return a


def basis(n, groups):
    z = np.zeros((n, len(groups)))
    for j, group in enumerate(groups):
        z[group, j] = 1
    return z


def scatter(n, ports):
    return basis(n, [[i] for i in ports])


def eligible(e, n, edges, alpha, beta, ports=(), nozzles=(),
             groups=(), fixed=(), roofed=None):
    """Manufactured predicate only: native support selection remains E1."""
    s = set(e)
    if not s or len(s) != len(e) or not s <= set(range(n)):
        return False
    if s.intersection(set(ports) | set(nozzles) | set(fixed)):
        return False
    if roofed is not None and not s <= set(roofed):
        return False
    if any(s.intersection(group) for group in groups):
        return False
    if any(alpha[i] <= 0 or alpha[i] != alpha[e[0]] or beta[i] != 0 for i in s):
        return False
    if any(f > 0 and ((i in s) != (j in s)) for i, j, f in edges):
        return False
    return True


def gs(a, g, sweeps=24):
    x = np.zeros(len(g))
    for _ in range(sweeps):
        for i in range(len(x)):
            x[i] += (g[i] - a[i] @ x) / a[i, i]
    return x


def isolated_correction(a, b, p, aggregate_groups):
    """Apply only on selected support; recompute residual between stages."""
    z = basis(len(p), aggregate_groups)
    e = z.sum(axis=1)
    p1 = p + z @ gs(z.T @ a @ z, z.T @ (b - a @ p))
    return p1 + e * (e @ (b - a @ p1)) / (e @ a @ e)


def energy(a, b, p):
    error = p - np.linalg.solve(a, b)
    return 0.5 * error @ a @ error


def scale(a, b, p):
    q = np.abs(b) + np.abs(a) @ np.abs(p)
    return np.maximum(q, 1e-12 * max(1, np.max(q)))


class IntegratedModelChecks(unittest.TestCase):
    def setUp(self):
        self.edges = [(0, 1, 1.), (1, 2, .25), (2, 3, 1.),
                      (3, 4, 1.), (5, 6, 1.)]
        self.alpha = np.full(7, 1e-3)
        self.beta = np.zeros(7)
        self.a = assemble(7, self.edges, self.alpha)
        self.b = np.array([.001, -.003, .002, .004, -.001, .02, -.01])
        self.p = np.array([.2, -.1, .7, .4, -.8, .5, -.25])
        self.e = [0, 1, 2, 3, 4]
        self.groups = [[0, 1], [2], [3, 4]]

    def test_closed_balance_signed(self):
        r = self.b - self.a @ self.p
        np.testing.assert_allclose(r[self.e].sum(),
                                   (self.b - self.alpha*self.p)[self.e].sum(),
                                   rtol=0, atol=1e-12)

    def test_exact_reference(self):
        p = np.linalg.solve(self.a, self.b)
        self.assertLessEqual(np.max(np.abs(self.b-self.a@p)/scale(self.a,self.b,p)),
                             1e-12)

    def test_single_room_constant_source(self):
        a = assemble(5, [(i, i+1, 1.) for i in range(4)], .001)
        for sign in (-1, 1):
            b = np.full(5, sign*.002)
            p = isolated_correction(a,b,np.zeros(5),[list(range(5))])
            np.testing.assert_allclose(p, sign*2, atol=1e-12)

    def test_multi_aggregate(self):
        new = isolated_correction(self.a,self.b,self.p,self.groups)
        self.assertLess(abs((self.b-self.a@new)[self.e].sum()), 1e-12)
        self.assertLess(energy(self.a,self.b,new), energy(self.a,self.b,self.p))
        np.testing.assert_array_equal(new[5:],self.p[5:])

    def test_nested_basis_rank(self):
        z = basis(7,self.groups)
        joint = np.column_stack((z,z.sum(axis=1)))
        self.assertEqual(np.linalg.matrix_rank(joint), len(self.groups))

    def test_port_duplicate_and_disjoint_correction(self):
        s = scatter(7,[5,5,6])
        y = np.array([[2.,-.8,-1.2],[-.8,1.5,-.7],[-1.2,-.7,1.9]])
        bmat = self.a + s@y@s.T
        new = isolated_correction(self.a,self.b,self.p,self.groups)
        np.testing.assert_array_equal(y@s.T@new, y@s.T@self.p)
        self.assertAlmostEqual((bmat-self.a)[5,5], 2+1.5-1.6)
        self.assertLess(energy(bmat,self.b,new),energy(bmat,self.b,self.p))

    def test_disjoint_order(self):
        s = scatter(7,[5,6])
        a = self.a + s@np.array([[2.,-2.],[-2.,2.]])@s.T
        def duct(p):
            z = basis(7,[[5,6]])
            return p + z@np.linalg.solve(z.T@a@z,z.T@(self.b-a@p))
        def atmospheric(p):
            return isolated_correction(a,self.b,p,self.groups)
        np.testing.assert_allclose(duct(atmospheric(self.p)),
                                   atmospheric(duct(self.p)),atol=1e-12)

    def test_support_exclusion(self):
        args=(self.e,7,self.edges,self.alpha,self.beta)
        self.assertTrue(eligible(*args,ports=[5,6]))
        for kw in ({"ports":[2]}, {"nozzles":[2]}, {"groups":[[2,6]]},
                   {"fixed":[2]}, {"roofed":[0,1,2,3]}):
            self.assertFalse(eligible(*args,**kw))
        self.assertFalse(eligible(self.e,7,self.edges+[(4,5,.1)],
                                  self.alpha,self.beta))
        beta=self.beta.copy(); beta[1]=.1
        self.assertFalse(eligible(self.e,7,self.edges,self.alpha,beta))
        alpha=self.alpha.copy(); alpha[1]*=2
        self.assertFalse(eligible(self.e,7,self.edges,alpha,self.beta))

    def test_actual_float_application_energy(self):
        new = isolated_correction(self.a,self.b,self.p,self.groups).astype(
            np.float32).astype(float)
        old = self.p.astype(np.float32).astype(float)
        # Restore exact outside-support values in the native application.
        new[5:] = old[5:]
        delta=new-old
        de=-delta@(self.b-self.a@old)+.5*delta@self.a@delta
        self.assertLess(de,0)
        self.assertAlmostEqual(de,energy(self.a,self.b,new)-
                               energy(self.a,self.b,old),places=11)

    def test_pressure_source_balance(self):
        # Closed uniform alpha, ordinary non-floor scaling, no duct/nozzle.
        dt=.2; a=2.; h=a/2; rho=1.2; pref=1e5
        c=dt/(a*rho); alpha=rho/(dt*dt*h*pref)
        mat=assemble(3,[(0,1,1.),(1,2,1.)],alpha)
        pn=c*np.array([50.,-50.,0.])
        v=np.array([-.001,-.002,.001])
        b=alpha*pn+v/(dt*a*h)
        p=np.linalg.solve(mat,b)+.05  # intentional signed residual
        r=b-mat@p
        np.testing.assert_allclose(((p-pn)/c).sum(),
                                   pref*v.sum()-r.sum()/(alpha*c),atol=1e-8)

    def test_split_operator_counterexample(self):
        # Small energy decrease can coincide with larger Euclidean residual.
        a=np.diag([1.,100.])
        b=np.array([1.,0.]); p=np.zeros(2)
        z=np.array([1.,1.]); new=p+z*(z@(b-a@p))/(z@a@z)
        self.assertLess(energy(a,b,new),energy(a,b,p))
        self.assertGreater(np.linalg.norm(b-a@new),np.linalg.norm(b-a@p))

    def test_correction_cadence(self):
        for n, expected in [(24,[8,16,24]),(23,[8,16,23]),
                            (1,[1]),(8,[8]),(25,[8,16,24,25])]:
            self.assertEqual([i for i in range(1,n+1) if i%8==0 or i==n],
                             expected)


if __name__ == "__main__":
    unittest.main()
