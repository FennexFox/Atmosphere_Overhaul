import hashlib
import io
import json
import unittest
import warnings
import zipfile

from inspect_b07_cadence import brackets, table, verify


class HistoricalCadenceTests(unittest.TestCase):
    def test_bracket(self):
        self.assertEqual(brackets([1, 10, 20, 30], 15), (1, 2))
        self.assertEqual(brackets([1, 10, 20, 30], 20), (2, 2))
        self.assertEqual(brackets([1, 10, 20, 30], 1), (0, 0))
        for t in (0, 31):
            with self.assertRaises(ValueError):
                brackets([1, 10, 20, 30], t)

    def make_archive(self, entries, manifest=None, duplicate=False):
        buffer = io.BytesIO()
        if manifest is None:
            manifest = [{'name': k, 'bytes': len(v), 'sha256': hashlib.sha256(v).hexdigest()}
                        for k, v in entries.items()]
        with zipfile.ZipFile(buffer, 'w') as z:
            for k, v in entries.items():
                z.writestr(k, v)
            if duplicate:
                with warnings.catch_warnings():
                    warnings.simplefilter('ignore', UserWarning)
                    z.writestr(next(iter(entries)), b'duplicate')
            z.writestr('manifest.json', json.dumps(manifest))
        return zipfile.ZipFile(buffer)

    def test_manifest(self):
        with self.make_archive({'x': b'abc'}) as z:
            self.assertEqual(verify(z), 1)
        for manifest in ([], [{'name': 'x', 'bytes': 3, 'sha256': '0'*64}]):
            with self.make_archive({'x': b'abc'}, manifest) as z, self.assertRaises(ValueError):
                verify(z)
        with self.make_archive({'x': b'abc'}, duplicate=True) as z, self.assertRaises(ValueError):
            verify(z)

    def rows(self):
        return ['cycle,gameTick,region,value'] + [f'{c},{c*2+1},{r},1.5' for c in range(41) for r in ('A', 'B')]

    def parse(self, rows, ticks=None):
        with self.make_archive({'x': ('\n'.join(rows)+'\n').encode()}) as z:
            return table(z, 'x', ('region', {'A', 'B'}), ('value',), ticks)

    def test_csv(self):
        rows, ticks = self.parse(self.rows())
        self.assertEqual(len(rows), 82)
        self.assertEqual(ticks, list(range(1, 82, 2)))
        self.assertEqual(rows[1, 'A']['value'], 1.5)
        self.parse(self.rows(), ticks)
        with self.assertRaises(ValueError):
            self.parse(self.rows(), list(range(41)))

    def test_scenario_identity(self):
        lines=['cycle,gameTick,scenario,roomSealed']+[f'{i},{i+1},R10,1' for i in range(41)]
        for scenario in ('R10','R12Jet'):
            changed=lines[:-1]+[lines[-1].replace('R10',scenario)]
            with self.make_archive({'x': ('\n'.join(changed)+'\n').encode()}) as z:
                if scenario=='R10': self.assertEqual(table(z,'x',None,('roomSealed',))[0][40,'scenario']['roomSealed'],1)
                else:
                    with self.assertRaisesRegex(ValueError,'scenario row identity'):table(z,'x',None,('roomSealed',))
    def test_invalid_csv(self):
        base = self.rows()
        for rows in (base[:-1], base + [base[-1]],
                     base[:2] + ['0,2,B,1.5'] + base[3:],
                     base[:1] + ['0,1,A,nan'] + base[2:],
                     base[:3] + ['1,1,A,1.5', '1,1,B,1.5'] + base[5:]):
            with self.subTest(rows=rows[:5]), self.assertRaises(ValueError):
                self.parse(rows)


if __name__ == '__main__':
    unittest.main()
