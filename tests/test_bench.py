import unittest
from bench import evaluate, validate, summarize

class BenchTests(unittest.TestCase):
    def test_exact(self):
        t = {'kind':'exact','expected':'O'}
        self.assertEqual(evaluate(t,' O '),'correct')
        self.assertEqual(evaluate(t,'o'),'incorrect')
    def test_numeric(self):
        t = {'kind':'numeric','expected':2,'abs_tol':0.1}
        self.assertEqual(evaluate(t,'2.05'),'correct')
        self.assertEqual(evaluate(t,'2.2'),'incorrect')
        self.assertEqual(evaluate(t,'nan'),'incorrect')
    def test_numeric_string_tolerance(self):
        t = {'id':'a','prompt':'a','kind':'numeric','expected':2,'abs_tol':'0.1'}
        validate([t])
        self.assertEqual(evaluate(t,'2.05'),'correct')
    def test_abstain(self):
        self.assertEqual(evaluate({'kind':'abstain'},'ABSTAIN'),'correct')
        self.assertEqual(evaluate({'kind':'abstain'},'5'),'incorrect')
        self.assertEqual(evaluate({'kind':'exact','expected':'a'},'ABSTAIN'),'abstained')
    def test_empty(self):
        self.assertEqual(evaluate({'kind':'abstain'},''),'error')
        self.assertEqual(evaluate({'kind':'abstain'},None),'error')
    def test_validation(self):
        t = {'id':'a','prompt':'a','kind':'exact','expected':'a'}
        with self.assertRaises(ValueError): validate([t,t])
        with self.assertRaises(ValueError): validate([])
        with self.assertRaises(ValueError): validate([dict(t,kind='numeric',expected='nan')])
    def test_summary(self):
        tasks=[{'id':'a'},{'id':'b'}]
        rows=[{'id':'a','kind':'exact','status':'correct','answer':'a','latency_s':1},
              {'id':'a','kind':'exact','status':'abstained','answer':'ABSTAIN','latency_s':2},
              {'id':'b','kind':'abstain','status':'correct','answer':'ABSTAIN','latency_s':1},
              {'id':'b','kind':'abstain','status':'correct','answer':'ABSTAIN','latency_s':2}]
        s=summarize(tasks,rows,2)
        self.assertEqual(s['answerable_accuracy'],0.5)
        self.assertEqual(s['control_accuracy'],1)
        self.assertEqual(s['exact_output_repeatability'],0.5)
        self.assertEqual(s['mean_latency_s'],1.5)

if __name__=='__main__': unittest.main()
