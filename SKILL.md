---
name: ai-price-compare
description: AI 订阅/成品号/代充商品聚合比价。聚合 AI价网、BiWu.Ai、水獭三家公开报价，按关键词、平台、分类、店铺、库存、价格区间筛选并按价格排序，输出带店铺、质保、库存与来源的比价结果。只做信息聚合，不卖货、不下单、不登录账号。由 Rose 的「AI聚合比价空间」沉淀而来。
---

# AI 聚合比价

把各卡网与代充聚合站的 AI 订阅、成品号、代充商品聚合到一起比价。只做信息聚合与比价：不卖货、不下单、不提供支付、不登录任何账号。「去购买」只跳转来源店铺页，绝不代下单。

## 数据来源

三家上游聚合站（均为公开报价聚合）：

| 来源 | 站点 | 许可/署名 |
|---|---|---|
| AI价网 | aiprice.club | CC BY 4.0，复用必须保留来源署名 |
| BiWu.Ai | biwu.ai | 标注来源与抓取时间 |
| 水獭 | shuita.xyz | 标注来源与抓取时间 |

原空间快照口径（2026-11-14）：AI价网 1,795 条、BiWu.Ai 5,579 条、水獭 767 条，合计 8,141 条、924 家店铺。已知缺口：水獭 4 个 SKU 因 403 未抓到（gpt_plus_short、gpt_otp、gpt_go、gpt_team_admin）；链动小铺、云猫寄售的报价来自 AI价网与水獭的聚合收录，非逐店直抓。补齐或变化时更新此声明。

抓取器：三家的具体数据入口（接口地址、分页、限流）不在原空间文件内，使用前须逐家实测其公开数据入口再写抓取代码；处理 403 类缺口并记录缺失 SKU。禁止用旧快照冒充新数据。

## 数据结构

规范化目标结构（与原空间 assets/data.json 一致）：

```json
{
  "meta": {
    "generated_at": "2026-11-14 09:10",
    "sources": [
      {"name": "AI价网", "url": "aiprice.club", "fetched_at": "2026-11-12 19:45", "count": 1795, "license": "CC BY 4.0"}
    ]
  },
  "items": [
    {
      "name": "商品名", "shop": "店铺名", "shop_url": "https://…",
      "platform": "售卖平台", "source": "数据来源", "category": "分类",
      "price": 14.0, "stock": 12,
      "delivery": "成品号/代充/卡密（可选）", "warranty": "质保（可选）"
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

## 标准品类层（增强）

三源分类是并集透传、近义重复多（如 GPT Plus / Plus 月付成品号 / ChatGPT Plus 正价代充）。跨源比同一商品时，在原始 category 之外加一层标准商品映射（ChatGPT Plus/Pro、Claude Pro/Max、Gemini Pro/Ultra、Cursor、Grok 等），保留原始 category 备查；用标准品类筛选时注明这是相对原空间的增强。

## 输出规则

- 每条结果给：商品名、价格、店铺（带 shop_url 链接）、平台、来源、分类、delivery、质保、库存（未公开须明示）。
- 报最低价时并列给出质保与库存差异，不只报裸价。
- 每次输出带数据更新时间（generated_at）与各来源抓取时间、条数；声明「价格与库存最终以原店铺页面为准」。
- AI价网数据保留 CC BY 4.0 署名。
- 数据年龄超过 24 小时先重新抓取再比价；抓取失败明确报错，并标注只能提供旧快照及其时间，不得把旧价表述为实时价。

## 官方订阅价模块

对应原空间「黑五订阅价」页：不硬编码价格。每次使用时现查各家官方定价/活动页（ElevenLabs、ChatGPT、Claude、Gemini 等），记录复查日期与来源链接，活动过期后降级为「已结束」表述，保留「以官方页面为准」注脚。

## 工具

`scripts/query.py` 实现上述比价规则：

```
python3 scripts/query.py data.json --keyword "chatgpt plus" --in-stock --sort asc --limit 20
python3 scripts/query.py data.json --category "Claude Pro" --max-price 200
python3 scripts/query.py data.json --platform 水獭 --shop 店铺全名
```

输出 JSON：含 meta（数据时间、分源条数）、total、items（前 N 条）。查无结果时 total=0 并给出当前筛选条件，方便放宽。
