# travel-itinerary — 旅游线路规划 Skill

一个 Cursor Agent Skill：围绕用户的固定条件（已订车票、酒店、工作日程）规划国内旅游线路，输出可直接照着走的攻略文档。

提炼自两次实战：2026-04 无锡行程、2026-06 郑州周边行程（开封 · 少林 · 只有河南）。

## 缘起

经验有两种形态：留在脑子里的是消耗品，用一次忘一次；写成 SOP 交给系统执行的是资产，每用一次更准一次。这个项目就是把两次旅行踩出来的排程经验（衔接时间、避峰策略、赶车余量）资产化的结果——以后每次旅行自动复用，新踩的坑继续写回 `reference.md`。

详见公众号文章：[旅行结束后，我花了一小时，把这趟旅行变成了一份资产](https://github.com/gorf/travel-itinerary)（发布于「刘清聊投资品人生」，链接发布后回填）。

## 文件结构

```
travel-itinerary/
├── SKILL.md                        # 主指令（触发条件 + 五步工作流）
├── reference.md                    # MCP 调用细节、排程经验值
├── config/                         # MCP 配置模板（飞常准 / RollingGo / Trip.com）
│   ├── README.md
│   ├── mcp-variflight.example.json
│   ├── mcp-rollinggo.example.json
│   └── mcp-trip-com.example.json
├── templates/
│   └── itinerary-template.md       # 攻略文档模板
└── README.md                       # 本文件
```

## 工作流（SKILL.md 五步）

1. **收集固定条件** — 日期/同行人/已订交通/住宿/排除项，缺则问
2. **查实时数据** — 12306 MCP 查车次、高德 MCP 查距离与天气，禁止凭记忆写
   - **飞常准 VariFlight MCP**（推荐）— 国内航班票价、动态、中转、机场天气
   - **Trip.com 国际版 MCP**（出境可选）— 国际机票、海外酒店、境外门票
   - **机票航段比价与优化** — MCP 查价 + 网络搜索补促销/改签风险（8 个提示词模板见 `reference.md`）
3. **按原则排程** — 少搬家、不走回头路、窄景区避周末、赶车留余量
4. **输出攻略** — 按模板生成 markdown（固定条件 → 按日时间表 → 预订清单 → 高德链接），可选 SVG 路线图；含机票时加「机票比价」对比表，需订酒店时加「住宿候选」
5. **迭代修订** — 用户反馈后同步更新所有受影响章节，被否决方案直接删除

## 核心排程原则

| 原则 | 经验值 |
|------|--------|
| 赶车留余量 | 发车前 ≥ 2 小时离开最后一个景点；两程高铁衔接 ≥ 50 分钟 |
| 避开周末高峰 | 窄动线景区（少林类）排工作日；大园区周末则开园即到；博物馆默认周一闭馆 |
| 不过度安排 | 每天 1 个主轴景点 + 至多 1–2 个次级点 |
| 少搬家 | 能连住就连住，退房后动线不走回头路 |
| 数据必查 | 车次、时刻、票价、距离一律实时查询，禁止凭记忆写 |

完整经验值（景区时长、包车价格、高温季策略等）见 [reference.md](reference.md)。

## 安装使用

把整个目录复制（或软链）到 Skill 目录即可被 Cursor 自动发现：

- **全局**：`C:\Users\<用户名>\.cursor\skills\travel-itinerary\`
- **单个库**：`<项目根>\.cursor\skills\travel-itinerary\`

之后在对话中说「做个旅游攻略」「规划 X 月 X 日的行程」等即可触发。

## 依赖

- **12306 MCP**（如 `12306-mcp`，`npx -y 12306-mcp`）— 查余票、时刻、经停站
- **高德地图 MCP**（amap-maps）— 天气、距离、坐标
- **飞常准 VariFlight MCP**（推荐，[config/mcp-variflight.example.json](./config/mcp-variflight.example.json)）— 国内航班；Key 在 [mcp.variflight.com](https://mcp.variflight.com) 申请
- **RollingGo MCP**（可选，[config/mcp-rollinggo.example.json](./config/mcp-rollinggo.example.json)）— 国内机票/酒店备选
- **Trip.com 国际版 MCP**（出境可选，[config/mcp-trip-com.example.json](./config/mcp-trip-com.example.json)）— 国际机票、海外酒店、境外门票
- **网络搜索**（`WebSearch`，MCP 不足时补充）— 促销码、冷门中转、航司行李/改签规则

12306 / 高德 / 飞常准缺一时 Skill 仍可工作，但对应数据需提醒用户自行核实；飞常准未配置时，国内航班退化为 WebSearch。配置步骤见 [config/README.md](./config/README.md)。

## 更新日志

### 2026-07-10

- 新增**国内航班**能力：接入飞常准 VariFlight MCP（票价、动态、中转、机场天气）
- 新增**机票比价与优化**模块：8 个提示词模板（最优日期、中转、附加费、退改风险等）
- 新增 `config/` 目录：飞常准 / RollingGo / Trip.com 的 MCP 配置模板与安装说明
- 出境可选 Trip.com 国际版 MCP；MCP 不足时 WebSearch 补促销与退改细则

## 维护说明

- 排程经验值（衔接时间、景区时长、包车价格）在 `reference.md`，随实战更新
- 模板章节增减改 `templates/itinerary-template.md`
- 触发词与工作流改 `SKILL.md`

## 相关文章

| 日期 | 文章 | 渠道 |
|------|------|------|
| 2026-06-11 | 旅行结束后，我花了一小时，把这趟旅行变成了一份资产 | 公众号「刘清聊投资品人生」（待发布） |
