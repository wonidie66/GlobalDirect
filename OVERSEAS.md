# GlobalDirect 海外服务分表

[返回综合直连说明](README.md)


适合中国大陆网络的海外服务分流规则，供 Mihomo 等支持 classical 文本规则的客户端使用。依据社区标记的大陆接入点、国内 DNS 加速记录和具体业务用途筛选。**没有跨省、跨运营商的连续实测，不能保证每条规则在你的线路上都能稳定直连。**

## 订阅

| 文件 | 用途 | 首次扩展时的条数 |
|---|---|---:|
| [GlobalDirect.list](https://raw.githubusercontent.com/wonidie66/GlobalDirect/main/GlobalDirect.list) | 海外服务分表，包含下方下载表 | 312 |
| [GlobalDownload.list](https://raw.githubusercontent.com/wonidie66/GlobalDirect/main/GlobalDownload.list) | 只想让更新、驱动和游戏分发直连时选用 | 49 |
| [GlobalOptional.list](https://raw.githubusercontent.com/wonidie66/GlobalDirect/main/GlobalOptional.list) | 单独试用 Google 字体和部分下载、Apple 音乐和播客等 | 18 |

仅订阅海外服务时，主表和下载表二选一。主表包含 264 条精确主机规则，其中 259 条不以 .cn 结尾。另有 48 条中国区站点的后缀规则，包含其子域。数量会随每日更新变化，主机数不等于服务数，例如同一厂商的多个更新节点会分别列出。

## 仅订阅海外服务时的 Mihomo 配置

把以下片段合并到已有配置中。将 PROXY 换成现有代理策略组名。把这条规则放在强制代理、局域网和广告拦截规则之后，国内域名、国内 IP 和最终兜底之前。无需同时添加下载表。

~~~yaml
proxy-groups:
  - name: 海外服务直连
    type: select
    proxies: [DIRECT, PROXY]
rule-providers:
  global-direct:
    type: http
    behavior: classical
    format: text
    interval: 86400
    path: ./rules/GlobalDirect.list
    url: https://raw.githubusercontent.com/wonidie66/GlobalDirect/main/GlobalDirect.list
rules:
  - RULE-SET,global-direct,海外服务直连
~~~

选择 DIRECT 后连接失败不会自动切换。遇到异常可将策略组切到 PROXY，或在这条规则之前单独指定出问题的主机走代理。可选表建议另建策略组，初始使用代理。检查实际命中记录，未命中本表的连接仍可能被后续国内 IP 规则匹配。

## 覆盖范围

- Apple 的更新、商店资源、开发工具、地图、天气、支持和证书服务。
- 微软的 Windows、Office、Visual Studio、VS Code、Teams 静态资源，以及部分 Bing 中国区服务。
- Steam、Epic、暴雪、育碧、Xbox、PlayStation 的部分下载或更新节点。
- NVIDIA、AMD、JetBrains、Adobe、三星、卡巴斯基更新，以及部分证书服务和品牌中国区站点。
- 不整体放行苹果、微软、Google、GitHub、公共云或通用 CDN 主域。广告、支付、IP 查询和测速分类不会整批加入。Google 服务的可用性差异见 [felixonmars 的说明](https://github.com/felixonmars/dnsmasq-china-list)。

## 来源及筛选

1. [v2fly/domain-list-community](https://github.com/v2fly/domain-list-community/tree/master/data) 的显式 @cn 域名和精确主机，保留上游类型。正则和 include 记录在 [skipped.txt](skipped.txt)，不自动展开。
2. [felixonmars/dnsmasq-china-list](https://github.com/felixonmars/dnsmasq-china-list) 的 apple.china.conf、google.china.conf，以及 accelerated-domains.china.conf 中明确选定的主机。DNS 加速仅为候选依据。
3. [policy.py](policy.py) 限定服务和匹配方式。[pilot.txt](pilot.txt) 与上游 @cn 名单的交集加上游戏分发的 @cn 精确规则生成下载表。主表在此基础上扩展。后缀规则须同时进入区域站点白名单且有上游 domain 记录。按小写主机名合并来源，删除父后缀已覆盖的子项。
4. [review.csv](review.csv) 记录来源和状态，direct 为精确匹配，suffix 为后缀匹配，covered 为已被后缀覆盖，optional 为可选，review 为待审。此文件不可订阅。[counts.tsv](counts.tsv) 统计各来源筛选后、合并前的行数。
5. [Sukka](https://github.com/SukkaW/Surge) 和 [ACL4SSR](https://github.com/ACL4SSR/ACL4SSR) 仅供 compare.py 本地对照，不自动发布其内容。来源重叠不代表独立网络测试。

## 维护与验证

[GitHub Actions](https://github.com/wonidie66/GlobalDirect/actions/workflows/update.yml) 计划于每天北京时间 04:23 运行，也支持手动触发。main 分支脚本、精选名单或工作流变更会触发同步。抓取失败重试一次，数据大幅缩减或测试失败时不发布。只提交有变化的结果，包括 [源版本](sources.json)。授权文件见 LICENSE.v2、LICENSE.fel。

使用 Python 3.10+，运行 python build.py 按锁定版本重建，python build.py --refresh 获取最新数据，python -m unittest -v 检查规则。python compare.py 会单独生成 .cache/additional.csv。

实测时应分别记录省份、运营商、日期和时段、IPv4/IPv6、实际命中规则、业务完成情况和传输速度。对比同一任务的直连和代理表现。一次 DNS 解析成功或 HTTPS 握手成功不足以证明长期可用。
