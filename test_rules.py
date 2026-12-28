import csv
import unittest
from build import ROOT, HOST, lines, select


class Rules(unittest.TestCase):
    def test_merge(self):
        marker = 'v2/category-game-platforms-download:full'
        data = {'a.example': {marker, 'fel/apple.china.conf'}, 'b.example': {marker}}
        self.assertEqual(select(data, set(data), ['A.example.', 'a.example', 'gone.example']),
                         ({'a.example'}, {'a.example', 'b.example'}))

    def test_pilot(self):
        rules = (ROOT/'GlobalDirect.list').read_text().splitlines()
        with (ROOT/'review.csv').open(encoding='utf-8') as source:
            rows = list(csv.DictReader(source))
        self.assertEqual(len(rows), len({r['host'] for r in rows}))
        tagged = {r['host'] for r in rows if 'v2/' in r['sources']}
        pilot = {h.lower().rstrip('.') for h in lines((ROOT/'pilot.txt').read_text(encoding='utf-8'))} & tagged
        extra = {r['host'] for r in rows if 'v2/category-game-platforms-download:full' in r['sources']}
        self.assertTrue(extra)
        self.assertEqual((ROOT/'GlobalDownload.list').read_text().splitlines(),
                         sorted('DOMAIN,'+h for h in pilot | extra))
        self.assertTrue(pilot)
        exact = {r['host'] for r in rows if r['status']=='direct'}
        suffix = {r['host'] for r in rows if r['status']=='suffix'}
        optional = {r['host'] for r in rows if r['status']=='optional'}
        self.assertEqual(rules, sorted('DOMAIN,'+h for h in exact) +
                         sorted('DOMAIN-SUFFIX,'+h for h in suffix))
        self.assertEqual((ROOT/'GlobalOptional.list').read_text().splitlines(),
                         sorted('DOMAIN,'+h for h in optional))
        self.assertTrue(optional)
        self.assertTrue(all(s.endswith('.cn') and s.count('.')>=1 for s in suffix))
        self.assertTrue(all(HOST.fullmatch(h) for h in exact | suffix | optional))
        self.assertTrue((pilot | extra) <= exact | {r['host'] for r in rows if r['status']=='covered'})
        for host in exact | suffix | optional:
            self.assertFalse(any(host.endswith('.'+s) for s in suffix))
        for host in ['apple.com','microsoft.com','github.com','steamcommunity.com',
                     'copilot.microsoft.com','icloud.com','google.com','openai.com',
                     'steamcontent.com','cloudfront.net','doubleclick.net','iadsdk.apple.com',
                     'google-analytics.com','login.microsoftonline.com','cn','com.cn']:
            self.assertNotIn(host, exact | suffix)
            self.assertFalse(any(host.endswith('.'+s) for s in suffix))

    def test_suffix_scope(self):
        from policy import classify
        data = {'apple.com.cn':{'v2/apple:domain'}, 'apple.cn':{'v2/apple:full'}}
        self.assertEqual(classify(data, {'sub.apple.com.cn','exampleapple.com.cn'}),
                         ({'exampleapple.com.cn'}, {'apple.com.cn'}, set()))


if __name__ == '__main__':
    unittest.main()
