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
        self.assertEqual(pilot,{r['host'] for r in rows if r['status']=='pilot'})
        self.assertEqual(rules,sorted('DOMAIN,' + h for h in pilot))
        for host in pilot:
            self.assertTrue(HOST.fullmatch(host))
        self.assertFalse(pilot & {'apple.com','microsoft.com','github.com',
            'steamcommunity.com','copilot.microsoft.com','icloud.com',
            'google.com','openai.com','steamcontent.com','cloudfront.net'})


if __name__ == '__main__':
    unittest.main()
