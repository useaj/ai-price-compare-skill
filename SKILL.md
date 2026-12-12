---
name: ai-price-compare
description: AI 订阅/成品号/代充商品聚合比价。聚合 AI价网、BiWu.Ai、水獭三家公开报价，按关键词、平台、分类、店铺、库存、价格区间筛选并按价格排序，输出带店铺、质保、库存与来源的比价结果。只做信息聚合，不卖货、不下单、不登录账号。由 Rose 的「AI聚合比价空间」沉淀而来。
---

# AI 聚合比价

把各卡网与代充聚合站的 AI 订阅、成品号、代充商品聚合到一起比价。只做信息聚合与比价：不卖货、不下单、不提供支付、不登录任何账号。「去购买」只跳转来源店铺页，绝不代下单。

## 数据来源与已实测入口（2026-12-12）

三家上游聚合站（均为公开报价聚合），入口已逐家实测：

| 来源 | 站点 | 已实测入口 | 许可/署名 |
|---|---|---|---|
| AI价网 | aiprice.club | GitHub `AIprice-club/aiprice` 每日数据：`data/kawang-lowest.json`（43 个标准商品有货最低价）、`data/official-price.json`（18 个官方套餐地区价）、`docs/kawang/<slug>.md`（每类有货最便宜 50 家：价格/交付/质保/库存/店铺链接） | CC BY 4.0，复用必须保留来源署名并附 https://aiprice.club/ 链接 |
| BiWu.Ai | biwu.ai | 官方 Price Radar 机器可读快照：先取 `https://biwu.ai/price-radar/latest.json` 得 `snapshot_url`，再取快照的 `products[].top_offers`（llms.txt 明示 agents 用它、不要爬 HTML 与内部 /api/） | BiWu public data terms，标注来源与抓取时间 |
| 水獭 | shuita.xyz | 官方 MCP 公开 JSON 切片：`/api/mcp/index.json`、`/api/mcp/shops.json`、`/api/mcp/sku/<sku>.json`，UA 用 `shuita-mcp/<版本> (+https://shuita.xyz)` | 标注来源与抓取时间 |

水獭已知缺口：机房/数据中心 IP 可能被 Cloudflare 拦截（2026-12-12 在 Muse VM 实测被拦）。被拦时如实记缺口，改用官方 MCP（`npx -y ai-price-mcp`，仓库 gm365/shuita-ai-price）或在住宅网络重试；禁止绕过人机验证。历史缺口：水獭 4 个 SKU 曾因 403 未抓到（gpt_plus_short、gpt_otp、gpt_go、gpt_team_admin），补齐或变化时更新声明。

抓取器：`scripts/fetch.py` 实现上述三入口并规范化为 data.json（见「工具」）。禁止用旧快照冒充新数据：数据年龄超过 24 小时先重新抓取；抓取失败明确报错并标注缺口，只能提供旧快照时必须写明其时间。

口径提醒（实测）：AI价网的最低价已过滤占位价与非标商品（日抛/临期/短质保单列）；BiWu 快照的 raw 最低价可能混入 ¥0.01 占位价与错分类条目，fetch.py 已给 ≤¥1 条目标 `placeholder_suspect`。报最低价时必须排除占位价并说明（见输出规则）。

## 数据结构

规范化目标结构（与原空间 assets/data.json 一致）：

```json
{
  "meta": {
    "generated_at": "2026-12-12 18:00",
    "sources": [
      {"name": "AI价网", "url": "aiprice.club", "fetched_at": "2026-12-12 18:00", "data_updated_at": "2026-12-12T00:26:23+08:00", "count": 335, "license": "CC BY 4.0"}
    ],
    "gaps": ["水獭: 入口不可达……"]
  },
  "items": [
    {
      "name": "商品名", "shop": "店铺名", "shop_url": "https://…",
      "platform": "售卖平台", "source": "数据来源", "category": "分类",
      "price": 14.0, "stock": 12,
      "delivery": "成品号/代充/卡密（可选）", "warranty": "质保（可选）",
      "placeholder_suspect": false
    }
  ]
}
```

- `stock` 未公开写 `null`，展示为「库存未公开」，不得写成 0 或有货。
- `delivery`、`warranty` 可选，无值不展示。
- 价格保留 2 位小数去尾零。

## 比价规则（原样移植自空间 filtered()）

