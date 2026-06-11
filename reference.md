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
