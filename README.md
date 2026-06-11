# travel-itinerary — 旅游线路规划 Skill

一个 Cursor Agent Skill：围绕用户的固定条件（已订车票、酒店、工作日程）规划国内旅游线路，输出可直接照着走的攻略文档。

提炼自两次实战：2026-04 无锡行程、2026-06 郑州周边行程（开封 · 少林 · 只有河南）。

## 文件结构

```
travel-itinerary/
├── SKILL.md                        # 主指令（触发条件 + 五步工作流）
├── reference.md                    # MCP 调用细节、排程经验值
├── templates/
│   └── itinerary-template.md       # 攻略文档模板
└── README.md                       # 本文件
```

## 工作流（SKILL.md 五步）

1. **收集固定条件** — 日期/同行人/已订交通/住宿/排除项，缺则问
2. **查实时数据** — 12306 MCP 查车次、高德 MCP 查距离与天气，禁止凭记忆写
3. **按原则排程** — 少搬家、不走回头路、窄景区避周末、赶车留余量
4. **输出攻略** — 按模板生成 markdown（固定条件 → 按日时间表 → 预订清单 → 高德链接），可选 SVG 路线图
5. **迭代修订** — 用户反馈后同步更新所有受影响章节，被否决方案直接删除

## 安装使用

把整个目录复制（或软链）到 Skill 目录即可被 Cursor 自动发现：

- **全局**：`C:\Users\<用户名>\.cursor\skills\travel-itinerary\`
- **单个库**：`<项目根>\.cursor\skills\travel-itinerary\`

之后在对话中说「做个旅游攻略」「规划 X 月 X 日的行程」等即可触发。

## 依赖

- **12306 MCP**（如 `12306-mcp`，`npx -y 12306-mcp`）— 查余票、时刻、经停站
- **高德地图 MCP**（amap-maps）— 天气、距离、坐标

两者缺一时 Skill 仍可工作，但对应数据需提醒用户自行核实。

## 维护说明

- 排程经验值（衔接时间、景区时长、包车价格）在 `reference.md`，随实战更新
- 模板章节增减改 `templates/itinerary-template.md`
- 触发词与工作流改 `SKILL.md`
