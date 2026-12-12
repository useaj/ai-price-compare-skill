#!/usr/bin/env python3
"""AI 聚合比价数据抓取：三家上游的官方公开入口，规范化为 data.json。

入口（2026-12-12 实测）：
- AI价网：GitHub 仓库 AIprice-club/aiprice 的每日数据（CC BY 4.0，须署名）
  data/kawang-lowest.json（43 个标准商品有货最低价）
  data/official-price.json（18 个官方套餐地区价）
  docs/kawang/<slug>.md（每类有货最便宜 50 家店铺表：价格/交付/质保/库存/店铺链接）
- BiWu.Ai：官方 Price Radar 机器可读快照（llms.txt 明示 agents 用它、不要爬 HTML）
  https://biwu.ai/price-radar/latest.json -> snapshot_url -> products[].top_offers
- 水獭：官方 MCP 的公开 JSON 切片 /api/mcp/index.json、/api/mcp/sku/<sku>.json
  本机 IP 被 Cloudflare 拦截时如实记缺口，不绕过；可用官方 MCP（npx -y ai-price-mcp）替代。

只做信息聚合：不登录、不下单。价格与库存最终以原店铺页面为准。
"""
import argparse, json, re, sys, urllib.request, urllib.error
from datetime import datetime, timezone, timedelta

CST = timezone(timedelta(hours=8))
UA = "ai-price-compare-skill/2.0 (+https://github.com/useaj/ai-price-compare-skill)"
SHUITA_UA = "shuita-mcp/1.5.0 (+https://shuita.xyz)"

AIPRICE_RAW = "https://raw.githubusercontent.com/AIprice-club/aiprice/main"
# AI价网 docs/kawang 文件名与标准商品名（与 kawang-lowest.json 的 url slug 对应）
AIPRICE_DOCS = {
    "gpt-plus": "GPT Plus", "gpt-pro-100": "GPT Pro 100", "gpt-pro-200": "GPT Pro 200",
    "gpt-pro-500": "GPT Pro 500", "gpt-go": "GPT Go", "gpt-team": "GPT Team",
    "claude-pro": "Claude Pro", "claude-max-5x": "Claude Max 5x", "claude-max-20x": "Claude Max 20x",
    "gemini-pro": "Gemini Pro", "gemini-plus": "Gemini Plus",
    "gemini-ultra-5x": "Gemini Ultra 5x", "gemini-ultra-20x": "Gemini Ultra 20x",
    "cursor": "Cursor", "grok-super": "Super Grok", "grok-premium": "Grok Premium",
    "phone-verification": "接码", "api-gateway": "中转站", "gmail": "Gmail",
}


def get(url, ua=UA, timeout=40):
    req = urllib.request.Request(url, headers={"user-agent": ua})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read().decode("utf-8", "replace")


def now_cst():
    return datetime.now(CST).strftime("%Y-%m-%d %H:%M")


def parse_price(s):
    m = re.search(r"[\d.]+", str(s).replace(",", ""))
    return float(m.group()) if m else None


def fetch_aiprice(slugs):
    items, gaps = [], []
    lowest = json.loads(get(f"{AIPRICE_RAW}/data/kawang-lowest.json"))
    updated = lowest.get("updated_at", "")
    for slug in slugs:
        doc_slug = slug
        try:
            md = get(f"{AIPRICE_RAW}/docs/kawang/{doc_slug}.md")
        except Exception as e:
            gaps.append(f"AI价网 {doc_slug}: {e}")
            continue
        cat = AIPRICE_DOCS.get(doc_slug, doc_slug)
        in_table = False
        for line in md.splitlines():
            if line.startswith("| 店铺 |"):
                in_table = True
                continue
            if in_table:
                if not line.startswith("|") or "---" in line:
                    if line.strip() == "":
                        continue
                    if not line.startswith("|"):
                        break
                    continue
                cells = [c.strip() for c in line.strip().strip("|").split("|")]
                if len(cells) < 7:
                    continue
                shop, name, price, delivery, warranty, stock, url = cells[:7]
                p = parse_price(price)
                if p is None:
                    continue
                st = int(stock) if stock.isdigit() else None
                items.append({
                    "name": name, "shop": shop, "shop_url": url,
                    "platform": "AI价网聚合", "source": "AI价网", "category": cat,
                    "price": p, "stock": st,
                    "delivery": delivery if delivery not in ("—", "-") else None,
                    "warranty": warranty if warranty not in ("—", "-") else None,
                })
    meta = {"name": "AI价网", "url": "aiprice.club", "fetched_at": now_cst(),
            "data_updated_at": updated, "count": len(items), "license": "CC BY 4.0"}
    return items, meta, gaps, lowest


