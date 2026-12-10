import unittest
from inspect_b07_timing import FIELDS, inspect_rows


def rows(detail=False, solver='CoupledRhsSor'):
    data=[]
    for i in range(1,41):
        spans=[1,2,3,10,2,2,3,1,1] if detail else [0]*8+[25]
        data.append([str(i),solver,'24','30','2','25','3',*map(str,spans),'4' if detail else '0','1' if detail else '0'])
    return data


class TimingTests(unittest.TestCase):
    def test_summary(self):
        out=inspect_rows(rows(False,'PackedSor'),'Summary','Legacy',1000)
        self.assertEqual(out['stageStats']['dispatch']['totalMs'],1000)
    def test_detail(self):
        out=inspect_rows(rows(True),'Detailed','RhsOnly',1000)
        self.assertEqual(out['stageStats']['epoch']['medianMs'],4)
        self.assertEqual(out['stageStats']['dispatch']['totalMs'],1000)
    def test_bad_order(self):
        data=rows();data[2][0]='2'
        with self.assertRaises(ValueError):inspect_rows(data,'Summary','RhsOnly',1000)
    def test_bad_partition(self):
        data=rows(True);data[0][FIELDS.index('record')]='9'
        with self.assertRaises(ValueError):inspect_rows(data,'Detailed','RhsOnly',1000)
    def test_nested(self):
        data=rows(True);data[0][FIELDS.index('epochAudit')]='5'
        with self.assertRaises(ValueError):inspect_rows(data,'Detailed','RhsOnly',1000)
    def test_missing(self):
        with self.assertRaises(ValueError):inspect_rows(rows()[:-1],'Summary','RhsOnly',1000)
    def test_wrong_path(self):
        with self.assertRaises(ValueError):inspect_rows(rows(),'Summary','Legacy',1000)
    def test_negative(self):
        data=rows(True);data[0][FIELDS.index('epoch')]='-1'
        with self.assertRaises(ValueError):inspect_rows(data,'Detailed','RhsOnly',1000)
    def test_summary_disallows_detail(self):
        with self.assertRaises(ValueError):inspect_rows(rows(True),'Summary','RhsOnly',1000)


class CoreTimingTests(unittest.TestCase):
    def fixture(self):
        from inspect_b07_timing import CORE_COUNTS
        return [[str(i),str(j),str(n),'0' if j else '2'] for i in range(1,41) for j,n in enumerate(CORE_COUNTS)]
    def test_core_partition(self):
        from inspect_b07_timing import inspect_core_rows
        result=inspect_core_rows(self.fixture(),rows(True))
        self.assertEqual(result[0]['adapterAndUnattributed'],4)
    def test_core_count(self):
        from inspect_b07_timing import inspect_core_rows
        data=self.fixture();data[0][2]='8'
        with self.assertRaises(ValueError):inspect_core_rows(data,rows(True))
    def test_core_overlap(self):
        from inspect_b07_timing import inspect_core_rows
        data=self.fixture();data[0][3]='7'
        with self.assertRaises(ValueError):inspect_core_rows(data,rows(True))
    def test_core_negative(self):
        from inspect_b07_timing import inspect_core_rows
        data=self.fixture();data[0][3]='-1'
        with self.assertRaises(ValueError):inspect_core_rows(data,rows(True))


class EvaluationTimingTests(unittest.TestCase):
    def fixture(self):
        return [[str(i),str(j),'83','1'] for i in range(1,41) for j in range(6)]
    def test_partition(self):
        from inspect_b07_timing import inspect_evaluation_rows
        result,calls=inspect_evaluation_rows(self.fixture(),rows(True),0)
        self.assertEqual(result[0]['evaluationTotal'],6)
        self.assertEqual(calls,[83]*40)
    def test_coarse_skip(self):
        from inspect_b07_timing import inspect_evaluation_rows
        data=self.fixture()
        for row in data[:6]: row[2]='84'
        inspect_evaluation_rows(data,rows(True),1)
        with self.assertRaises(ValueError):inspect_evaluation_rows(data,rows(True),0)
    def test_counts(self):
        from inspect_b07_timing import inspect_evaluation_rows
        data=self.fixture();data[0][2]='84'
        with self.assertRaises(ValueError):inspect_evaluation_rows(data,rows(True),0)
    def test_overlap(self):
        from inspect_b07_timing import inspect_evaluation_rows
        data=self.fixture();data[0][3]='2'
        with self.assertRaises(ValueError):inspect_evaluation_rows(data,rows(True),0)
    def test_negative(self):
        from inspect_b07_timing import inspect_evaluation_rows
        data=self.fixture();data[0][3]='-1'
        with self.assertRaises(ValueError):inspect_evaluation_rows(data,rows(True),0)
    def test_order(self):
        from inspect_b07_timing import inspect_evaluation_rows
        data=self.fixture();data[0][1]='1'
        with self.assertRaises(ValueError):inspect_evaluation_rows(data,rows(True),0)