1. **关键词**：转小写后按空白拆 token，全部 token 必须同时出现在搜索文本中（AND 子串匹配）。搜索文本 = `name + ' ' + shop + ' ' + category`（小写）。别名规则：`source='水獭'` 且 category 以 `Plus` 开头时，额外拼入 `chatgpt plus gpt plus`（水獭 Plus 类条目名中无 ChatGPT 字样），仅影响搜索不改数据。没有这条别名，搜 ChatGPT Plus 会漏掉水獭的 Plus 月付成品号/直充/年卡。
2. **平台筛选**：`item.platform === 所选 OR item.source === 所选`（售卖平台与数据来源混在一个维度匹配，与原空间一致）。
3. **分类筛选**：category 精确相等。
4. **店铺筛选**：shop 精确相等（原空间靠 datalist 选全名，敲半截不命中；如升级为模糊匹配，必须在输出中注明与原规则的差异）。
5. **只看有货**：`stock` 存在且 > 0 才保留；库存未公开的条目会被排除，输出时说明这一口径。
6. **价格区间**：`price < 最低价` 或 `price > 最高价` 排除，边界包含在内；空值不限制。
7. **排序**：默认保持 data.json 原始顺序（按分类分组）；`asc` 价格升序、`desc` 降序，无次级排序键。
8. **分页**：每页 100 条；对话输出默认取最低价前 10–20 条。

无去重、无同款聚合、无最低价高亮、无评分/销量/汇率——比价 = 筛选 + 价格排序后人工看结果。同一商品多店同标题相近价是上游分销形态，不要合并。

### 两项增强（相对原空间，必须注明）

1. **品牌别名**：category 含 GPT Plus / GPT Pro / Claude / Gemini / Grok / Cursor 时，搜索文本补对应品牌词（chatgpt、anthropic、克劳德、google、谷歌、xai 等），否则搜「chatgpt plus」会漏掉 AI价网的 GPT Plus 条目。
2. **占位价排除**：`--exclude-placeholders` 排除 `placeholder_suspect` 或 price≤1 的条目。报「最低价」时必须启用，并说明排除了几条；半成品/资格号/接码类低价条目与标准订阅不是同一商品，须按 delivery/spec 分开报，不得混作同一最低价。

## 标准品类层（增强）

三源分类是并集透传、近义重复多（如 GPT Plus / Plus 月付成品号 / ChatGPT Plus 正价代充）。跨源比同一商品时，在原始 category 之外加一层标准商品映射（ChatGPT Plus/Pro、Claude Pro/Max、Gemini Pro/Ultra、Cursor、Grok 等），保留原始 category 备查；用标准品类筛选时注明这是相对原空间的增强。

## 输出规则

- 每条结果给：商品名、价格、店铺（带 shop_url 链接）、平台、来源、分类、delivery、质保、库存（未公开须明示）。
- 报最低价时并列给出质保与库存差异，不只报裸价；同时给出交付方式拆分（如成品号/代充/卡密各自最低价）与官方订阅价对照，远低于中位价的低价要提醒先看商品说明与质保。
- 每次输出带数据更新时间（generated_at）与各来源抓取时间、条数、缺口清单；声明「价格与库存最终以原店铺页面为准」。
- AI价网数据保留 CC BY 4.0 署名。
- 数据年龄超过 24 小时先重新抓取再比价；抓取失败明确报错，并标注只能提供旧快照及其时间，不得把旧价表述为实时价。

## 官方订阅价模块

对应原空间「黑五订阅价」页：不硬编码价格。每次使用时现查各家官方定价/活动页（ElevenLabs、ChatGPT、Claude、Gemini 等），记录复查日期与来源链接，活动过期后降级为「已结束」表述，保留「以官方页面为准」注脚。AI价网 `official-price.json` 可作地区价对照（须署名）。

## 工具

先抓数据，再查询：

```
python3 scripts/fetch.py -o data.json
python3 scripts/query.py data.json --keyword "chatgpt plus" --in-stock --exclude-placeholders --sort asc --limit 20
python3 scripts/query.py data.json --category "Claude Pro" --max-price 200
python3 scripts/query.py data.json --platform 水獭 --shop 店铺全名
```

`fetch.py` 可选参数：`--aiprice-slugs gpt-plus,claude-pro,...`、`--shuita-skus gpt_plus_topup,...`、`--skip-biwu`、`--skip-shuita`。

query 输出 JSON：含 meta（数据时间、分源条数、缺口）、total、excluded_placeholders、filters、items（前 N 条）。查无结果时 total=0 并给出当前筛选条件，方便放宽。
