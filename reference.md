# 参考：MCP 调用与排程细节

## 12306 MCP 调用约定

> 工具名以实际 MCP 服务器 schema 为准，调用前先读 tool descriptor。

| 步骤 | 工具 | 备注 |
|------|------|------|
| 1. 基准日期 | `get-current-date` | 「明天」「周五」等相对日期先换算成 `yyyy-MM-dd` |
| 2. 站码 | `get-station-code-of-citys`（参数 `citys`，多个用 `\|` 分隔） | 城市代表站 |
| | `get-station-code-by-names`（参数 `stationNames`） | 具体站名，如「宋城路」「郑州东」 |
| 3. 查票 | `get-tickets` | 必填 `date` / `fromStation` / `toStation`；`trainFilterFlags` 只接受 `[GDZTKOFS]`（**没有 C**，城际车会出现在不过滤或 G 过滤结果里）；用 `earliestStartTime` / `latestStartTime` 缩小时段；`sortFlag: startTime`、`limitedNum` 控制输出量 |
| 4. 经停站 | `get-train-route-stations` | 参数是 `trainCode` + `departDate`（注意不是 trainNo） |

### 写入文档时

- 车次、发到时刻、票价必须来自查询结果，标注查询日期
- 提醒用户在 12306 App 下单/改签；MCP 只查不买
- 改签规则提示：变更到站通常仅一次，多退少补

## 高德 MCP 调用约定

| 需求 | 工具 | 备注 |
|------|------|------|
| 天气 | `maps_weather`（参数 `city`） | 返回 4 天预报，足够覆盖短途行程 |
| 地点坐标 | `maps_geo`（`address` + `city`） | 景区、酒店、车站均可；同名地点会返回多条，按省市筛选 |
| 驾车时长 | `maps_direction_driving`（`origin` / `destination`，格式「经度,纬度」） | 返回 `distance`（米）/ `duration`（秒），换算成 km 和小时写入文档 |
| 步行 | `maps_direction_walking` | 酒店到夜市/商圈这类短距离 |

**限流**：连续调用易触发 `CUQPS_HAS_EXCEEDED_THE_LIMIT`，一批控制在 4 个以内，失败稍候重试。

## 飞常准 VariFlight MCP 调用约定（国内航班，首选）

