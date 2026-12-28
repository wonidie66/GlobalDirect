# GlobalDirect

为中国大陆网络整理境外厂商在境内有接入点、或值得尝试直连的服务。2026-12-28 首轮调研。尚无跨省、跨运营商或连续多日的实测结果。

## 每日自动更新

GitHub Actions 在北京时间每天 04:23（UTC 20:23）计划运行，实际启动时间可能延迟。也可以在 Actions → Update rules → Run workflow 手动触发。main 上的脚本、精选名单或工作流变更也会触发更新。

每次下载 v2fly 和 felixonmars 的最新快照，统一小写、按域名合并来源、排序去重，生成以下文件。抓取失败重试一次，主源大幅缩减或测试失败时不推送。有变化才提交，sources.json 记录源版本。Sukka 和 ACL4SSR 用于单独对照，不自动发布其内容。

- [GlobalDirect.list](GlobalDirect.list) 取 pilot.txt 与上游显式 @cn 名称的交集。上游去掉标记后对应条目自动退出。
- [GlobalDownload.list](GlobalDownload.list) 包含精选表，额外动态收录 v2fly 的 category-game-platforms-download 中带 @cn 的 full 精确规则。两张表选一张订阅即可。
- [review.csv](review.csv) 保留合并后的全部候选，pilot 仅表示进入精选表。review 状态的游戏下载主机仍可能出现在扩展表中。

下方数量均为首次构建快照，最新结果以仓库文件为准。

## 可以先试什么

[GlobalDirect.list](GlobalDirect.list) 仅含 42 个精确主机名。Apple 更新与应用下载 14 个，微软下载 11 个，NVIDIA 驱动 1 个，游戏下载 16 个。按用途人工挑选，26 个也出现在下表的对照文件中。适合先放进可切换的策略组，初始选代理，测试时切直连。未更改任何现有网络配置。

Mihomo 示例假定已有名为 PROXY 的策略组。将文件复制到 Mihomo 配置目录下的 rules 文件夹，把片段合并到已有同名字段。只在已有的分流配置中引用这条规则。

~~~yaml
proxy-groups:
  - name: 海外下载试用
    type: select
    proxies: [PROXY, DIRECT]
rule-providers:
  global-direct:
    type: file
    behavior: classical
    format: text
    path: ./rules/GlobalDirect.list
rules:
  - RULE-SET,global-direct,海外下载试用
~~~

优先处理强制代理、局域网和拦截规则，再匹配本表、国内域名、国内 IP，最后 MATCH,PROXY。若已有广泛的国内域名表或 CN IP 兜底，试用表没命中的请求仍可能直连。测试时核对日志中实际命中的规则。策略组选 DIRECT 后不会自动失败回退。域名规则依赖内核能看到请求主机名。

## 来源及去重结果

[review.csv](review.csv) 是审核清单，不能当作订阅。共 1,223 个主机名或后缀文本，其中 698 个不以 .cn 结尾，525 个以 .cn 结尾。后缀不能证明服务所在地。status 为 pilot 的已进入试用，其余均待审核。sources 保留来源文件和原始类型，full 为精确匹配，domain 包括子域。输出统一收窄成精确 DOMAIN。按小写文本去重，不把父域与子域算成同一条。

