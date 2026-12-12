# AI 聚合比价 Skill（ai-price-compare）

让 AI 助手直接查 AI 订阅的渠道实时价格：聚合 **AI价网、BiWu.Ai、水獭** 三家公开报价，跨源比价，报最低价时带质保、库存与交付方式，不只报裸价。

只做信息聚合：不卖货、不下单、不登录账号。价格与库存最终以原店铺页面为准。

由 Rose 的「AI聚合比价空间」沉淀而来：比价规则原样移植自空间的 `filtered()`，数据入口已逐家实测（2026-12-12）。

## 安装

把本仓库放进你的 Agent 技能目录即可（SKILL.md 在仓库根目录）：

```bash
git clone https://github.com/useaj/ai-price-compare-skill.git
cp -r ai-price-compare-skill ~/.claude/skills/ai-price-compare   # Claude Code / 通用 Agent Skills 目录按你的工具调整
```

装好后直接问助手：「ChatGPT Plus 现在哪家最便宜」「Claude Pro 代充多少钱」，助手会先抓最新数据再比价。

## 用法

```bash
# 1. 抓三家最新数据（AI价网 GitHub 每日数据 + BiWu Price Radar 快照 + 水獭 MCP 切片）
python3 scripts/fetch.py -o data.json

# 2. 比价查询（报最低价时带 --exclude-placeholders 排除占位价）
python3 scripts/query.py data.json --keyword "chatgpt plus" --in-stock --exclude-placeholders --sort asc --limit 20
python3 scripts/query.py data.json --category "Claude Pro" --max-price 200
```

## 数据入口（已实测）

| 来源 | 入口 | 说明 |
|---|---|---|
| AI价网 aiprice.club | GitHub `AIprice-club/aiprice`：`data/kawang-lowest.json`、`data/official-price.json`、`docs/kawang/<slug>.md` | CC BY 4.0，须署名；每类有货最便宜 50 家含质保/库存 |
| BiWu.Ai biwu.ai | `https://biwu.ai/price-radar/latest.json` → 快照 `products[].top_offers` | 官方为 agents 提供的机器可读快照，不要爬 HTML |
| 水獭 shuita.xyz | `/api/mcp/index.json`、`/api/mcp/sku/<sku>.json` | 机房 IP 可能被 Cloudflare 拦；被拦时用官方 MCP `npx -y ai-price-mcp` |

## 为什么跨三家比

单源最低价容易被占位价和非标商品带偏：实测（2026-12-12）BiWu 快照里 ChatGPT Plus 的 raw 最低价是 ¥0.01 占位条目，其后是 ¥1–3 的半成品/资格号；AI价网过滤后的标准商品口径是成品号 ¥11.50（仅质保首登）、代充 ¥39、质保 28 天以上 ¥15.95，中位价约 ¥99，官方最便宜地区价约 ¥104。本 skill 把三家放在一起、按交付方式拆开报，并强制排除占位价，就是为了不被裸最低价误导。

## 输出口径

- 每条给商品名、价格、店铺链接、来源、分类、交付方式、质保、库存（未公开明示）
- 报最低价并列质保与库存差异，给交付方式拆分与官方价对照
- 每次带数据更新时间、分源条数与缺口清单
- AI价网数据保留 CC BY 4.0 署名

## 文件

- `SKILL.md`：技能说明（数据入口、比价规则、输出口径）
- `scripts/fetch.py`：三家抓取与规范化
- `scripts/query.py`：比价查询（原空间规则 + 品牌别名与占位价排除两项标注增强）
