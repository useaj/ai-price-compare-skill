#!/usr/bin/env python3
"""AI 聚合比价查询：原样实现比价空间 filtered() 规则，另加两项标注过的增强。

原规则：关键词多 token AND 子串匹配（name+shop+category）、水獭 Plus 别名、
platform 同时匹配 platform 与 source、category/shop 精确匹配、只看有货=stock>0、
价格区间含边界、排序 default/asc/desc。

增强（相对原空间，输出中注明）：
1. 品牌别名：category 含 GPT Plus 时搜索文本补 chatgpt plus gpt plus 等，
   否则搜「chatgpt plus」会漏掉 AI价网的 GPT Plus 条目（原空间靠水獭别名部分覆盖）。
2. --exclude-placeholders：排除 placeholder_suspect 或 price<=1 的占位价条目，
   报「最低价」时必须用它，并说明排除了几条。
"""
import argparse, json

BRAND_ALIASES = [
    ("gpt plus", "chatgpt plus gpt plus"), ("gpt pro", "chatgpt pro gpt pro"),
    ("gpt go", "chatgpt go gpt go"), ("gpt team", "chatgpt team gpt team"),
    ("claude", "claude anthropic 克劳德"), ("gemini", "gemini google 谷歌"),
    ("grok", "grok xai"), ("cursor", "cursor"),
]


def search_text(it):
    t = f"{it.get('name','')} {it.get('shop','')} {it.get('category','')}".lower()
    if it.get('source') == '水獭' and str(it.get('category', '')).startswith('Plus'):
        t += ' chatgpt plus gpt plus'
    cat = str(it.get('category', '')).lower()
    for key, alias in BRAND_ALIASES:
        if key in cat:
            t += ' ' + alias
    return t


def main():
    p = argparse.ArgumentParser()
    p.add_argument('data')
    p.add_argument('--keyword', default='')
    p.add_argument('--platform', default='')
    p.add_argument('--category', default='')
    p.add_argument('--shop', default='')
    p.add_argument('--min-price', type=float, default=None)
    p.add_argument('--max-price', type=float, default=None)
    p.add_argument('--in-stock', action='store_true')
    p.add_argument('--exclude-placeholders', action='store_true')
    p.add_argument('--sort', choices=['default', 'asc', 'desc'], default='asc')
    p.add_argument('--limit', type=int, default=20)
    a = p.parse_args()

    d = json.load(open(a.data, encoding='utf-8'))
    items = d.get('items', [])
    tokens = a.keyword.lower().split()
    out, excluded_placeholders = [], 0
    for it in items:
        if tokens and not all(t in search_text(it) for t in tokens):
            continue
        if a.platform and not (it.get('platform') == a.platform or it.get('source') == a.platform):
            continue
        if a.category and it.get('category') != a.category:
            continue
        if a.shop and it.get('shop') != a.shop:
            continue
        if a.in_stock and not (isinstance(it.get('stock'), (int, float)) and it['stock'] > 0):
            continue
        price = it.get('price')
        if a.min_price is not None and price < a.min_price:
            continue
        if a.max_price is not None and price > a.max_price:
            continue
        if a.exclude_placeholders and (it.get('placeholder_suspect') or (isinstance(price, (int, float)) and price <= 1)):
            excluded_placeholders += 1
            continue
        out.append(it)
    if a.sort == 'asc':
        out.sort(key=lambda x: x.get('price', 0))
    elif a.sort == 'desc':
        out.sort(key=lambda x: -x.get('price', 0))
    print(json.dumps({
        'meta': d.get('meta', {}), 'total': len(out),
        'excluded_placeholders': excluded_placeholders,
        'filters': {k: v for k, v in vars(a).items() if k != 'data'},
        'items': out[:a.limit],
    }, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