- [v2fly/domain-list-community](https://github.com/v2fly/domain-list-community/tree/master/data) 扫描所有文件显式标记 @cn 的行，共 1,242 行。去掉 7 个正则和 2 个 include 指令后有 1,233 行，来自 133 份文件，去重后为 1,221 个名称。未展开继承或引用，详见 [跳过记录](skipped.txt) 和 [各源行数](counts.tsv)。@cn 代表大陆接入点线索，包含测速、广告和共享服务。
- [felixonmars/dnsmasq-china-list](https://github.com/felixonmars/dnsmasq-china-list) 的 apple.china.conf 和 google.china.conf 各有 165 和 112 条有效记录。相对 v2fly 只新增 apps.apple.com 和 iadsdk.apple.com，均留待审核。上游特别提醒 Google 稳定性和 Apple 的运营商差异。通用 accelerated-domains.china.conf 依据 DNS 表现筛选，不能直接当作境外直连白名单。
- [DustinWin/domain-list-custom](https://github.com/DustinWin/domain-list-custom) 提供 microsoft-cn、apple-cn、google-cn、games-cn 等组合，来源与上面两家重叠。[Loyalsoldier](https://github.com/Loyalsoldier/v2ray-rules-dat) 和 [MetaCubeX](https://github.com/MetaCubeX/meta-rules-dat) 可用于国内基础分流或不同格式分发，避免重复计票。

## 对照文件

下表按主机名文本对照 1,223 个名称，忽略后缀覆盖关系。只统计 DOMAIN、DOMAIN-SUFFIX 和域名表，不合并其他类型。增量之间可重复，8 份合计新增 301 个唯一名称。对照内容仅在本地缓存，仓库不分发原表。

| 上游及文件 | 唯一名称 | 已有 | 新增 | 用途 |
|---|---:|---:|---:|---|
| [Sukka apple_cdn](https://github.com/SukkaLab/ruleset.skk.moe/blob/HEAD/Clash/domainset/apple_cdn.txt) |159|159|0|已覆盖|
| [Sukka apple_cn](https://github.com/SukkaLab/ruleset.skk.moe/blob/HEAD/Clash/non_ip/apple_cn.txt) |9|4|5|地图、地区服务与反馈分开审核|
| [Sukka microsoft_cdn](https://github.com/SukkaLab/ruleset.skk.moe/blob/HEAD/Clash/non_ip/microsoft_cdn.txt) |47|43|4|Office 静态资源优先实测|
| [ACL4SSR SteamCN](https://github.com/ACL4SSR/ACL4SSR/blob/master/Clash/Ruleset/SteamCN.list) |17|12|5|下载与社区分开|
| [ACL4SSR GameDownload](https://github.com/ACL4SSR/ACL4SSR/blob/master/Clash/Ruleset/GameDownload.list) |20|1|19|Epic、EA、Xbox、Ubisoft 等需测吞吐量|
| [ACL4SSR GoogleCN](https://github.com/ACL4SSR/ACL4SSR/blob/master/Clash/Ruleset/GoogleCN.list) |48|35|13|推送需验证长连接，暂缓|
| [ACL4SSR PublicDirectCDN](https://github.com/ACL4SSR/ACL4SSR/blob/master/Clash/Ruleset/PublicDirectCDN.list) |5|0|5|公共资源，归入国内基础名单评估|
| [ACL4SSR AccelerateDirectSites](https://github.com/ACL4SSR/ACL4SSR/blob/master/Clash/Ruleset/AccelerateDirectSites.list) |251|1|250|含大量国内服务，不计作海外覆盖|

另参考 [Sukka 分流源码](https://github.com/SukkaW/Surge/blob/master/Source/domainset/domestic_cdn_download.conf) 的更新、下载分类。其 direct.conf 还含局域网及进程规则，不能整表导入。本仓库保留两份实际合并源的授权文件 LICENSE.v2、LICENSE.fel。

## 后续验证

1. 优先测 Apple 系统更新、Windows Update、Office、Steam 和驱动下载。下一轮加入 res.cdn.office.net、res-1.cdn.office.net、res-2.cdn.office.net、res-h3.public.cdn.office.net、drivers.amd.com、cdn.jetbrains.com、dl.steam.ksyna.com。对照增量需人工核实归属及来源后再纳入维护范围。
2. 用实际大陆宽带和移动网络，在工作日及周末早晚分别记录运营商、省份、DNS、IPv4/IPv6、实际命中、响应时间、下载速度及业务是否完成。比较相同任务的直连和代理表现。单次 DNS 成功、HTTPS 握手或根路径 403 均不足以评估。
3. 只在目标线路上连续成功且表现可接受时转为日常直连。账号、支付、地区内容、AI、IP 查询、测速、广告和共享云平台保持单独策略。不要放行整个厂商主域。

## 重建与更新

使用 Python 3.10+ 标准库，在仓库目录运行。首次构建需联网下载 [锁定版本](sources.json)，缓存位于 .cache。

- python build.py 按锁定提交重建。修改 pilot.txt 可缩小试用范围。重复的名称自动合并。精选表不足 30 条、v2fly 不足 800 个名称或任一 felixonmars 分表不足 50 行时停止发布。
- python compare.py 拉取 8 份最新对照表，生成本地 .cache/additional.csv。对照结果随上游变化，不会改写试用规则。
- python build.py --refresh 拉取两个主源最新版本。手动运行后用 python -m unittest -v 检查合并结果。