> 配置模板见 [config/mcp-variflight.example.json](./config/mcp-variflight.example.json)。Key 在 [mcp.variflight.com](https://mcp.variflight.com) 注册获取。工具名以 MCP 面板 schema 为准，调用前先读 tool descriptor。

| 场景 | 工具（常见） | 备注 |
|------|-------------|------|
| 当前日期 | `getTodayDate` | 解析相对日期 |
| 按航班号查 | `searchFlightsByNumber` | 需航班号 + 出发日期 |
| 按起降机场查 | `searchFlightsByDepArr` | 出发/到达机场 IATA 码 + 日期 |
| 城市间最低价 | `getFlightPriceBycities` | 出发/到达城市 IATA 码 + 日期；含舱位、折扣、余票 |
| 中转方案 | `searchFlightTransfer` | 48 小时内中转选项 |
| 机场天气 | `getFutureWeatherByAirport` | 目的地机场预报 |
| 乘机舒适度 | `getFlightHappinessIndex` | 餐食、娱乐、准点等参考 |

### 写入文档时

- 航班号、时刻、票价必须来自当次 MCP 返回，标注查询日期与数据来源（飞常准）
- MCP 只查不买；提醒用户在航司 App / OTA 下单前再核对
- 国内短途高铁能覆盖的，仍优先 12306；飞常准用于确实需要飞机的航段或空铁联运比价

## RollingGo MCP 调用约定（国内机票 + 酒店，可选）

> **国内航班优先用飞常准**（见上一节）。RollingGo 需单独申请 Key，配置模板见 [config/mcp-rollinggo.example.json](./config/mcp-rollinggo.example.json)。工具名以 MCP 面板 schema 为准，调用前先读 tool descriptor。

| 场景 | Server | 工具 | 备注 |
|------|--------|------|------|
| 查机场/城市 | `RollingGo-Flight` | `searchAirports` | `keyword` 优先英文城市名、英文机场名或 IATA 三字码（如 `Hangzhou`、`HGH`）；中文可作备选 |
| 查航班 | `RollingGo-Flight` | `searchFlights` | 需先有出发/到达机场信息；按日期、舱位、人数查候选航班与价格 |
| 搜酒店 | `RollingGo-Hotel` | `searchHotels` | 自然语言或城市+入住日期；可配合 `getHotelSearchTags` 筛标签 |
| 酒店详情 | `RollingGo-Hotel` | `getHotelDetail` | 用户选定候选后再查，避免批量打详情 |

### 写入文档时

- 航班/酒店价格必须来自当次 MCP 返回，标注查询日期与数据来源（RollingGo）
- MCP 只查不买；提醒用户到航司 App / OTA 下单前再核对
- 国内短途高铁能覆盖的，仍优先 12306，不必为省小钱强推机票

## Trip.com 官方 MCP（trip-deals，只读搜索，可选）

> 携程集团（Trip.com Group）官方托管的远程 MCP，配置模板见 [config/mcp-trip-deals.example.json](./config/mcp-trip-deals.example.json)。官方仓库：[Trip-com-Group/trip-deals-plugin](https://github.com/Trip-com-Group/trip-deals-plugin)；官方 MCP Registry 名：`io.github.Trip-com-Group/trip-deals`。
>
> **与「携程商旅 MCP」区分**：商旅版（`openapi.ctripbiz.com`）面向企业客户/生态伙伴，需企业资质与订阅、含一键下单；本 skill 主链路用**免鉴权、只读**的 `trip-deals`，不代订、不付款。

| 项 | 值 |
|----|----|
| 端点 | `https://ext-agent-api.trip.com/mcp` |
| 传输 | Streamable HTTP（`"type": "http"`），**无需 API Key / 账号 / 本地进程** |
| 工具 | `search_hotels`、`search_flights`、`search_trains`、`search_car_rentals`；早期版本另有 `recommend_airport_transfers`——**以实际 `tools/list` 为准** |
| 性质 | 全部只读；返回 Trip.com 预订链接，最终价格与房态/余票在 Trip.com 页面确认 |

### ⚠️ 使用前必做：检查工具是否在线（2026-12 官方暂停）

2026-12-24 实测：`initialize` 可成功（`serverInfo: "Trip.com" v2`），但 `tools/list` 返回 `[]`。官方 `SKILL.md` 明确写明 **"Service status: temporarily suspended"**——Trip.com 正升级搜索工具、分批恢复，**未公布恢复日期**。

因此调用铁律：

1. **先看 `tools/list`**：为空或目标工具不存在时，如实告诉用户「Trip.com 官方搜索当前暂停」，**不调用、不重试、不要求用户重装或重配**。
2. **不得编造** Trip.com 的结果、价格、余票或预订链接；也不得把其他来源的数据冒充 Trip.com 结果。
3. **降级顺序**：国内火车 → 12306 MCP；国内航班 → 飞常准 MCP；酒店/门票/出境 → 高德 + WebSearch + 原有 `trip-com-mcp`（第三方包）；出发前仍以官方 App / OTA 核实为准。

### 参数口径（工具恢复后适用）

- **日期格式不统一**：酒店 `yyyyMMdd`（如 `20270110`）；航班/火车 `yyyy-MM-dd`；租车 `yyyy-MM-dd HH:mm`。
- `head` 必填：`search_hotels` 需 `currency` / `deviceType` / `userCountryCode` / `pos` / `locale`；`search_flights` 需 `locale` / `language` / `currency`；`search_trains`、`search_car_rentals` 需 `locale`（`language-REGION`，如 `zh-HK`、`en-US`，不支持 `zh-CN` 单标签）/ `currency`（如 `CNY`）。
- `search_hotels`：`destination.cityName` + 经纬度（实践中必填），`stay.checkIn` / `checkOut` / `roomCount`（固定 1）/ `adults`（1–8）；可选 `filters` / `sort` / `page`（`size` ≤ 20）。
- `search_flights`：`route.departureCity` / `arrivalCity` 用 **IATA 三字码**（默认城市码如 `BJS`/`SHA`，机场码需设 `departureType`/`arrivalType` 为 `AIRPORT`）；`dates.departureStart` / `departureEnd` 窗口 ≤ 7 天；`tripType` `OW`/`RT`；`cabin` `Y`/`W`/`C`/`F`；`passengers` 的 `adults`/`children`/`infants` **三个都要传**（无则 0）；`limit` 1–20。
- `search_trains`：地点用 `name`（站名或城市名，如 `Shanghai Hongqiao`）；`departureDate`；往返需**两次调用**——第一次 `tripType=return` + `returnDate` 列出去程，用户选定后原样重复并加 `leg=inbound` + `selectedOutbound`（从去程结果逐字复制 `departureDateTime`/`arrivalDateTime`/`trainNumbers`）。
- **限流与隐私**：服务端共享且限流，遇限流等待数秒后重试、勿并发多个搜索；**不要发送姓名、邮箱、电话等个人信息**，工具不需要。
- **只查不订**：逐个展示结果时保留原始 Trip.com 链接；酒店为参考价、航班为缓存票价、火车为最低票价，明确提示以 Trip.com 页面为准。

### 写入文档时

- 若 Trip.com 工具在线且实际调用成功，标注「数据来源：Trip.com 官方 MCP，查询于 YYYY-MM-DD」并附预订链接。
- 分工建议：国内火车仍以 12306 为准、国内航班以飞常准为准；Trip.com 用于酒店比价、接送机/租车、出境资源与交叉验证。

## Trip.com 国际版 MCP（第三方，历史配置）

> 配置见 [config/mcp-trip-com.example.json](./config/mcp-trip-com.example.json)。第三方维护（`ctrip-international-mcp`），非携程官方；官方 `trip-deals` 上线并恢复后优先使用官方版，本包保留作降级/出境门票补充。

| 场景 | 工具 | 备注 |
|------|------|------|
| 海外酒店 | `search_overseas_hotel` | 自然语言，如「东京新宿附近酒店」 |
| 国际机票 | `search_international_flight` | 自然语言，如「上海到东京机票」 |
| 境外门票 | `search_attraction_tickets` | 自然语言，如「大阪环球影城门票」 |

出境行程优先 Trip.com MCP；国内段仍用 RollingGo / 12306 / 高德。

## 钉钉 MCP 调用约定（日程硬约束 + 回写）

> 包：`dingtalk-mcp`。配置模板见 [config/mcp-dingtalk.example.json](./config/mcp-dingtalk.example.json)。官方说明：[安装并使用钉钉 MCP](https://open.dingtalk.com/document/ai-dev/second-level-node-1)。

### 推荐 ACTIVE_PROFILES

```
dingtalk-contacts,dingtalk-calendar
```

需要待办时再加 `dingtalk-tasks`。不要无脑 `ALL`（权限面过大）。

### 权限与发布（易踩坑）

| 权限点 | 用途 |
|--------|------|
| `qyapi_get_member` | 按 userid 读成员 |
| `qyapi_get_department_member` | 部门成员列表（搜人兜底） |
| `qyapi_get_department_list` | 子部门 |
| `qyapi_addresslist_search` | 通讯录搜索（范围须含出行人） |
| `Calendar.Event.Read` | 拉日程 |
| `Calendar.Event.Write` | 创建/改旅游块 |

- 权限资源范围选**全部员工**（或至少覆盖出行人），否则 search 常返回 0 条。
- **开通 ≠ 生效**：须在「版本管理与发布」**创建新版本并发布**。
- 报「当前版本不允许该操作」：不要对已 RELEASE/AUDIT 的旧版再点发布；应**新建版本号更大的版本**。纯 API 应用可先加占位网页能力再发版。

### 调用顺序

1. 用部门列表或管理员接口 / 搜索拿到出行人 `userid`、`unionId`（记入攻略固定条件）
2. `GET .../calendar/users/{unionId}/calendars/primary/events` 或 MCP `getCalendarView`（`timeMin`/`timeMax`）
3. 将会议/授课/**操盘**标为硬约束写入攻略「固定条件」
4. 定稿后创建事件：`calendarId=primary`，标题用约定前缀，**勿改**用户原有授课事件

### 标题前缀约定

| 前缀 | 用途 |
|------|------|
| `【行程】` | 旅游、交通、过关、逛馆 |
| `【聚餐】` | 请客/饭局（含东道主名） |
| `【操盘】` | 盘中留守（通常酒店） |
| `【交班】` | 他人顶班日（如「同事操盘」） |
| `【提醒】` | 签注核对、带证件等 |
| `【暂缓】` | 曾规划但本周不执行（如香港） |
| `【备注】` | 写在同行人日历上的知情块（本人无动作） |

### 双人/多人日历（必守 · 2026-11 实战）

**错误写法**：A 建一条事件，把 B 加为 `attendees` → B 侧 `organizer.self=false`，改期报「只有组织者能改」；有时还会把只属于 B 的块串到 A。

**正确写法**：

1. 为**每个出行人**各 `POST` 一条事件，`attendees` **只含本人** `unionId`
2. 改期前先 `GET` 列表，只 `PUT`/`DELETE` `organizer.self=true` 的事件
3. 若 B 仍挂着旧的参与者副本：等组织者删除同步，或在 B 侧自建覆盖并忽略旧副本
4. 回写后分别 `GET` 两人当日列表核对标题与时间

### REST 兜底（MCP 挂掉时）

```
POST https://api.dingtalk.com/v1.0/oauth2/accessToken
  body: { appKey, appSecret }  → accessToken

Header: x-acs-dingtalk-access-token: <token>

GET  /v1.0/calendar/users/{unionId}/calendars/primary/events?timeMin=&timeMax=&maxResults=
POST /v1.0/calendar/users/{unionId}/calendars/primary/events
PUT  /v1.0/calendar/users/{unionId}/calendars/primary/events/{eventId}
DELETE .../events/{eventId}?pushNotification=true
```

- PowerShell 写含中文的 body 时用 UTF-8 字节发送，避免乱码
- **Client Secret 只在本机环境/MCP 配置**，禁止写进游记 md 或 commit

### 写入文档时

- 标注「钉钉日历拉取/回写于 YYYY-MM-DD」
- 常用 `unionId` 可留在固定条件表，方便下次改期

## 港澳签注与口岸（粤港澳行程）

| 点 | 说明 |
|----|------|
| 证件 | 卡式往来港澳通行证 + **有效赴港/赴澳签注**（两地不通用） |
| 个人游停留 | 通常每次 **≤ 7 天**（以签注备注为准） |
| **一年一次** | 有效期内该地只允许入境 **1 次**；出关回内地后再进需要新次数 |
| 过夜 | 可以；但须**进关后连续留在当地**，勿「回珠海睡、次日再进」 |
| 珠海户籍 | 可申请赴澳「一周一行」（每自然周 1 次） |
| 横琴户籍/居住证 | 可申请赴澳「一签多行」 |
| 普通内地 | 澳门旅游签注多为 3 月一次 / 一年一次，**办不了**随意多次蹦 |
| 自查 | 「移民局12367」App/小程序 → 签注查询 |
| 口岸（示意） | 拱北约 06:00–次日 01:00；青茂/横琴常 24 小时——**行前用 WebSearch 再核** |
| 澳门交通 | 酒店免费「发财车」；关闸候车点可能搬迁，写出关后跟指示牌 |
| 支付 | 微信/支付宝/银联/信用卡覆盖广；备 **200–300** 澳门元或港币零钱即可 |

排程：操盘/授课日**不要**排过关；一年一次签注的澳门日应放在**交班空档**，一天玩透或进关后连续住。

## 操盘日与交班（工作穿插旅游）

| 规则 | 做法 |
|------|------|
| 盘中默认 | **09:00–15:00**（或用户指定）留酒店/固定工位，不排景点与过关 |
| 文档 | 固定条件表写清「谁哪天操盘 / 谁交班」 |
| 钉钉 | 操盘人写 `【操盘】`；空档日可写 `【交班】某某操盘` |
| 冲突 | 原定旅游日撞操盘 → **改到交班日**，同步挪钉钉事件日期 |
| 同行授课 | 一人上课、一人操盘：分列两栏，盘后/课后才会合 |

## 机票比价提示词库（机票航段专用）

> 来源：实战总结「8 个像专业人士一样订机票的提示」。**数据优先级**：飞常准 VariFlight MCP（国内）→ Trip.com MCP（出境）→ 不足时用 `WebSearch` 补促销码、退改细则。并用推理解释「为什么这个方案最优」，而不是只列清单。方括号 `[…]` 为占位符，用前替换成用户的真实条件。

### 1. 最优日期扫描仪

```
分析围绕[目标日期]前后[X天]内最经济的出发和返回日期。比较各组合，并用详细推理解释为什么这 3 个选项最好。
```

### 2. 隐藏航班搜索器

```
列出未来[X周]内从[出发地]到[目的地]的所有航班，包括廉价航空、区域航空和鲜为人知的中转。按「总实付价」（含税费与常见附加费）排序，而非基础票价。
```

### 3. 智能中转路线优化器

```
设计从[出发地]到[目的地]且总价低于[X]元的替代路线，允许 1 或 2 次中转。优先选择中转时间少于[X 小时]、且无高额过境/签证费用的机场。
```

### 4. 认证优惠和促销检测器

```
查找[航空公司]航班当前有效的促销代码、闪购和折扣。核验有效期与来源，排除已过期或无法验证的内容。
```

### 5. 额外费用分解和消除

```
分解此航班的所有额外费用：托运/手提行李、选座、优先登机等。基于当前票价规则，给出合法地避免或最小化每一项的策略。
```

### 6. 价格谈判电子邮件

```
撰写一封专业且有说服力的邮件，要求与竞争对手价格持平或申请折扣。提及忠诚度、当前定价政策，以及我找到的替代价格[附具体金额与链接]。
```

### 7. 灵活性和风险分析

```
分析这些候选航班的变更、取消和退款政策。判断哪一个在计划变更时财务风险最低，并标记任何相关的隐藏条款。
```

### 8. 隐藏目的地机票（hidden-city）策略

```
评估「隐藏目的地机票」能否降低从[出发地]到[目的地]的成本。解释真实风险、航空公司政策，以及在哪些具体情况下这种权衡才值得。
```

### 使用红线

- 票价、税费、行李费、改签规则一律来自当次搜索结果，并在文档中标注查询日期。
- hidden-city / 甩尾票属灰色策略，**必须先如实说明风险**（只能手提行李不能托运、连程回程票作废、账户可能被航司标记或处罚），再交由用户决定，不替用户拍板。
- 国内短途高铁能覆盖的，优先走 12306，不为省小钱强推机票。
- RollingGo / Trip.com 为第三方 MCP，下单前务必回官方 App 核对价格与退改规则。

## 上市公司股东会（当地当天，A 股）

> 投资者视角的行程附加信息：列出「行程所在地 + 当日」有哪些上市公司开股东会，便于现场旁听或研判。脚本：[scripts/shareholder_meetings.py](./scripts/shareholder_meetings.py)。

### 数据源与现实约束

| 点 | 说明 |
|----|------|
| 主源 | **巨潮资讯网（cninfo）**公告检索：`POST http://www.cninfo.com.cn/new/hisAnnouncement/query`（`category=category_gddh_szsh`，沪深 `column=szse`/`sse` 各查一遍）；PDF 前缀 `http://static.cninfo.com.cn/` |
| 字段现状 | 公告检索接口**返回字段里没有「召开地点/会议时间/股权登记日」**，只有代码、简称、标题、PDF 地址；这几项必须从 **PDF 正文**抠 |
| 抠正文 | 装 poppler 的 `pdftotext -layout`（Windows 用 winget `oschwartz10612.Poppler`）；通知公告写「召开日期时间：…」（也有「召开**的**日期时间：…」，两种都要匹配）「召开地点：…」；法律意见书写「现场会议于 YYYY年M月D日 HH:MM 在…召开」；股权登记日写「股权登记日：YYYY年M月D日」或上交所模板表格「A股 代码 简称 2026/12/14」 |
| **时序关键** | 通知公告**提前 15–20 天**发布，决议/法律意见书**会后 1–2 天**发布 → 查「某日某地的会」必须按目标日**向前回溯约 25 天 + 向后 3 天**检索，不能只查当天公告 |
| 城市预筛 | 脚本用**城市名作 `searchkey`** 检索（沪深各一遍），命中标题含该城市的股东会公告（公司名或律所名带地名），候选通常只剩个位数，避免全量拉数百份 PDF 被限流 |
| 城市筛选 | 下载候选 PDF 抠出正文地点后，再按**会议地点**含城市名精确匹配（不是公司注册地）；如「潮州三环」的会也可能在北京开 |
| 覆盖局限 | 城市名作 `searchkey` 依赖标题含该地名；若地点在目标城市但公告标题完全不含该城市名，会漏检 → 结果仅作线索，**以交易所/上市公司官方公告为准** |

### 运行脚本

```bash
python scripts/shareholder_meetings.py --city 潮州 --date 2026-12-05
python scripts/shareholder_meetings.py --city 石家庄 --date 2026-12-01 --lookback 30
python scripts/shareholder_meetings.py --city 济南 --date 2026-12-06 --json
```

- 依赖：Python 3 标准库（无需 requests）+ `pdftotext` 在 PATH。
- 输出：markdown 表格（代码/公司/时间/**股权登记日**/地点/公告 PDF 链接）或 `--json`；无结果时明确提示「未检索到」并附漏检说明。
- **股权登记日必须列明**（用户 2026-12-17 明确要求）：这是判断能否现场参会的关键日期，早于开会日常数天（如浩瀚深度 12/21 开会、登记日 12/14）。公告未写明时填「—」，不得臆测。
- **不得编造**：查不到就写「未检索到」，不能拿公司注册地当会议地点凑数。
- 脚本只查不改；现场参会通常需股权登记日在册股东或公司许可，写入文档时附此提示。
- 同一场会的多份公告（通知 + 会议资料/法律意见书）按「代码+日期+地点」去重，保留信息最全的一份（含登记日/时刻者优先）。

### 写入攻略文档

在当日行程小节后加一段（可选，仅当该日确实查到会）：

```markdown
**当地上市公司股东会（{城市} {日期}）**：{公司}（{代码}）{时间}，{地点}；**股权登记日 {YYYY-MM-DD}**（[公告]({PDF链接})）。
> 现场参会一般需为股权登记日在册股东或经公司许可（关键看股权登记日是否持股），行前请先联系公司确认；数据来自巨潮公告正文，查询于 {日期}。
```

## 排程经验值

| 场景 | 经验值 |
|------|--------|
| 高铁两程衔接 | ≥ 50 分钟（含站内换乘） |
| 赶固定车次 | 最后景点 → 车站，预留「车程 + 1.5 小时」 |
| 赶聚餐/卡点赴约 | 高德驾车时长 + **15–30 分钟**；大馆须**提前离馆**（勿卡闭馆/停入点才走） |
| 大型博物馆（上博东馆级） | 半天往往逛不完 → 允许「当日 + 次日续逛」，砍掉同日竞争景点 |
| 澳门一日（拱北进出） | 半岛世遗上午 + 路氹室内下午；雨天路氹为主 |
| 大景区（清明上河园、只有河南类） | 4–5 小时起 |
| 寺庙/书院类 | 2–2.5 小时 |
| 包车一日（省内） | 400–600 元/天参考价 |
| 高温季户外 | ≥33°C 时 08:30 前进园，正午安排室内/午餐 |
| 操盘日 | 盘中不外出；旅游放交班日或盘后短途 |

## 周末与闭馆

- 少林、热门石窟等**窄动线景区**：周末团队客剧增，优先排工作日
- 大园区：周末可去但**开园即到**
- 博物馆：多数**周一闭馆**；上博东馆等为**周二闭馆**，行前以官方公告为准
- 沉浸式演出类（只有河南等）：提前官方小程序购票，进园先看当日节目表
- 用户说「逛不完」：次日续逛优先于另开新馆

## SVG 路线图（可选）

- 深色背景示意图：节点（城市/景点）+ 彩色分段路线（包车/高铁/打车/回程车次），附图例与日期标签
- 标注「示意图，非精确比例」，存 `attachments/`，文档内 `![[attachments/xxx.svg]]` 嵌入
