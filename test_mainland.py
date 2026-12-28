import ipaddress
import unittest
from mainland import ALLOWED_TLD, ROOT, HOST, matches, reduce_rules, render


def load(name):
    body = (ROOT/name).read_text(encoding='ascii')
    exact, suffix = set(), set()
    for h in body.splitlines():
        if h.startswith('+.'):
            suffix.add(h[2:])
        else:
            exact.add(h)
    if body != render(*reduce_rules(exact, suffix)):
        raise AssertionError(name+' has duplicate or incorrectly sorted rules')
    return exact, suffix


class Mainland(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.direct = load('Direct.list')
        cls.proxy = load('ProxyExceptions.list')

    def route(self, host):
        for group, (exact, suffix) in [('exception',self.proxy),('direct',self.direct)]:
            if host in exact or matches(host,suffix):
                return group
        return 'fallback'

    def test_apps(self):
        apps = """
        mobilegw.alipay.com openapi.alipay.com render.alipay.com mapi.alipay.com
        mdn.alipayobjects.com gw.alipayobjects.com alipaydns.com antfin.com antgroup.com
        api.weixin.qq.com mp.weixin.qq.com res.wx.qq.com login.weixin.qq.com
        api.mch.weixin.qq.com api2.mch.weixin.qq.com pay.weixin.qq.com wx.tenpay.com
        wechatpay.cn weixin.com servicewechat.com mmbiz.qpic.cn wx.qlogo.cn
        wximg.qq.com wxcloudrun.com wxgateway.com wechat.com gtimg.com
        api.m.jd.com item.jd.com img10.360buyimg.com jdpay.com jdcdn.com jdcloud.com
        jdl.com jdlogistics.com jdwl.com meituan.com api.meituan.com i.waimai.meituan.com
        p0.meituan.net dianping.com dpfile.com sankuai.com mtyun.com maoyan.com
        unionpay.com 95516.com cmbchina.com icbc.com.cn bankcomm.com abchina.com
        boc.cn ccb.com pingan.com 12306.cn kyfw.12306.cn maps.amap.com xiaojukeji.com
        pinduoduo.com yangkeduo.com douyin.com douyinvod.com byteimg.com alipan.com
        deepseek.com kimi.com moonshot.cn doubao.com yuanbao.tencent.com tongyi.com
        qianwen.com xiaohongshu.com xhscdn.com bilibili.com hdslb.com bilivideo.com
        weibo.com sinaimg.cn 163.com netease.com kuaishou.com baidu.com bdstatic.com
        10010.com 189.cn 10086.cn cmpassport.com id6.me sf-express.com cainiao.com
        ele.me 58.com zhipin.com feishu.cn dingtalk.com ixigua.com amap.com douban.com
        doubanio.com zhihu.com zhimg.com mi.com huawei.com oppo.com vivo.com tmall.com
        www.taobao.com g.alicdn.com m.tb.cn aliyuncs.com myqcloud.com qcloud.com
        www.gov.cn zwfw.mps.gov.cn chinatax.gov.cn chsi.com.cn ncss.cn edu.cn
        """
        for host in apps.split():
            with self.subTest(host=host):
                self.assertEqual('direct',self.route(host))
        print('Domestic test cases:',len(apps.split()))

    def test_overseas(self):
        for host in ('wetv.qq.com intl.cloud.tencent.com oss-cn-hongkong.aliyuncs.com '
                     'aliexpress.com tiktok.com cloud.ap-singapore.myqcloud.com').split():
            self.assertEqual(self.route(host),'exception',host)
        for host in ('example.org example.top example.wang unknown.example.com '
                     'qq.com.example.org google.com www.youtube.com github.com '
                     'openai.com claude.ai copilot.microsoft.com netflix.com '
                     'steamcommunity.com fonts.googleapis.com music.apple.com').split():
            self.assertNotEqual(self.route(host),'direct',host)

    def test_optional_is_separate(self):
        for line in (ROOT/'GlobalOptional.list').read_text().splitlines():
            host = line.split(',')[1]
            self.assertNotEqual(self.route(host), 'direct', host)

    def test_valid_domains(self):
        for exact,suffix in [self.direct,self.proxy]:
            for name in exact | suffix:
                if not (name in ALLOWED_TLD or (HOST.fullmatch(name) and len(name)<=253)):
                    self.fail(name)
        self.assertTrue(ALLOWED_TLD <= self.direct[1])

    def test_networks(self):
        nets = [ipaddress.ip_network(h) for h in (ROOT/'ChinaIP.list').read_text().splitlines()]
        for v in [4,6]:
            family = [n for n in nets if n.version==v]
            self.assertEqual(family,list(ipaddress.collapse_addresses(family)))
        for addr, expected in [('223.5.5.5',True),('119.29.29.29',True),
                               ('2400:3200::1',True),('8.8.8.8',False),
                               ('2606:4700:4700::1111',False),('127.0.0.1',False)]:
            self.assertEqual(any(ipaddress.ip_address(addr) in n for n in nets),expected,addr)
