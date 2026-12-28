"""Positive selection within upstream evidence. Suffix matching is opt-in."""
import re

# Only these regional sites may match subdomains, with a v2fly domain rule.
REGIONAL = set("""
apple.com.cn apple.cn icloud.com.cn beatsbydre.com.cn microsoftstore.com.cn
office365.cn bing.com.cn amazon.cn amazon.com.cn ebay.cn ebay.com.cn
acer.com.cn amd.com.cn asus.com.cn canon.com.cn canon.cn cisco.com.cn dell.com.cn
delltechnologies.com.cn geforce.cn gigabyte.cn hpstore.cn intel.cn jetbrains.com.cn
kaspersky.com.cn nvidia.cn qnap.com.cn samsung.com.cn sony.com.cn tesla.cn
adidas.cn adidas.com.cn bmw.com.cn bridgestone.com.cn duolingo.cn familymart.com.cn
gucci.cn hm.com.cn ikea.cn kindle.cn linkedin.cn louisvuitton.cn mcdonalds.com.cn
muji.com.cn nike.com.cn nintendoswitch.com.cn starbucks.com.cn volvo.cn
dota2.com.cn csgo.com.cn digicert.cn globalsign.cn
""".split())

ACCELERATED = set("""
ccmdls.adobe.com dcn01.ps4.update.playstation.net dcn01.ps5.update.playstation.net
gs2.ww.prod.dl.playstation.net gst.prod.dl.playstation.net sgst.prod.dl.playstation.net
vulcan.dl.playstation.net support-cn.samsung.com www.redhat.com
""".split())

EXACT = set("""
apps.apple.com www.apple.com support.apple.com www.support.apple.com km.support.apple.com
communities.apple.com discussionschinese.apple.com store.apple.com maps.apple.com
gs-loc-cn.apple.com gs-loc.apple.com configuration.apple.com configuration.ls.apple.com
weather-data.apple.com weather-map.apple.com weather-map2.apple.com weatherkit.apple.com
devimages-cdn.apple.com devstreaming-cdn.apple.com static.gc.apple.com swcatalog.apple.com
certs.apple.com crl.apple.com ocsp.apple.com ocsp2.apple.com valid.apple.com
itunes.apple.com search.itunes.apple.com apptrailers.itunes.apple.com misc-assets.itunes.apple.com
downloaddispatch.itunes.apple.com js-cdn.music.apple.com
ctldl.windowsupdate.com storeedge.microsoft.com storeedgefd.dsx.mp.microsoft.com
developer.microsoft.com download.visualstudio.microsoft.com shell.cdn.office.net
statics.teams.cdn.office.net cn.windowssearch.com cn.bing.com cn.bing.net
cn.mm.bing.net bj1.api.bing.com ditu.live.com r.bing.com th.bing.com
cdn.jetbrains.com cn.eset.com drivers.amd.com platform.dell.com crl.kaspersky.com
crl.globalsign.net images-cn-8.ssl-images-amazon.com images-cn.ssl-images-amazon.com
client-update.queniuqe.com steamchina.com wmsjsteam.com steampowered.com.8686c.com
steamstatic.com.8686c.com gog.qtlglb.com shanghaidisneyresort.com
""".split())

PATTERNS = {
    'apple': r'([a-z0-9-]+\.mzstatic\.com|(?:amp-api(?:-search|-updates)?(?:-edge)?|api-edge)\.apps\.apple\.com|(?:publicassets|app-site-association|store\.storeimages)\.cdn-apple\.com|gspe?[0-9-]+(?:cn|ssl|cn-ssl|ssl-cn)?\.ls\.apple\.com)',
    'apple-dev': r'cdn(?:-cn)?[0-9]*\.apple-mapkit\.com',
    'microsoft': r'(?!\w*(?:test|uat|ppe)\.)[a-z0-9-]+\.downloads?\.prss\.microsoft\.com',
    'microsoft-dev': r'vscode\.download\.prss\.microsoft\.com',
    'kaspersky': r'(?:dnl-\d{2}\.geo|[ps]\d{2}\.upd)\.kaspersky\.com',
    'google-trust-services': r'(?:c|crls?|i|o|ocsp)\.pki\.goog',
}

OPTIONAL = set("""
fonts.googleapis.com fonts.gstatic.com fontfiles.googleapis.com dl.google.com dl.l.google.com
download.tensorflow.google.com download.mlcc.google.com redirector.c.play.google.com
music.apple.com play.music.apple.com podcasts.apple.com amp-api.music.apple.com
amp-api.podcasts.apple.com aod.itunes.apple.com aod-ssl.itunes.apple.com
mvod.itunes.apple.com streamingaudio.itunes.apple.com cn.widevine.com
""".split())

def classify(data, downloads):
    suffix = {h for h in REGIONAL & data.keys() if h.endswith('.cn') and
              any(s.endswith(':domain') for s in data[h])}
    hosts = downloads | ((EXACT | ACCELERATED) & data.keys())
    for host, refs in data.items():
        for group, pattern in PATTERNS.items():
            if any(s.startswith('v2/' + group + ':') for s in refs) and re.fullmatch(pattern, host):
                hosts.add(host)
    def covered(host):
        labels = host.split('.')
        return any('.'.join(labels[i:]) in suffix for i in range(len(labels)))
    suffix = {s for s in suffix if not any(s.endswith('.'+p) for p in suffix)}
    exact = {h for h in hosts if not covered(h)}
    optional = {h for h in OPTIONAL & data.keys() if h not in exact and not covered(h)}
    return exact, suffix, optional
