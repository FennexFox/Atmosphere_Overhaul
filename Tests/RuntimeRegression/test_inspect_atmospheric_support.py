import copy
import unittest
from inspect_atmospheric_support import inspect

def fixture():
    def row(c,e,g,n,ng):
        r = [0]*20
        r[0],r[14],r[15],r[16],r[17] = c,e,g,n,ng
        return r
    s={'stage':'before','sweep':8,
       'isolated':[row(8,1,1,3,2),row(9,1,1,3,2),row(10,1,2,3,1)],
       'duct':[row(22,2,3,2,2),row(23,2,3,2,2)],
       'ports':[22,29],'groups':[{'cells':[22,23]}],
       'supportAudit':{'isolatedEnclosure':1,'ductEnclosure':2,'decisions':[
           {'enclosure':1,'reason':'eligible','cells':[8,9,10],'aggregates':[[8,9],[10]]},
           {'enclosure':2,'reason':'grille'}]}}
    return {'schema':'ao.frozen-pressure-coupled-restricted.v1','error':None,'enabled':False,
            'sweeps':8,'snapshots':[{'stage':'initial','sweep':0},s,
                {'stage':'after','sweep':8},{'stage':'final','sweep':8}]}

class SupportAuditTests(unittest.TestCase):
    def test_valid(self):
        self.assertEqual(inspect(fixture())[0]['isolatedCells'],3)
    def mutate(self,f):
        d=fixture(); f(d['snapshots'][1],d)
        with self.assertRaises((ValueError,KeyError,TypeError)): inspect(d)
    def test_missing(self):
        self.mutate(lambda s,d:s.pop('supportAudit'))
    def test_unexpected_stage(self):
        self.mutate(lambda s,d:d['snapshots'][2].update(supportAudit={}))
    def test_wrong_schedule(self):
        self.mutate(lambda s,d:s.update(sweep=7))
    def test_missing_decision(self):
        self.mutate(lambda s,d:s['supportAudit']['decisions'].pop())
    def test_wrong_reason(self):
        self.mutate(lambda s,d:s['supportAudit']['decisions'][1].update(reason='eligible'))
    def test_wrong_membership(self):
        self.mutate(lambda s,d:s['supportAudit']['decisions'][0].update(cells=[8,9,11]))
    def test_partial_aggregate(self):
        self.mutate(lambda s,d:s['supportAudit']['decisions'][0].update(aggregates=[[8],[10]]))
    def test_duplicate_aggregate(self):
        self.mutate(lambda s,d:s['supportAudit']['decisions'][0].update(aggregates=[[8,8],[10]]))
    def test_coupled_overlap(self):
        self.mutate(lambda s,d:s['groups'][0]['cells'].append(8))
    def test_port_overlap(self):
        self.mutate(lambda s,d:s['ports'].append(9))
    def test_unknown_reason(self):
        self.mutate(lambda s,d:s['supportAudit']['decisions'].append({'enclosure':3,'reason':'guess'}))
    def test_wrong_id(self):
        self.mutate(lambda s,d:s['supportAudit'].update(isolatedEnclosure=2))
    def test_partial_native_count(self):
        self.mutate(lambda s,d:s['isolated'][0].__setitem__(17,3))
    def test_bool_aggregate_cell(self):
        self.mutate(lambda s,d:s['supportAudit']['decisions'][0].update(aggregates=[[True,9],[10]]))
    def test_unstopped(self):
        self.mutate(lambda s,d:d.update(enabled=True))

if __name__=='__main__':
    unittest.main()
