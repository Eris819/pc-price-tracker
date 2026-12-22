# 装机价格哨兵（PC Price Tracker）

给电脑装机用的比价清单：输入配置单，跟踪京东商品页公开价格，按心理价亮红绿灯，统计总价。

## 线上地址
https://eris819.github.io/pc-price-tracker/

## 功能
- 8 件配置清单：当前价、较配置单涨跌、红绿灯、历史底价、近 14 天曲线、真实商品图、店铺名、商品链接
- 点击卡片查看详情：大图走势、历史价格记录、修改心理价后自动重算红绿灯与总价
- 「识别配置单」：粘贴文字（每行 配件类型 型号 价格）自动识别并生成清单
- 价格来源：京东移动端商品详情页（item.m.jd.com）未登录公开价，每 12 小时抓取一次（北京时间 08:00 / 20:00）

## 文件说明
- index.html          前端页面（双击即可看，读取 prices.js）
- prices.json / prices.js  采集结果与历史记录（每件最多保留 90 条）
- fetch_prices.py     采集脚本（仅用 Python 标准库，无需 pip 安装）
- products.json       绑定清单：每件配件的 id、类别、型号、配置单价、京东 SKU、搜索关键词、备注
- .github/workflows/update-prices.yml  每 12 小时自动抓取并提交
- img/products/       真实商品图（来自京东商品页）
- img/*.svg           通用配件示意图（自定义导入或没有商品图时使用）

## 本地运行
1. 安装 Python 3（python.org，勾选 Add Python to PATH）
2. 在文件夹里执行：python fetch_prices.py
3. 双击 index.html 查看

## 如何新增 / 更换配件
编辑 products.json，每个配件一条：
  {"id":"gpu","cat":"显卡","model":"耕升 RTX 5060 踏雪 OC 8G","base":3489.00,"sku":"100215373730","keyword":"耕升 RTX 5060 踏雪 OC 8G"}
- sku：京东商品链接 https://item.jd.com/<sku>.html 里的数字；手机分享的 3.cn 短链可用浏览器打开后复制地址栏里的 product/<sku>.html
- base：你配置单里的价格（心理价初始值）
- note：可选，多规格链接/需核对规格时填写

## 已知限制
- 价格为京东未登录公开价，不含国补 / Plus 价 / 优惠券，最终以结算页为准
- 京东偶尔会把价格打码（如 1??9），脚本会自动重试 6 次；仍失败则沿用上一次记录
- cpu-mb、ssd、fan 三条是多规格商品链接，抓到的是页面默认规格价，已在页面上标注「需核对规格」
- 价格历史从 2026-12-22 开始积累，曲线会随每次抓取逐渐丰富
- 仅抓取公开商品页、低频访问，不登录、不绕过验证码