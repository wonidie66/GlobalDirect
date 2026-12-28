"""Generate Mihomo domain and ipcidr text providers from positive evidence."""
import ipaddress
import json
import re
import sys
from urllib.request import urlopen
from build import ROOT, HOST, source, lines, put

ALLOWED_TLD = {'cn', 'xn--fiqs8s', 'xn--fiqz9s', 'xn--zfr164b', 'xn--55qw42g'}
# A generic TLD, foreign SaaS or a shared global CDN is not domestic evidence.
SKIP = set("""
com.tv com.fi co.uk com.hk com.tw com.au co.jp net.hk org.hk co.kr co.id
github.io githubusercontent.com github.com gitlab.com pages.dev workers.dev
amazonaws.com cloudfront.net azure.com azureedge.net windows.net cloudflare.com
cloudflare.net fastly.net akamaihd.net akamaized.net edgekey.net google.com
googleapis.com gstatic.com ytimg.com googlevideo.com youtube.com googleusercontent.com
microsoft.com windowsupdate.com office.net microsoftonline.com live.com bing.com
apple.com cdn-apple.com itunes.apple.com icloud.com mzstatic.com steamcontent.com
steampowered.com steamcommunity.com steamstatic.com facebook.com instagram.com
twitter.com x.com netflix.com t.me telegram.org discord.com paypal.com
doubleclick.net google-analytics.com adobe.com playstation.net redhat.com
kaspersky.com samsung.com jetbrains.com qualcomm.com nvidia.com amd.com
""".split())

def parents(host):
    parts = host.split('.')
    return ('.'.join(parts[i:]) for i in range(len(parts)))

def matches(host, suffix):
    return any(p in suffix for p in parents(host))

def reduce_rules(exact, suffix):
    suffix = {h for h in suffix if not any(p != h and p in suffix for p in parents(h))}
    return {h for h in exact if not matches(h, suffix)}, suffix

def render(exact, suffix):
    return ''.join(h+'\n' for h in sorted(exact)) + ''.join('+.'+h+'\n' for h in sorted(suffix))

def local(filename):
    result = set(lines((ROOT / filename).read_text(encoding='utf-8')))
    if not all(HOST.fullmatch(h) for h in result):
        raise ValueError(filename)
    return result

def collect(z):
    prefix = z.namelist()[0] + 'data/'
    seen = set()
    exact, suffix, excluded, excluded_full = set(), set(), set(), set()
    def walk(group, required=frozenset()):
        if (group,required) in seen:
            return
        seen.add((group,required))
        for row in lines(z.read(prefix+group).decode()):
            token,*attrs = row.lower().split()
            kind,sep,name = token.partition(':')
            if not sep:
                kind,name = 'domain',token
            if kind == 'include':
                if '@!cn' not in attrs:
                    if set(attrs) - {'@cn','@-!cn'}:
                        raise ValueError(row)
                    walk(name, required | (frozenset(attrs) - {'@-!cn'}))
                continue
            if kind not in ('domain','full') or not (HOST.fullmatch(name) or name in ALLOWED_TLD):
                continue
            if '@!cn' in attrs:
                (excluded_full if kind=='full' else excluded).add(name)
            elif required.issubset(attrs):
                (exact if kind=='full' else suffix).add(name)
    for group in ['cn','category-number-verification-cn','category-games-cn','category-ai-cn',
                  'category-bank-cn','category-logistics-cn','category-education-cn',
                  'alibaba','tencent','jd','meituan','bytedance']:
        walk(group)
    return exact, suffix, excluded, excluded_full

def overseas(z):
    # Negative evidence for DNS-acceleration entries, not an exported proxy list.
    visited, result = set(), set()
    def walk(group):
        if group in visited:
            return
        visited.add(group)
        for row in lines(z.read(z.namelist()[0]+'data/'+group).decode()):
            token, *attrs = row.lower().split()
            if '@cn' in attrs:
                continue
            if token.startswith('include:'):
                if '@!cn' not in attrs:
                    walk(token[8:])
            elif HOST.fullmatch(token):
                result.add(token)
    walk('geolocation-!cn')
    return result

def domains():
    revs = json.loads((ROOT/'sources.json').read_text())
    v2 = source('v2', revs['v2'])
    exact, suffix, foreign, foreign_full = collect(v2)
    z = source('fel', revs['fel'])
    body = z.read(z.namelist()[0]+'accelerated-domains.china.conf').decode()
    accel = set(re.findall(r'^server=/([^/]+)/', body.lower(), re.M))
    suffix.update(h for h in accel if HOST.fullmatch(h) and not re.fullmatch(r'[0-9.]+',h))
    suffix.update(local('domestic.txt') | ALLOWED_TLD)
    # DNS acceleration alone is insufficient for known overseas services.
    from policy import ACCELERATED, OPTIONAL
    foreign_full.update(OPTIONAL)
    forced = local('exceptions.txt')
    foreign.update(forced)
    deny = foreign | SKIP | overseas(v2)
    # Avoid broad overseas country domains and unrelated brand lookalikes.
    deny.update('hk mo tw jp sg us ru uk kr vn th my ph au de fr ca nz'.split())
    deny.update({'openai.wf','openai-hub.com','tiktoknewaccount.com'})
    deny.difference_update(local('domestic.txt') - foreign)
    suffix = {h for h in suffix if not matches(h,deny) and h not in foreign_full}
    exact = {h for h in exact if not matches(h,deny) and h not in foreign_full}
    # Merge only the curated overseas list, never review.csv or GlobalOptional.
    for row in lines((ROOT/'GlobalDirect.list').read_text()):
        kind,h = row.split(',')
        if h not in ACCELERATED and not matches(h,foreign) and h not in foreign_full:
            (exact if kind=='DOMAIN' else suffix).add(h)
    exact,suffix = reduce_rules(exact,suffix)
    # Exclusions specific to domestic parent domains must come first.
    special = forced | {h for h in foreign if matches(h,suffix)}
    special_full = {h for h in foreign_full if matches(h,suffix)}
    special_full,special = reduce_rules(special_full,special)
    if not 80000 < len(suffix) < 220000:
        raise ValueError('Unexpected domain count')
    put('Direct.list',render(exact,suffix))
    put('ProxyExceptions.list',render(special_full,special))
    print('Direct:',len(exact),'exact +',len(suffix),'suffixes. Exceptions:',len(special_full)+len(special))

def addresses(refresh):
    out = []
    for version,file,minimum,shortest in [(4,'china.txt',3000,8),(6,'china6.txt',700,16)]:
        path = ROOT/'.cache'/file
        if refresh or not path.exists():
            url = 'https://raw.githubusercontent.com/gaoyifan/china-operator-ip/ip-lists/'+file
            with urlopen(url,timeout=45) as res:
                path.write_bytes(res.read())
        nets = list(ipaddress.collapse_addresses(ipaddress.ip_network(s)
                    for s in lines(path.read_text(encoding='ascii'))))
        if len(nets)<minimum or any(n.version!=version or n.prefixlen<shortest or not n.is_global for n in nets):
            raise ValueError('Invalid route data: '+file)
        print('IPv'+str(version),len(nets))
        out.extend(str(n)+'\n' for n in nets)
    put('ChinaIP.list',''.join(out))

if __name__ == '__main__':
    domains()
    addresses('--refresh' in sys.argv)
