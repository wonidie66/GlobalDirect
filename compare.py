"""Compare public upstream host names locally. No automatic rule promotion."""
import csv
from collections import defaultdict
from pathlib import Path
from urllib.request import urlopen
from build import ROOT, HOST, lines

SK = 'https://raw.githubusercontent.com/SukkaLab/ruleset.skk.moe/HEAD/Clash/'
ACL = 'https://raw.githubusercontent.com/ACL4SSR/ACL4SSR/master/Clash/Ruleset/'
urls = {p: SK+p+'.txt' for p in ['domainset/apple_cdn','non_ip/apple_cn','non_ip/microsoft_cdn']}
urls.update({p: ACL+p+'.list' for p in ['SteamCN','GameDownload','GoogleCN','PublicDirectCDN','AccelerateDirectSites']})

def compare():
    with (ROOT/'review.csv').open(encoding='utf-8') as f:
        base = {r['host'] for r in csv.DictReader(f)}
    extra = defaultdict(list)
    pilot = set(lines((ROOT/'pilot.txt').read_text(encoding='utf-8')))
    matches = set()
    print('file | unique | overlap | additional | pilot')
    for key, url in urls.items():
        with urlopen(url, timeout=30) as res:
            body = res.read().decode('utf-8-sig')
        names = set()
        for line in lines(body):
            if key.startswith('domainset/'):
                name = line.removeprefix('+.').lower()
            elif line.startswith(('DOMAIN,','DOMAIN-SUFFIX,')):
                name = line.split(',')[1].lower()
            else:
                continue
            if HOST.fullmatch(name):
                names.add(name)
        if not names:
            raise ValueError(key)
        for name in names - base:
            extra[name].append(key)
        matches.update(names & pilot)
        print(key,len(names),len(names & base),len(names - base),len(names & pilot))
    print('additional',len(extra),'pilot matches',len(matches))
    dest = ROOT/'.cache'
    dest.mkdir(exist_ok=True)
    with (dest/'additional.csv').open('w',encoding='utf-8',newline='') as f:
        w = csv.writer(f)
        w.writerow(['host','reference'])
        for name in sorted(extra):
            w.writerow([name,'|'.join(extra[name])])

if __name__ == '__main__':
    compare()
