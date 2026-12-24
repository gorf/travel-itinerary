# travel-itinerary — 旅游线路规划 Skill

一个 Cursor Agent Skill：围绕用户的固定条件（已订车票、酒店、工作日程）规划国内旅游线路，输出可直接照着走的攻略文档。

提炼自多次实战：2026-04 无锡、2026-06 郑州周边（开封 · 少林 · 只有河南）、**2026-11 上海·珠海·澳门**（授课/操盘穿插、双人钉钉分写、一年一次签注）。

## 缘起

经验有两种形态：留在脑子里的是消耗品，用一次忘一次；写成 SOP 交给系统执行的是资产，每用一次更准一次。这个项目就是把两次旅行踩出来的排程经验（衔接时间、避峰策略、赶车余量）资产化的结果——以后每次旅行自动复用，新踩的坑继续写回 `reference.md`。

详见公众号文章：[旅行结束后，我花了一小时，把这趟旅行变成了一份资产](https://github.com/gorf/travel-itinerary)（发布于「刘清聊投资品人生」，链接发布后回填）。

## 文件结构

```
travel-itinerary/
├── SKILL.md                        # 主指令（触发条件 + 第零步初始设置 + 五步工作流）
├── reference.md                    # MCP 调用细节、钉钉排障、排程经验值
├── config/                         # MCP 配置模板
│   ├── README.md
│   ├── mcp-variflight.example.json
│   ├── mcp-rollinggo.example.json
│   ├── mcp-trip-com.example.json
│   ├── mcp-trip-deals.example.json
│   └── mcp-dingtalk.example.json
├── templates/
│   └── itinerary-template.md       # 攻略文档模板
├── scripts/
│   └── shareholder_meetings.py     # 当地当天上市公司股东会查询（巨潮 PDF 抠正文）
└── README.md                       # 本文件
```

## 工作流（SKILL.md）

0. **初始设置**（首次或用户要求）— 检查 12306/高德/飞常准/钉钉 MCP 与 Skill 安装链接
1. **收集固定条件** — 日期/同行人/交通住宿/授课·操盘·交班/港澳签注/排除项
2. **查实时数据** — 12306、高德、飞常准、钉钉；可选查当地当天上市公司股东会；禁止凭记忆写
3. **按原则排程** — 少搬家、避峰、赶车/赶饭局余量、盘中与授课不排旅游、港澳一年一次不来回蹦
4. **输出攻略** — markdown；旅游/聚餐/操盘 **分人回写钉钉**
5. **迭代修订** — 文档与钉钉事件一并改期/删除，勿只改一边

## 核心排程原则

| 原则 | 经验值 |
|------|--------|
| 赶车/赶饭局留余量 | 发车前 ≥ 2 小时离景点；聚餐 = 高德车程 + 15–30 分钟；大馆须提前离馆 |
| 工作硬约束 | 授课/盘中（常 09:00–15:00）不排当事人旅游；冲突改到交班日 |
| 双人钉钉 | **各建各的事件**，勿只让一人组织、另一人仅参加 |
| 港澳一年一次 | 只进 1 次；禁止回内地再进；过夜须连续留境 |
| 避开周末高峰 | 窄动线景区排工作日；博物馆注意周一/周二闭馆差异 |
| 不过度安排 | 每天 1 主轴；大博物馆允许次日续逛 |
| 少搬家 / 数据必查 | 连住优先；车次时刻票价距离一律实时查 |

完整经验值（景区时长、包车价格、高温季策略等）见 [reference.md](reference.md)。

## 安装使用

**推荐**：本仓库为真源，Cursor 全局 Skill 用目录联接（避免两份拷贝不同步）：

```bat
:: 管理员 CMD（先删掉旧的拷贝目录）
rmdir /s /q "%USERPROFILE%\.cursor\skills\travel-itinerary"
mklink /J "%USERPROFILE%\.cursor\skills\travel-itinerary" "%USERPROFILE%\git\travel-itinerary"
```

- **全局**：`C:\Users\<用户名>\.cursor\skills\travel-itinerary\` → 指向本仓库  
- **单个库**：`<项目根>\.cursor\skills\travel-itinerary\`

之后说「做个旅游攻略」「初始化 travel-itinerary」「把行程写入钉钉」等即可触发。

## 依赖

- **12306 MCP** — 余票、时刻、经停站
- **高德地图 MCP** — 天气、距离、坐标
- **飞常准 VariFlight MCP**（推荐）— 国内航班
- **钉钉 dingtalk-mcp**（推荐）— 读/写日历，穿插工作日程；[config/mcp-dingtalk.example.json](./config/mcp-dingtalk.example.json)
- **Trip.com 官方 MCP `trip-deals`**（可选，只读，免鉴权）— [config/mcp-trip-deals.example.json](./config/mcp-trip-deals.example.json)；2026-12 官方搜索工具暂时暂停，接入后须先查 `tools/list` 再决定是否调用
- **RollingGo / Trip.com 第三方包**（可选）
- **网络搜索** — MCP 不足时补充
- **poppler `pdftotext`** — 股东会查询抠 PDF 正文用（winget `oschwartz10612.Poppler`）

配置步骤见 [config/README.md](./config/README.md)。

## 更新日志

### 2026-12-24

- 新增 **Trip.com 官方 MCP（`trip-deals`）** 支持：配置模板 `config/mcp-trip-deals.example.json`，SKILL.md / reference.md / config/README.md 同步接入
- 明确数据源分工与**在线检查铁律**：官方端点免鉴权只读，2026-12 起搜索工具暂时暂停（`tools/list` 为空），调用前须确认工具在线，否则降级 12306 / 飞常准 / 高德 / WebSearch、不得编造结果
- 区分官方 `trip-deals` 与需企业资质的「携程商旅 MCP」、以及历史第三方 `trip-com-mcp`

### 2026-12-03

- 新增**当地当天上市公司股东会**可选能力：`scripts/shareholder_meetings.py`（巨潮公告检索 + `pdftotext` 抠正文，按会议地点城市筛选），SKILL.md / reference.md / 文档模板同步接入
- 明确数据约束：公告检索接口无「地点/时间」字段，须回溯 25 天查通知公告并从 PDF 正文提取；查不到写「未检索到」，不编造

### 2026-11-21

- 新增**第零步初始设置**：MCP / 钉钉应用权限 / Skill 联接检查清单
- 新增**钉钉日历**：拉取硬约束、可选回写「【行程】」事件；配置模板 `mcp-dingtalk.example.json`
- 明确仓库真源与 `mklink /J` 安装方式，避免 `.cursor/skills` 与 `git/travel-itinerary` 双份漂移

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