def fetch_biwu():
    items, gaps = [], []
    latest = json.loads(get("https://biwu.ai/price-radar/latest.json"))
    snap = json.loads(get(latest["snapshot_url"]))
    for prod in snap.get("products", []):
        for off in prod.get("top_offers", []):
            p = off.get("price")
            if p is None:
                continue
            title = off.get("title", "")
            items.append({
                "name": title, "shop": off.get("source_store_name", ""),
                "shop_url": off.get("url", ""), "platform": prod.get("platform", ""),
                "source": "BiWu.Ai", "category": prod.get("name", ""),
                "price": float(p),
                "stock": off.get("stock_count") if off.get("status") == "in_stock" else 0,
                "delivery": None,
                "warranty": ("质保" in title and title[title.find("质保"):title.find("质保") + 8]) or None,
                "placeholder_suspect": float(p) <= 1.0,
            })
    meta = {"name": "BiWu.Ai", "url": "biwu.ai", "fetched_at": now_cst(),
            "data_updated_at": snap.get("generated_at", ""), "count": len(items),
            "license": "BiWu public data terms", "note": "Price Radar 快照 Top5/商品；≤¥1 多为占位价，已标 placeholder_suspect"}
    return items, meta, gaps


def fetch_shuita(skus):
    items, gaps = [], []
    try:
        idx_raw = get("https://shuita.xyz/api/mcp/index.json", ua=SHUITA_UA)
        idx = json.loads(idx_raw)
    except Exception as e:
        gaps.append(f"水獭: 入口不可达（{type(e).__name__}），本机 IP 可能被 Cloudflare 拦截；"
                    "请改用官方 MCP（npx -y ai-price-mcp）或在住宅网络下重试，不要绕过人机验证")
        return items, {"name": "水獭", "url": "shuita.xyz", "fetched_at": now_cst(), "count": 0}, gaps
    products = {p["sku"]: p for p in idx.get("products", [])}
    for sku in skus:
        if sku not in products:
            gaps.append(f"水獭: SKU {sku} 不在 index 中")
            continue
        try:
            sl = json.loads(get(f"https://shuita.xyz/api/mcp/sku/{sku}.json", ua=SHUITA_UA))
        except Exception as e:
            gaps.append(f"水獭 {sku}: {e}")
            continue
        for f in sl.get("shop_floors", []):
            items.append({
                "name": products[sku].get("name", sku), "shop": f.get("shop_name", ""),
                "shop_url": f"https://shuita.xyz/sku/{sku}", "platform": "水獭聚合",
                "source": "水獭", "category": products[sku].get("name", sku),
                "price": float(f.get("price_cny") or f.get("price") or 0) or None,
                "stock": f.get("stock"), "delivery": None, "warranty": f.get("warranty"),
            })
    items = [i for i in items if i["price"]]
    return items, {"name": "水獭", "url": "shuita.xyz", "fetched_at": now_cst(), "count": len(items)}, gaps


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("-o", "--out", default="data.json")
    ap.add_argument("--aiprice-slugs", default="gpt-plus,claude-pro,gemini-pro,gpt-pro-100,claude-max-5x,cursor,grok-super")
    ap.add_argument("--shuita-skus", default="gpt_plus_topup,gpt_plus_month,claude_pro,gemini_pro")
    ap.add_argument("--skip-biwu", action="store_true")
    ap.add_argument("--skip-shuita", action="store_true")
    a = ap.parse_args()

    all_items, sources, gaps = [], [], []
    ai_items, ai_meta, ai_gaps, lowest = fetch_aiprice(a.aiprice_slugs.split(","))
    all_items += ai_items; sources.append(ai_meta); gaps += ai_gaps
    if not a.skip_biwu:
        b_items, b_meta, b_gaps = fetch_biwu()
        all_items += b_items; sources.append(b_meta); gaps += b_gaps
    if not a.skip_shuita:
        s_items, s_meta, s_gaps = fetch_shuita(a.shuita_skus.split(","))
        all_items += s_items; sources.append(s_meta); gaps += s_gaps

    data = {
        "meta": {
            "generated_at": now_cst(), "sources": sources, "gaps": gaps,
            "aiprice_lowest_summary": lowest.get("items", []),
            "disclaimer": "只做信息聚合与比价，不卖货、不下单、不提供支付、不登录任何账号；价格与库存最终以原店铺页面为准。AI价网数据 CC BY 4.0，转载请注明来源 AI价网（aiprice.club）并附 https://aiprice.club/ 链接。",
        },
        "items": all_items,
    }
    with open(a.out, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=1)
    print(f"wrote {a.out}: {len(all_items)} items")
    for s in sources:
        print(f"  {s['name']}: {s['count']} (data {s.get('data_updated_at','')})")
    for g in gaps:
        print(f"  GAP: {g}")


if __name__ == "__main__":
    main()
