# 技术支持问答自动提取系统

## 功能

每天自动从飞书技术支持群（CBC004、CBC006、CBC008）提取技术问答，构建客服知识库。

## 定时任务

**执行时间**: 每天 09:07（macOS launchd）

### 管理命令

```bash
# 查看任务状态
launchctl list | grep com.techqa.daily

# 手动触发一次（不等待定时）
launchctl kickstart -k gui/$(id -u)/com.techqa.daily

# 停止任务
launchctl unload ~/Library/LaunchAgents/com.techqa.daily.plist

# 重启任务
launchctl unload ~/Library/LaunchAgents/com.techqa.daily.plist
launchctl load ~/Library/LaunchAgents/com.techqa.daily.plist

# 卸载任务
launchctl unload ~/Library/LaunchAgents/com.techqa.daily.plist
rm ~/Library/LaunchAgents/com.techqa.daily.plist
```

### 查看日志

```bash
# 正常输出日志
tail -f ~/Projects/tech-qa-extraction/daily_extract.log

# 错误日志
tail -f ~/Projects/tech-qa-extraction/daily_extract_error.log
```

## 手动运行

```bash
cd ~/Projects/tech-qa-extraction
python3 daily_extract.py
```

## 输出文件

提取结果保存在 `~/客服知识库/` 目录：

- `daily_tech_questions_YYYYMMDD.json` - 每日提取的技术问题

## 配置

飞书 API 凭证配置在 `com.techqa.daily.plist` 的 EnvironmentVariables 中：
- FEISHU_APP_ID
- FEISHU_APP_SECRET

## 监控的群组

- CBC004: oc_8db7befe45b123b77b958680ed81dcea
- CBC006: oc_0166622dbb023561e492924a38920c15
- CBC008: oc_5cc2ded63967c47fd93ea22c1e3e5aeb

## 依赖

```bash
pip3 install lark-oapi
```

## 技术问题识别规则

**关键词**：客户反馈、客户投诉、故障、问题、损坏、破损、缺少、漏水、不能、无法、不工作、不加热、维修、解决、处理等

**排除词**：货柜入仓、货柜盘点、找货、配货异常、要求发、实际发、货件、迟发、取消

**SKU模式**：
- CBC004-1234、K004-5678 等
- BRME0341、BRME0562 等
- YMX018、SUB154 等
