# Daily Tech Insight Skill (OpenClaw)

用于每天洞察指定技术主题（例如：`6G安全技术`、`安全攻击模式`）的可复用 Skill。

## 目录结构

```text
skills/daily-tech-insight/
├── SKILL.md
├── README.md
├── config/
│   └── topics.txt
└── scripts/
    ├── fetch_tech_insights.py
    ├── generate_insight_report.py
    ├── run_daily_insight.sh
    └── install_cron.sh
```

## 快速开始

### 1) 配置主题

编辑 `config/topics.txt`，每行一个主题：

```text
6G安全技术|6G security
安全攻击模式|cyber attack techniques threat intelligence
```

说明：
- `中文主题|英文检索词` 推荐用于提升英文信号源召回率（特别是 arXiv）。
- 也支持仅写主题，例如 `零信任架构`。

### 2) 手动执行一次日更（采集 + 自动报告）

在仓库根目录执行：

```bash
bash skills/daily-tech-insight/scripts/run_daily_insight.sh --days 1
```

命令会打印输出目录，例如：

```text
skills/daily-tech-insight/.output/20260305-083000
```

该目录下包含：
- `insight_raw.json`：多源原始数据（新闻+论文）
- `run_meta.json`：运行参数记录
- `daily_insight_report.md`：自动生成完整报告
- `executive_brief.md`：自动生成高管简报

并在 `skills/daily-tech-insight/.output/trend_log.md` 自动追加当天趋势记录。

如需只采集不出报告：

```bash
bash skills/daily-tech-insight/scripts/run_daily_insight.sh --days 1 --skip-report
```

### 3) 在 OpenClaw 中触发 Skill 深化分析

将 `skills/daily-tech-insight/SKILL.md` 作为 Skill 定义使用。  
脚本已产出基础报告，OpenClaw 可在此基础上继续做上下文增强（业务影响、优先级、执行计划）。

## 每日自动执行

安装每日 cron（默认每天 08:30）：

```bash
bash skills/daily-tech-insight/scripts/install_cron.sh --time 08:30 --days 1
```

查看当前 cron：

```bash
crontab -l
```

移除 cron：

```bash
bash skills/daily-tech-insight/scripts/install_cron.sh --remove
```

## 可调参数

`run_daily_insight.sh` 支持：

```bash
bash skills/daily-tech-insight/scripts/run_daily_insight.sh \
  --topics-file skills/daily-tech-insight/config/topics.txt \
  --output-root skills/daily-tech-insight/.output \
  --days 3 \
  --max-news 15 \
  --max-papers 8 \
  --skip-report
```

## 数据源

- Google News RSS
- Bing News RSS
- arXiv API

## 注意事项

- 该 Skill 默认依赖公网可访问数据源；在受限网络环境下可能部分源不可用。
- 单一来源异常不会导致整体失败，错误会记录到 `insight_raw.json -> results[].errors`。
- 这是“信号采集 + 自动成稿 + 人工复核/AI增强”流程，建议最终报告中继续区分“事实”和“推断”。
