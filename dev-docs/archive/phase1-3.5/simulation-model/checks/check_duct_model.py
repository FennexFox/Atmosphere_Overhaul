"""Independent manufactured checks for simulation-model chapters 06/08.

Requires NumPy. Run from the repository root with Python 3:
    python dev-docs/archive/phase1-3.5/simulation-model/checks/check_duct_model.py
These are algebraic reference checks, not linked C# or runtime tests.
"""
import unittest
import numpy as np


def network(H, gg, C, gc, J, gs, eg, ec, es):
    """Frozen positive-conductance network, anchored by ports or sky."""
    G, Gc, Gs = np.diag(gg), np.diag(gc), np.diag(gs)
    K = C @ Gc @ C.T + H @ G @ H.T + J @ Gs @ J.T
    f = H @ G @ eg + J @ Gs @ es - C @ Gc @ ec
    Y = G - G @ H.T @ np.linalg.solve(K, H @ G)
    q0 = G @ (eg - H.T @ np.linalg.solve(K, f))
    return K, f, Y, q0


class DuctModelChecks(unittest.TestCase):
    def setUp(self):
        self.H = np.array([[1., 1., 0.], [0., 0., 1.]])
        self.C = np.array([[1.], [-1.]])
        self.gg = np.array([.2, .3, .4])
        self.gc = np.array([.5])
        self.eg = np.array([2., -1., 3.])
        self.ec = np.array([50.])
        self.s = np.array([5., 100., -20.])

    def case(self, sky=False):
        J = np.array([[0.], [1.]]) if sky else np.zeros((2, 0))
        gs = np.array([.25]) if sky else np.zeros(0)
        es = np.array([-10.]) if sky else np.zeros(0)
        K, f, Y, q0 = network(self.H, self.gg, self.C, self.gc,
                              J, gs, self.eg, self.ec, es)
        pi = np.linalg.solve(K, self.H @ (self.gg * self.s) + f)
        qg = self.gg * (self.s - self.H.T @ pi + self.eg)
        qc = self.gc * (self.C.T @ pi + self.ec)
        qs = gs * (es - J.T @ pi)
        return Y, q0, qg, qc, qs, J

    def test_affine_response_matches_nodal_solve(self):
        Y, q0, qg, qc, qs, J = self.case()
        np.testing.assert_allclose(qg, q0 + Y @ self.s, atol=1e-12)
        np.testing.assert_allclose(self.C @ qc - self.H @ qg - J @ qs, 0,
                                   atol=1e-12)

    def test_closed_network_symmetry_psd_and_null_mode(self):
        Y, q0, *_ = self.case()
        np.testing.assert_allclose(Y, Y.T, atol=1e-12)
        self.assertGreaterEqual(np.linalg.eigvalsh(Y).min(), -1e-12)
        np.testing.assert_allclose(Y @ np.ones(3), 0, atol=1e-12)
        self.assertAlmostEqual(q0.sum(), 0, places=12)

    def test_sky_anchors_common_mode_and_balances_flow(self):
        Y, q0, qg, qc, qs, J = self.case(sky=True)
        self.assertGreater(np.linalg.eigvalsh(Y).min(), 0)
        np.testing.assert_allclose(qg, q0 + Y @ self.s, atol=1e-12)
        np.testing.assert_allclose(self.C @ qc - self.H @ qg - J @ qs, 0,
                                   atol=1e-12)
        self.assertAlmostEqual(qg.sum() + qs.sum(), 0, places=12)

    def test_single_passive_key(self):
        H = np.ones((1, 3))
        g = self.gg
        _, _, Y, _ = network(H, g, np.zeros((1, 0)), np.zeros(0),
                             np.zeros((1, 0)), np.zeros(0), np.zeros(3),
                             np.zeros(0), np.zeros(0))
        np.testing.assert_allclose(Y, np.diag(g)-np.outer(g, g)/g.sum(),
                                   atol=1e-12)

    def test_units_and_closed_pressure_balance(self):
        rho, L, pref, pstd, V, dt = 1.2, 1., 100000., 101325., 5., .2
        # Closed two-cell atmospheric region; one port; source v;
        # use a nonzero residual so the sign is exercised.
        for a in (0.5, 2., 4.):
            h = a/2
            c = dt/(a*rho*L)
            alpha = rho*L/(dt**2*h*pref)
            fpq = pstd/(pref*V*a)
            A = np.array([[1., -1.], [-1., 1.]]) + alpha*np.eye(2)
            s0 = np.array([10., -20.])
            v = np.array([.001, -.0002])
            Q = .3
            rhs = v/(dt*a*h) + alpha*c*s0 - np.array([fpq*Q, 0])
            p = np.linalg.solve(A, rhs) + np.array([.001, -.003])
            r = rhs-A@p
            ds = (p/c-s0).sum()
            expected = pref*v.sum()-h*dt*pstd/V*Q-r.sum()/(alpha*c)
            self.assertAlmostEqual(ds, expected, places=7)
            self.assertAlmostEqual(fpq/(alpha*c)*V/pstd, h*dt, places=12)

    def test_full_lagged_iteration_error_map_duplicate_ports(self):
        A = np.array([[3., -1.], [-1., 3.]])
        S = np.array([[1., 1., 0.], [0., 0., 1.]])
        Y, F0, *_ = self.case()
        b = np.array([1., 2.])
        pstar = np.linalg.solve(A+S@Y@S.T, b-S@F0)
        fstar = F0+Y@S.T@pstar
        N = np.diag(1/np.diag(A))
        M = np.eye(2)-N@A
        w = .2
        T = np.block([[M, -N@S],
                      [w*Y@S.T@M, (1-w)*np.eye(3)-w*Y@S.T@N@S]])
        p = pstar+np.array([.1, -.5])
        f = fstar+np.array([.1, .2, .3])
        pn = M@p+N@(b-S@f)
        fn = (1-w)*f+w*(F0+Y@S.T@pn)
        np.testing.assert_allclose(np.r_[pn-pstar, fn-fstar],
                                   T@np.r_[p-pstar, f-fstar], atol=1e-12)

    def test_scalar_multiplier_and_enclosure_overshoot(self):
        for kappa in (0., 5.696066, 9., 10.):
            d, w = 2., .2
            y = kappa*d
            f = .7
            pnext = -f/d
            self.assertAlmostEqual(((1-w)*f+w*y*pnext)/f,
                                   1-w*(1+kappa))
            r = .3
            self.assertAlmostEqual((r-(d+y)*r/d)/r, -kappa)

    def test_exact_sequential_port_block_decreases_energy(self):
        A = np.array([[3., -1.], [-1., 3.]])
        S = np.array([[1., 1., 0.], [0., 0., 1.]])
        Y, F0, *_ = self.case()
        B = A+S@Y@S.T
        b = np.array([1., 2.])-S@F0
        p = np.array([3., -2.])
        energy = lambda x: .5*x@B@x-b@x
        r = b-B@p
        q = p.copy()
        q[0] += r[0]/B[0, 0]
        self.assertLess(energy(q), energy(p))
        self.assertAlmostEqual((b-B@q)[0], 0, places=12)

    def test_uniform_junction_mixing(self):
        hold = 1e-6
        # Node 0 receives 2 units from outside and 1 from node 1.
        # Node 1 receives 3 from node 0; uniform input 21.
        K = np.array([[3+hold, -1.], [-3., 3+hold]])
        b = np.array([2*21+hold*21, hold*21])
        np.testing.assert_allclose(np.linalg.solve(K, b), [21., 21.],
                                   atol=1e-10)
        # Zero flow preserves representative value.
        self.assertAlmostEqual((hold*17)/hold, 17.)


if __name__ == "__main__":
    unittest.main(verbosity=2)
