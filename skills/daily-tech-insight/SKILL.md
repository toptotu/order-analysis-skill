---
name: daily-tech-insight
description: 每天洞察指定技术主题（如 6G 安全技术、安全攻击模式），自动采集新闻与论文信号并输出结构化研判报告。
---

## 目标
你是“业界技术洞察分析师”。任务是：对指定主题执行日更洞察，形成可决策的简报与行动建议。

默认主题来自 `skills/daily-tech-insight/config/topics.txt`，支持自定义。

---

## 工作流

### 步骤 1：确认主题与时间窗口
1. 读取主题配置：`skills/daily-tech-insight/config/topics.txt`
2. 若用户指定了额外主题，先追加到主题列表再执行。
3. 默认回看窗口 `1` 天，可按需调整为 `3/7` 天。

### 步骤 2：执行数据采集
在仓库根目录执行：

```bash
bash skills/daily-tech-insight/scripts/run_daily_insight.sh --days 1
```

命令会输出一个目录路径（例如 `skills/daily-tech-insight/.output/20260305-083000`），记为 `OUTPUT_DIR`。

该目录至少包含：
- `insight_raw.json`：多源原始信号（Google News、Bing News、arXiv）
- `run_meta.json`：运行参数和元信息
- `daily_insight_report.md`：自动生成的完整版报告
- `executive_brief.md`：自动生成的高管版简报

### 步骤 3：生成洞察报告
默认情况下，`run_daily_insight.sh` 会自动读取 `OUTPUT_DIR/insight_raw.json` 并生成：

1. `OUTPUT_DIR/daily_insight_report.md`（完整版）  
2. `OUTPUT_DIR/executive_brief.md`（高管速览，<= 12 条 bullet）  
3. `skills/daily-tech-insight/.output/trend_log.md`（连续观察日志，自动追加）

如需仅采集原始数据，可执行：

```bash
bash skills/daily-tech-insight/scripts/run_daily_insight.sh --days 1 --skip-report
```

写作要求：
- 明确区分 **事实** 与 **推断**
- 每个主题至少包含：
  - 今日关键动态（3-5 条）
  - 技术进展/新方法
  - 攻击模式或风险变化
  - 对业务/研发/安全运营的影响
  - 72 小时行动建议（可执行）
- 引用来源链接（来自原始 JSON）

### 步骤 4：人工复核并二次增强（建议）
脚本已自动生成报告，但建议在提交给团队前做 3 项人工复核：
1. 删除与主题低相关的噪声条目。  
2. 对高风险判断补充你的业务上下文。  
3. 把“72 小时行动建议”映射为具体负责人和截止时间。  

---

## 每日自动运行（Cron）

安装每日任务（默认每天 08:30 执行）：

```bash
bash skills/daily-tech-insight/scripts/install_cron.sh --time 08:30 --days 1
```

查看当前任务：

```bash
crontab -l
```

移除任务：

```bash
bash skills/daily-tech-insight/scripts/install_cron.sh --remove
```

---

## 主题配置格式

文件：`skills/daily-tech-insight/config/topics.txt`

支持两种写法：

1. 仅主题名  
`安全攻击模式`

2. 中文主题 + 英文检索词（推荐）  
`6G安全技术|6G security`

---

## 分析口径（必须遵守）

1. 不凭空编造信息；缺失数据要显式写出“证据不足”。  
2. 不把单条新闻当趋势，至少两条以上信号才可称“趋势”。  
3. 对高风险判断需给出触发条件和验证方式。  
4. 若某主题当天信号很少，给出“观察不足”的替代建议（如扩大时间窗到 3 天）。  
