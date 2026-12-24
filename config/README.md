# MCP 配置模板

把下面片段合并进 Cursor 全局配置 `C:\Users\<用户名>\.cursor\mcp.json` 的 `mcpServers` 对象里，保存后**重启 Cursor** 生效。

## 飞常准 VariFlight（国内航班，推荐）

1. 到 [mcp.variflight.com](https://mcp.variflight.com) 注册并创建 API Key
2. 打开 `mcp-variflight.example.json`，把 `YOUR_VARIFLIGHT_API_KEY` 换成你的 Key
3. 将 server 条目粘贴进 `mcp.json`

安装方式：`npx -y @variflight-ai/variflight-mcp`（无需单独安装，Cursor 首次连接时会自动拉取）

## RollingGo（国内机票 + 酒店，可选）

### 先澄清一个容易踩的坑

- `https://mcp.rollinggo.cn` 是 **API 接口地址**（打开只会看到 nginx 欢迎页），**不能在这里申请 Key**。
- 申请 Key 请用下面任一入口（填邮箱等基本信息，通常 1–3 分钟发到邮箱）：
  - **主入口**：[https://rollinggo.store/apply](https://rollinggo.store/apply)
  - **备用入口**：[https://mcp.agentichotel.cn/apply](https://mcp.agentichotel.cn/apply)
- 官方文档：[https://rollinggo.store/docs/mcp-docs/quick-start](https://rollinggo.store/docs/mcp-docs/quick-start)
- Key 格式一般以 `mcp_` 开头；酒店和机票 **共用同一个 Key**。
- 没收到邮件请查垃圾箱；仍没有可发邮件 **contact@rollinggo.cn** 询问。

### 配置步骤

1. 在上方申请页提交信息，等邮件里的 API Key
2. 打开 `mcp-rollinggo.example.json`，把 `YOUR_ROLLINGGO_API_KEY` 换成你的 Key
3. 将两个 server 条目粘贴进 `mcp.json`

**接口地址（配置用，不是申请页）：**

| 服务 | URL |
|------|-----|
| 酒店 | `https://mcp.rollinggo.cn/mcp` |
| 机票 | `https://mcp.rollinggo.cn/mcp/flight` |

认证头：`Authorization: Bearer <你的Key>`

## Trip.com 官方 MCP（trip-deals：只读搜酒店 / 机票 / 火车 / 租车，可选）

1. 无需 Key、账号或本地服务，把 `mcp-trip-deals.example.json` 的条目合并进 `mcp.json` 即可：
   ```json
   "trip-deals": {
     "type": "http",
     "url": "https://ext-agent-api.trip.com/mcp"
   }
   ```
2. 重启客户端后先查 `tools/list`。**2026-12-24 实测官方暂停了搜索工具（返回空列表，官方无恢复日期）**——此时不要重装、不要重试，按 [../reference.md](../reference.md)「Trip.com 官方 MCP」降级到 12306 / 飞常准 / 高德 / WebSearch。

与**携程商旅 MCP**（`openapi.ctripbiz.com`，需企业资质与订阅、含下单）不同，本端点只读、返回 Trip.com 预订链接，不代订。

## Trip.com 国际版（第三方包：出境海外酒店 + 国际机票 + 境外门票，可选）

1. 安装：`pip install ctrip-international-mcp`（需 Python ≥ 3.10）
2. 确认命令行能运行 `ctrip-international-mcp`
3. 将 `mcp-trip-com.example.json` 中的条目粘贴进 `mcp.json`

若命令不在 PATH，可改为：

```json
"trip-com-mcp": {
  "command": "C:/Users/<用户名>/AppData/Local/Programs/Python/Python312/Scripts/ctrip-international-mcp.exe",
  "args": []
}
```

## 钉钉 dingtalk-mcp（日程读取 + 可选回写）

1. `npm i -g dingtalk-mcp@latest`
2. 在[钉钉开放平台](https://open-dev.dingtalk.com/)创建企业内部应用，复制 AppKey / AppSecret
3. 开通通讯录 + 日历相关权限（范围选全部员工），**创建新版本并发布**
4. 打开 `mcp-dingtalk.example.json`，填入凭证与本机 `dingtalk-mcp` 的 `dist/cli.js` 路径，合并进 `mcp.json`
5. 重启 Cursor，用「搜索某人」「查某人日历」验证

排障与权限表见上级 [reference.md](../reference.md)「钉钉 MCP」。

## 验证

重启 Cursor 后，在 MCP 面板应能看到 `variflight`、`dingtalk-mcp`（及可选的 RollingGo / Trip.com）。规划行程时：火车走 12306、地图走高德、国内机票优先飞常准、工作日程优先钉钉。

## 暂时拿不到 Key？

Skill 仍可工作：火车走 12306、地图走高德；国内航班未配置飞常准时退化为 WebSearch 查价；无钉钉时改由用户粘贴日程。文档里提醒「下单前请自行核实」。
