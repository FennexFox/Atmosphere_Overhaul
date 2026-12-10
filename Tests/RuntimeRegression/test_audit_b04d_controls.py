import hashlib
import io
import unittest
import zipfile
from fractions import Fraction

from audit_b04d_controls import rational_response, verify_files


class AuditTests(unittest.TestCase):
    def test_symmetric_affine(self):
        skew, row_norm, margin = rational_response([[2., -1.], [-1., 2.]], [0.5, -0.25], [1., 2.], [3., 1.])
        self.assertEqual((skew, row_norm, margin), (0, 0, 1))

    def test_skew_gradient_term(self):
        skew, row_norm, margin = rational_response([[2., -1.], [-0.5, 2.]], [0.25, 0.5], [1., 2.], [3., 1.])
        self.assertEqual(skew, Fraction(5, 4))
        self.assertEqual(row_norm, Fraction(1, 4))
        self.assertEqual(margin, Fraction(5, 4))

    def test_invalid_shapes_and_nonfinite(self):
        for y, f, p, q in [([[1., 2.]], [0.], [0.], [1.]), ([[float('nan')]], [0.], [0.], [1.]), ([[1.]], [], [0.], [1.])]:
            with self.subTest(y=y, f=f), self.assertRaises(ValueError):
                rational_response(y, f, p, q)

    def test_manifest_integrity(self):
        data = io.BytesIO()
        with zipfile.ZipFile(data, 'w') as z:
            z.writestr('x', b'abc')
            z.writestr('manifest.json', b'{}')
        entry = dict(path='x', bytes=3, sha256=hashlib.sha256(b'abc').hexdigest())
        with zipfile.ZipFile(data) as z:
            self.assertEqual(verify_files(z, [entry]), 1)
            for entries in ([dict(entry, sha256='0'*64)], [], [entry, entry]):
                with self.assertRaises(ValueError):
                    verify_files(z, entries)


if __name__ == '__main__':
    unittest.main()
