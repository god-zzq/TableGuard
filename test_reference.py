import unittest
from queue_reference import reference
class ReferenceTest(unittest.TestCase):
    def test_count_ties(self):
        rows={i:{'box':{'prediction':3-i,'loss':x}} for i,x in enumerate([.1,.2,.2])}
        r=reference({'documents':rows},'box',2)
        self.assertEqual((r['queues'],r['at_least_as_good']),(3,3))
        self.assertAlmostEqual(r['model'],.6)
