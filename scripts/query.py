#!/usr/bin/env python3
"""AI 聚合比价查询：原样实现比价空间 filtered() 规则。"""
import argparse, json, sys

def search_text(it):
    t = f"{it.get('name','')} {it.get('shop','')} {it.get('category','')}".lower()
    if it.get('source') == '水獭' and str(it.get('category','')).startswith('Plus'):
        t += ' chatgpt plus gpt plus'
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
    p.add_argument('--sort', choices=['default','asc','desc'], default='asc')
    p.add_argument('--limit', type=int, default=20)
    a = p.parse_args()

    d = json.load(open(a.data, encoding='utf-8'))
    items = d.get('items', [])
    tokens = a.keyword.lower().split()
    out = []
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
        if a.min_price is not None and price < a.min_price: continue
        if a.max_price is not None and price > a.max_price: continue
        out.append(it)
    if a.sort == 'asc': out.sort(key=lambda x: x.get('price', 0))
    elif a.sort == 'desc': out.sort(key=lambda x: -x.get('price', 0))
    print(json.dumps({'meta': d.get('meta', {}), 'total': len(out), 'items': out[:a.limit]}, ensure_ascii=False, indent=2))

if __name__ == '__main__':
    main()
