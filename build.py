"""Build direct rules and a separate review inventory. Python 3.10+."""
import collections
import csv
import json
from pathlib import Path
import re
import sys
import urllib.request
import zipfile
from policy import ACCELERATED, classify

ROOT = Path(__file__).resolve().parent
REPOS = {'v2': 'v2fly/domain-list-community', 'fel': 'felixonmars/dnsmasq-china-list'}
LABEL = r'[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?'
HOST = re.compile(rf'{LABEL}(?:\.{LABEL})+')

def put(name, data):
    (ROOT / name).write_text(data, encoding='utf-8', newline='\n')

def lines(text):
    for line in text.splitlines():
        line = line.partition('#')[0].strip()
        if line:
            yield line

def source(key, rev):
    path = ROOT / '.cache' / (key + '-' + rev)
    path.parent.mkdir(exist_ok=True)
    if not path.exists() or rev == 'master':
        url = f'https://codeload.github.com/{REPOS[key]}/zip/{rev}'
        with urllib.request.urlopen(url, timeout=60) as response:
            path.write_bytes(response.read())
    z = zipfile.ZipFile(path)
    commit = z.comment.decode()
    if not re.fullmatch('[0-9a-f]{40}', commit) or rev not in ('master', commit):
        raise ValueError('Unexpected source revision')
    if rev == 'master':
        (path.parent / (key + '-' + commit)).write_bytes(path.read_bytes())
    return z

def select(data, tagged, approved):
    pilot = {h.lower().rstrip('.') for h in approved} & tagged
    downloads = pilot | {h for h, refs in data.items()
                         if 'v2/category-game-platforms-download:full' in refs}
    return pilot, downloads

def build(refresh):
    lock = ROOT / 'sources.json'
    revs = {} if refresh else json.loads(lock.read_text())
    archives = {k: source(k, revs.get(k, 'master')) for k in REPOS}
    data = collections.defaultdict(set)
    counts = collections.Counter()
    skipped = []
    tagged = set()
    for key, z in archives.items():
        prefix = z.namelist()[0]
        put('LICENSE.' + key, z.read(prefix + 'LICENSE').decode())
        if key == 'v2':
            for path in sorted(z.namelist()):
                if not path.startswith(prefix + 'data/'):
                    continue
                group = path.split('/')[-1]
                for row in lines(z.read(path).decode()):
                    token, *flags = row.split()
                    if '@cn' not in flags:
                        continue
                    kind, sep, name = token.partition(':')
                    kind, name = (kind, name) if sep else ('domain', token)
                    if kind not in ('full','domain') or not HOST.fullmatch(name.lower()):
                        skipped.append(group + ' ' + row)
                        continue
                    name = name.lower()
                    tagged.add(name)
                    data[name].add('v2/' + group + ':' + kind)
                    counts['v2/' + group] += 1
        else:
            for label in ('apple', 'google'):
                filename = label + '.china.conf'
                for row in lines(z.read(prefix + filename).decode()):
                    if not row.startswith('server=/'):
                        raise ValueError(row)
                    name = row.split('/')[1].lower()
                    if not HOST.fullmatch(name):
                        raise ValueError(row)
                    data[name].add('fel/' + filename)
                    counts['fel/' + filename] += 1
            filename = 'accelerated-domains.china.conf'
            accelerated = set(re.findall(r'^server=/([^/]+)/', z.read(prefix + filename).decode().lower(), re.M))
            if len(accelerated) < 50000:
                raise ValueError('Unexpected accelerated list shrinkage')
            for name in sorted(ACCELERATED & accelerated):
                data[name].add('fel/' + filename)
                counts['fel/' + filename] += 1
    pilot, downloads = select(data, tagged, lines((ROOT / 'pilot.txt').read_text(encoding='utf-8')))
    if len(tagged) < 800 or len(pilot) < 30 or any(
            counts['fel/' + k + '.china.conf'] < 50 for k in ('apple', 'google')):
        raise ValueError('Unexpected source shrinkage. Inspect upstream before publishing.')
    exact, suffix, optional = classify(data, downloads)
    if len(exact) < 150 or len(suffix) < 20:
        raise ValueError('Unexpected drop in direct rules')
    def status(name):
        if name in suffix:
            return 'suffix'
        if name in exact:
            return 'direct'
        if any(name.endswith('.' + s) for s in suffix):
            return 'covered'
        return 'optional' if name in optional else 'review'
    with (ROOT / 'review.csv').open('w', encoding='utf-8', newline='') as out:
        writer = csv.writer(out,lineterminator='\n')
        writer.writerow(['host','status','cn_suffix','sources'])
        for name in sorted(data):
            writer.writerow([name,status(name),
                             int(name.endswith('.cn')), '|'.join(sorted(data[name]))])
    put('GlobalDirect.list', ''.join('DOMAIN,' + h + '\n' for h in sorted(exact)) +
        ''.join('DOMAIN-SUFFIX,' + h + '\n' for h in sorted(suffix)))
    put('GlobalOptional.list', ''.join('DOMAIN,' + h + '\n' for h in sorted(optional)))
    print('Exact',len(exact),'suffix',len(suffix),'optional',len(optional),
          'non-cn direct',sum(not h.endswith('.cn') for h in exact))
    put('GlobalDownload.list', ''.join('DOMAIN,' + h + '\n' for h in sorted(downloads)))
    put('skipped.txt', '\n'.join(skipped) + '\n')
    put('counts.tsv', 'source\trows\n' + ''.join(f'{k}\t{v}\n' for k,v in counts.most_common()))
    put('sources.json', json.dumps({k:z.comment.decode() for k,z in archives.items()},indent=2)+'\n')
    print('pilot',len(pilot),'unique',len(data),'v2',len(tagged),'skipped',len(skipped),
          'non-.cn',sum(not h.endswith('.cn') for h in data),'sources',len(counts))

if __name__ == '__main__':
    build('--refresh' in sys.argv)
