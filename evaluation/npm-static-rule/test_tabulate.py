import sys, os, tempfile, csv, unittest
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import tabulate_npm as T

def C(i, adv, pkg, status='eligible', reason=''):
    return {'case_id': i, 'advisory': adv, 'package': pkg, 'status': status, 'reason': reason}
def F(cid, side, file, in_diff, line=1):
    return {'case_id': cid, 'side': side, 'file': file, 'in_diff': str(in_diff), 'function': 'f', 'line': str(line), 'key': 'k', 'missing': 'req.headers.x'}

class Tests(unittest.TestCase):
    def setUp(self):
        self.cases = [C('a1|p|2', 'a1', 'p'), C('a2|q|2', 'a2', 'q'), C('a3|next|2', 'a3', 'next'),
                      C('a4|r|none', 'a4', 'r', 'ineligible', 'no fixed version')]
        self.flags = [F('a1|p|2', 'V', 'x.js', 1), F('a1|p|2', 'V', 'x.js', 1, 5), F('a1|p|2', 'F', 'x.js', 1),
                      F('a2|q|2', 'V', 'y.js', 1), F('a2|q|2', 'F', 'y.js', 1),
                      F('a3|next|2', 'V', 'z.js', 0)] + [F('a1|p|2', 'V', 'n%d.js' % i, 0) for i in range(3)]

    def test_hits(self):
        r = T.compute(self.cases, self.flags)
        self.assertEqual(r['eligible'], 3)
        self.assertTrue(r['hit']['a1|p|2']); self.assertTrue(r['hit']['a2|q|2']); self.assertFalse(r['hit']['a3|next|2'])
        self.assertTrue(r['strong']['a1|p|2'])      # 2 flags in V, 1 in F
        self.assertFalse(r['strong']['a2|q|2'])     # 1 in V, 1 in F
    def test_views(self):
        r = T.compute(self.cases, self.flags)
        allv, nn = r['views']
        self.assertEqual((allv['eligible_advisories'], allv['hit_advisories'], allv['strong_hit_advisories']), (3, 2, 1))
        self.assertEqual((nn['eligible_advisories'], nn['hit_advisories']), (2, 2))
    def test_noise_median(self):
        r = T.compute(self.cases, self.flags)
        self.assertEqual(r['pkg_noise'], {'p': 3, 'q': 0, 'next': 1})
        self.assertEqual(r['median_noise_per_package'], 1)
    def test_ineligible_not_counted(self):
        r = T.compute(self.cases, self.flags)
        self.assertEqual(r['cases'], 4)
    def test_right_place_and_bar(self):
        j = [{'case_id': 'a1|p|2', 'right_place': 'yes', 'reason': ''}, {'case_id': 'a2|q|2', 'right_place': 'no', 'reason': ''}]
        r = T.compute(self.cases, self.flags, j)
        self.assertEqual(r['views'][0]['right_place_advisories'], 1)
        self.assertIn('bar met: False', T.bar(r))
    def test_bar_pending(self):
        self.assertEqual(T.bar(T.compute(self.cases, self.flags)), 'pending judgements')
    def test_bar_met(self):
        cases = [C('c%d|p%d|2' % (i, i), 'c%d' % i, 'p%d' % (i % 4)) for i in range(8)]
        flags = []
        for c in cases:
            flags += [F(c['case_id'], 'V', 'a.js', 1), F(c['case_id'], 'V', 'a.js', 1, 9), F(c['case_id'], 'F', 'a.js', 1)]
        j = [{'case_id': c['case_id'], 'right_place': 'yes', 'reason': ''} for c in cases]
        self.assertIn('bar met: True', T.bar(T.compute(cases, flags, j)))
    def test_sample_deterministic_and_small(self):
        ids = {'a1|p|2', 'a3|next|2'}
        many = [F('a1|p|2', 'V', 'f%02d.js' % i, 0, i + 1) for i in range(50)]
        s1 = T.noise_sample(many, ids); s2 = T.noise_sample(many, ids)
        self.assertEqual(s1, s2); self.assertEqual(len(s1), 20)
        self.assertEqual(len(T.noise_sample(many[:5], ids)), 5)
    def test_sample_excludes_diff_and_F(self):
        ids = {'a1|p|2'}
        fl = [F('a1|p|2', 'V', 'a.js', 1), F('a1|p|2', 'F', 'a.js', 0), F('a1|p|2', 'V', 'b.js', 0)]
        s = T.noise_sample(fl, ids)
        self.assertEqual([x['file'] for x in s], ['b.js'])

if __name__ == '__main__':
    unittest.main()
