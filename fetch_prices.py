# -*- coding: utf-8 -*-
"""
fetch_prices.py - 装机价格哨兵采集脚本（仅使用 Python 标准库）

数据源：京东移动端商品详情页（item.m.jd.com，未登录公开价）
用法：python fetch_prices.py
输出：prices.json 和 prices.js

说明：
  - 8 件商品之间间隔约 1 秒，单件最多重试 6 次（京东偶尔会把价格打码成 1??9）
  - 抓取失败时沿用上一次记录的价格，不覆盖历史
  - 历史记录保存在 prices.json 的 history 字段里（最多 90 条）
"""
import json
import re
import time
import urllib.request
from datetime import datetime, timezone, timedelta
from pathlib import Path

HERE = Path(__file__).resolve().parent
PRODUCTS = HERE / "products.json"
PRICES_JSON = HERE / "prices.json"
PRICES_JS = HERE / "prices.js"

UA = "Mozilla/5.0 (iPhone; CPU iPhone OS 18_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/18.0 Mobile/15E148 Safari/604.1"


def fetch_once(sku):
    url = "https://item.m.jd.com/product/%s.html" % sku
    req = urllib.request.Request(url, headers={
        "User-Agent": UA,
        "Accept-Language": "zh-CN,zh;q=0.9",
        "Accept": "text/html,application/xhtml+xml,*/*;q=0.8",
        "Referer": "https://item.m.jd.com/",
    })
    with urllib.request.urlopen(req, timeout=25) as resp:
        raw = resp.read().decode("utf-8", errors="ignore")
    pm = re.search(r'"jdPrice"\s*:\s*"(\d+(?:\.\d+)?)"', raw)
    if not pm:
        return None
    price = float(pm.group(1))
    shop_m = re.search(r'"shopName"\s*:\s*"([^"]+)"', raw)
    name_m = re.search(r'"skuName"\s*:\s*"([^"]+)"', raw)
    orig_m = re.search(r'"ORIGINAL"\s*:\s*\{[^}]*"salePrice"\s*:\s*"([0-9.]+)"', raw)
    stock_m = re.search(r'"StockState"\s*:\s*(\d+)', raw)
    img_m = re.search(r'window\._itemOnly\s*=\s*\(\{\s*"item"\s*:\s*\{\s*"image"\s*:\s*\[\s*"([^"]+)"', raw)
    return {
        "price": price,
        "original_price": float(orig_m.group(1)) if orig_m else None,
        "shop": shop_m.group(1) if shop_m else "",
        "jd_title": name_m.group(1) if name_m else "",
        "stock": int(stock_m.group(1)) if stock_m else None,
        "image_path": img_m.group(1) if img_m else "",
    }


def fetch_product(sku):
    for attempt in range(1, 7):
        try:
            d = fetch_once(sku)
            if d:
                return d
        except Exception as e:
            print("    attempt %d error: %s" % (attempt, e))
        time.sleep(1.2)
    return None


def main():
    products = json.loads(PRODUCTS.read_text(encoding="utf-8"))
    old = {}
    if PRICES_JSON.exists():
        try:
            old_data = json.loads(PRICES_JSON.read_text(encoding="utf-8"))
            for p in old_data.get("parts", []):
                old[p["id"]] = p
        except Exception:
            pass
    stamp = datetime.now(timezone(timedelta(hours=8))).strftime("%Y-%m-%d %H:%M")
    out_parts = []
    for prod in products:
        pid = prod["id"]
        sku = prod["sku"]
        prev = old.get(pid, {})
        print("[fetch] %s %s ..." % (pid, prod.get("cat", "")))
        d = fetch_product(sku)
        history = list(prev.get("history") or [])
        if d:
            unit_price = d["price"]
            qty = int(prod.get("qty", 1) or 1)
            price = round(unit_price * qty, 2)
            shop = d["shop"]
            is_self = ("京东自营" in shop) or ("自营" in shop and "旗舰店" in shop)
            if not history or abs(float(history[-1].get("price", 0)) - price) > 0.001 or history[-1].get("t") != stamp:
                history.append({"t": stamp, "price": price})
            history = history[-90:]
            image_path = HERE / "img" / "products" / (pid + ".jpg")
            part = {
                "id": pid,
                "cat": prod["cat"],
                "model": prod["model"],
                "note": prod.get("note", ""),
                "info": prod.get("info", ""),
                "unit_price": unit_price,
                "qty": qty,
                "base": prod["base"],
                "target": prod.get("target", prod["base"]),
                "current": price,
                "platform": "京东",
                "shop": shop,
                "self": is_self,
                "official_url": "https://item.jd.com/%s.html" % sku,
                "image": ("img/products/%s.jpg" % pid) if image_path.exists() else "",
                "stock": d.get("stock"),
                "original_price": d.get("original_price"),
                "updated_at": stamp,
                "history": history,
                "fetch_ok": True,
            }
            print("    -> ¥%.2f%s | %s%s" % (price, ("（×%d 把，单把 ¥%.2f）" % (qty, unit_price)) if qty > 1 else "", shop, "" if is_self else "（第三方）"))
        elif prev:
            part = dict(prev)
            part["fetch_ok"] = False
            part["last_try"] = stamp
            print("    -> 抓取失败，沿用上次价格 ¥%s" % prev.get("current"))
        else:
            part = {
                "id": pid, "cat": prod["cat"], "model": prod["model"], "base": prod["base"],
                "target": prod.get("target", prod["base"]), "current": None, "platform": "京东",
                "shop": "待确认", "self": True, "official_url": "https://item.jd.com/%s.html" % sku,
                "image": "", "stock": None, "original_price": None, "updated_at": stamp,
                "history": [], "fetch_ok": False,
            }
            print("    -> 抓取失败且无历史记录")
        out_parts.append(part)
        time.sleep(1.0)
    data = {"updated_at": stamp, "source": "京东商品详情页（未登录公开价，每 12 小时抓取）", "parts": out_parts}
    text = json.dumps(data, ensure_ascii=False, indent=2)
    PRICES_JSON.write_text(text, encoding="utf-8")
    PRICES_JS.write_text("window.PRICE_DATA = " + text + ";\n", encoding="utf-8")
    ok = sum(1 for p in out_parts if p.get("fetch_ok"))
    print("完成：%d/%d 件抓到价格，写入 prices.json 和 prices.js" % (ok, len(out_parts)))


if __name__ == "__main__":
    main()