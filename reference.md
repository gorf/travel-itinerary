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

## Trip.com 国际版 MCP（出境，可选）

> 配置见 [config/mcp-trip-com.example.json](./config/mcp-trip-com.example.json)。第三方维护，非携程官方「问道」API。

| 场景 | 工具 | 备注 |
|------|------|------|
| 海外酒店 | `search_overseas_hotel` | 自然语言，如「东京新宿附近酒店」 |
| 国际机票 | `search_international_flight` | 自然语言，如「上海到东京机票」 |
| 境外门票 | `search_attraction_tickets` | 自然语言，如「大阪环球影城门票」 |

出境行程优先 Trip.com MCP；国内段仍用 RollingGo / 12306 / 高德。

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

## 排程经验值

| 场景 | 经验值 |
|------|--------|
| 高铁两程衔接 | ≥ 50 分钟（含站内换乘） |
| 赶固定车次 | 最后景点 → 车站，预留「车程 + 1.5 小时」 |
| 大景区（清明上河园、只有河南类） | 4–5 小时起 |
| 寺庙/书院类 | 2–2.5 小时 |
| 包车一日（省内） | 400–600 元/天参考价 |
| 高温季户外 | ≥33°C 时 08:30 前进园，正午安排室内/午餐 |

## 周末与闭馆

- 少林、热门石窟等**窄动线景区**：周末团队客剧增，优先排工作日
- 大园区：周末可去但**开园即到**
- 博物馆：常规**周一闭馆**，行前以官方公告为准
- 沉浸式演出类（只有河南等）：提前官方小程序购票，进园先看当日节目表

## SVG 路线图（可选）

- 深色背景示意图：节点（城市/景点）+ 彩色分段路线（包车/高铁/打车/回程车次），附图例与日期标签
- 标注「示意图，非精确比例」，存 `attachments/`，文档内 `![[attachments/xxx.svg]]` 嵌入
