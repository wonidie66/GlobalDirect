# GlobalDirect · 中国大陆直连白名单

适用于以中国大陆网络为主的 Mihomo / Clash Verge Rev 用户。国内支付、社交、电商、外卖、出行等优先直连，海外服务仅选取部分有大陆接入依据的主机。其他连接交给现有代理组。每天北京时间 04:23 计划更新。

## 使用方法

从 [mihomo.yaml](mihomo.yaml) 复制服务提供器和规则，分别合并到现有 rule-providers 与 rules 字段。将 PROXY 替换成当前配置的代理组名称。三个提供器的 proxy 字段仅用于通过现有代理下载和刷新 GitHub 规则，不会让命中直连表的应用走代理。若代理组依赖本规则才能启动，可将下载用的 proxy 改为已有的独立节点或可访问 GitHub 的 DIRECT。片段不含节点，不能单独作为完整配置使用。保留本地网络和必要的用户规则，删除重复的最终 MATCH。新规则应位于原有兜底规则之前。

| 按匹配顺序订阅 | behavior | format | 策略 |
|---|---|---|---|
| [ProxyExceptions.list](https://raw.githubusercontent.com/wonidie66/GlobalDirect/main/ProxyExceptions.list) | domain | text | 代理。先排除境外业务及国内主域下的海外子域 |
| [Direct.list](https://raw.githubusercontent.com/wonidie66/GlobalDirect/main/Direct.list) | domain | text | 直连。国内综合域名和精选海外主机 |
| [ChinaIP.list](https://raw.githubusercontent.com/wonidie66/GlobalDirect/main/ChinaIP.list) | ipcidr | text | 直连。大陆 IPv4 和 IPv6，默认 no-resolve |
| MATCH | | | 代理 |

**建议使用完整片段。** 单独使用 Direct.list 会让 wetv.qq.com 之类的海外子域被 qq.com 父域覆盖。域名表中 +. 表示域名及其下级域名，普通主机名仅精确匹配。主表已合并海外精选，不需要再添加旧版 [海外分表](OVERSEAS.md)。旧 GlobalDirect.list 是 classical 格式，替换成新主表时要同时调整 behavior。

no-resolve 使 IP 规则不主动为未命中的域名发起解析。应用直接连接 IP 或内核已知目标 IP 时仍可按网段匹配。若想让所有未命中域名再按解析出的 IP 判断，可在了解本机 DNS 配置后去掉该规则上的 no-resolve。IP 所在网段不能证明业务地区，特别是共享云服务和跨地区 CDN。

## 维护重点

- 支付与登录覆盖支付宝网关、微信支付、财付通、银联、银行及运营商号码认证。购物、餐饮和配送覆盖淘宝、京东、拼多多、美团、点评、饿了么、物流和图片 CDN。还包含地图出行、政务、教育、国内 AI、视频、音乐及云服务。
- [国内补充](domestic.txt) 中的重要根域即使上游发生变化也保留。[代理例外](exceptions.txt) 优先于国内父域。添加新条目时使用小写 ASCII 域名，每行一个，不写通配符。
- [域名测试](test_mainland.py) 每天检查支付、登录和资源主机是否命中预期策略，并检查例外、非预期后缀匹配、IP 范围及重复项。测试不访问用户账号、不发起支付，也不代表每个应用都已在各地实测。若异常，请根据客户端连接日志核实真实主机、IP 和命中的规则，再补充例外或直连。
- 为保守处理境外服务，综合表不合并 GlobalOptional.list，也不采用海外分表中仅由通用 DNS 加速记录选出的 9 个主机。国内通用加速表仍可能混入境外网站，无法保证覆盖全部业务或零误判。

## 数据与构建

[更新记录](https://github.com/wonidie66/GlobalDirect/actions/workflows/update.yml) 支持手动运行。构建失败、数量异常或回归测试失败时保留上一版。相同域名合并，已由父后缀覆盖的子项去重，IPv4 和 IPv6 分别折叠为等价的 CIDR 集合。

- [v2fly/domain-list-community](https://github.com/v2fly/domain-list-community) 的 cn、国内业务分类、运营商号码认证及企业列表。递归展开 include，处理 @cn 与 @!cn，跳过正则。国内父域下重叠的海外例外单独发布。见 [授权](LICENSE.v2)。
- [felixonmars/dnsmasq-china-list](https://github.com/felixonmars/dnsmasq-china-list) 的 accelerated-domains.china.conf 提供长尾补充。过滤宽泛顶级域、已识别的海外业务和共享全球平台。仅允许 cn、中国、中國、政务、公益五个整域后缀。见 [授权](LICENSE.fel)。
- [gaoyifan/china-operator-ip](https://github.com/gaoyifan/china-operator-ip/tree/ip-lists) 的 china.txt 和 china6.txt 使用 BGP 路由数据，不额外并入仅按注册地归类的地址。见 [MIT 授权](LICENSE.gaoyifan)。

Python 3.10+ 标准库即可运行。源版本文件 sources.json 仅记录域名源。IP 源使用当次下载结果，历史发布版本可在 Git 中查看。

~~~sh
python build.py --refresh
python mainland.py --refresh
python -m unittest -v
~~~

## 客户端直连下载 MRS

每日更新时用 Mihomo v1.19.29 编译并回读比对。三个文件按以下顺序引用，更新周期建议 86400 秒。替换下载源时保留文件名。校验值在 [SHA256SUMS](mrs/SHA256SUMS)。

| 文件 | behavior | 策略 |
| --- | --- | --- |
| [ProxyExceptions.mrs](mrs/ProxyExceptions.mrs) | domain | 节点选择 |
| [Direct.mrs](mrs/Direct.mrs) | domain | DIRECT |
| [ChinaIP.mrs](mrs/ChinaIP.mrs) | ipcidr | DIRECT，no-resolve |

例如 https://cdn.jsdelivr.net/gh/wonidie66/GlobalDirect@main/mrs/Direct.mrs 。请根据实际网络选择下载源，分支缓存可能滞后。配置中使用 type 为 http、format 为 mrs 的 rule-providers，下载走 DIRECT，最后用 MATCH 交给代理组。仅适用于支持 MRS 的客户端。
