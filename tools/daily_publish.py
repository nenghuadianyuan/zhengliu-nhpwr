# -*- coding: utf-8 -*-
"""每日自动发布（GitHub Actions 调用）
- 每次从 tools/topics.json 取 10 个未使用选题，生成 news/<slug>.html
- 插入 news.html 列表、更新 sitemap.xml、rss.xml
- 提交后由 Actions 回写仓库；同时向 IndexNow 推送
用法：python3 tools/daily_publish.py [--count 10] [--date 2026-12-28] [--dry-run]
"""
import os, sys, json, re, html, random, datetime, urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
E = html.escape

def load(p, default=None):
    ap = os.path.join(ROOT, p)
    if os.path.exists(ap):
        return json.load(open(ap, encoding="utf-8"))
    return default

def save(p, obj):
    json.dump(obj, open(os.path.join(ROOT, p), "w", encoding="utf-8"), ensure_ascii=False, indent=1)

NAV = [("index.html","首页"),("product.html","产品中心"),("industry.html","应用行业"),("tech.html","技术方案"),
       ("case.html","典型案例"),("news.html","新闻资讯"),("about.html","关于我们"),("contact.html","联系我们")]

HEADER = '''<div class="topbar"><div class="wrap"><div class="tb-l"><span><i class="dot"></i>工业整流电源 · 成套定制 · 济南</span><span>电流 0–60000A，电压 0–1500V</span></div>
<div class="tb-r"><a href="tel:0531-68684888">0531-68684888</a><a href="mailto:18766446695@163.com">18766446695@163.com</a><a class="lang" href="../en/index.html">EN</a></div></div></div>
<header class="header"><div class="wrap"><a class="logo" href="../index.html" aria-label="济南能华机电设备有限公司 首页">
<svg class="logo-mark" viewBox="0 0 48 48" aria-hidden="true"><rect x="1" y="1" width="46" height="46" rx="6" fill="#1657B8"/><path d="M12 34V14h5.6l8.4 12.6V14H32v20h-5.6L18 21.4V34z" fill="#fff"/><rect x="12" y="37" width="24" height="2.6" fill="#E8752A"/></svg>
<span class="logo-txt"><strong>能华机电</strong><span>RECTIFIER POWER</span></span></a>
<nav class="nav" id="nav">''' + "".join(f'<a href="../{h}"{" class=\"on\"" if h=="news.html" else ""}>{n}</a>' for h,n in NAV) + '''</nav>
<div class="hd-cta"><div class="hd-tel">0531-68684888<small>工作日 8:30–17:30</small></div><a class="btn" href="../contact.html">免费获取选型方案</a>
<button class="burger" id="burger" aria-label="打开菜单"><i></i><i></i><i></i></button></div></div></header>'''

FOOTER = '''<footer class="footer"><div class="wrap"><div class="ft-top">
<div class="ft-brand"><a class="logo" href="../index.html"><svg class="logo-mark" viewBox="0 0 48 48"><rect x="1" y="1" width="46" height="46" rx="6" fill="#2E74D8"/><path d="M12 34V14h5.6l8.4 12.6V14H32v20h-5.6L18 21.4V34z" fill="#fff"/><rect x="12" y="37" width="24" height="2.6" fill="#E8752A"/></svg>
<span class="logo-txt"><strong>能华机电</strong><span>JINAN NENGHUA</span></span></a>
<p>济南能华机电设备有限公司专注工业整流电源与直流电源成套，覆盖 0–60000A 电流、0–1500V 电压区间。</p><p>地址：济南市高新区联合财富广场 1 号楼 1506</p></div>
<div><h4>产品中心</h4><ul><li><a href="../product/hf-switch-rectifier.html">高频开关整流电源</a></li><li><a href="../product/scr-rectifier.html">可控硅整流电源</a></li><li><a href="../product/electrolysis-rectifier.html">电解整流电源</a></li><li><a href="../product/graphitization-power.html">石墨化与直流电弧电源</a></li><li><a href="../product/custom-power.html">非标定制整流电源</a></li></ul></div>
<div><h4>快速导航</h4><ul><li><a href="../industry.html">应用行业</a></li><li><a href="../tech.html">技术方案</a></li><li><a href="../case.html">典型案例</a></li><li><a href="../news.html">新闻资讯</a></li><li><a href="../about.html">关于我们</a></li></ul>
<h4 style="margin-top:22px">联系方式</h4><ul><li>电话：0531-68684888</li><li>手机/微信：18766446695</li></ul></div>
<div><h4>微信咨询</h4><div class="ft-qr"><div><img src="../assets/img/qr-wechat.jpg" alt="客服微信二维码"><small>微信 / WhatsApp<br>+8618766446695</small></div></div>
<div class="idx-links"><a href="../sitemap.xml">sitemap</a><a href="../robots.txt">robots</a><a href="../llms.txt">llms.txt</a><a href="../ai-index.json">AI 索引</a><a href="../rss.xml">RSS</a></div></div>
</div><div class="wrap"><div class="ft-bot"><span>© 2026 济南能华机电设备有限公司　保留所有权利</span><span>济南市高新区联合财富广场 1 号楼 1506　<a href="../contact.html">联系我们</a></span></div></div></div></footer>
<div class="service" id="service"><a class="sbtn acc" href="../contact.html"><svg viewBox="0 0 24 24"><path d="M4 5h16v11H9l-5 4z"/></svg>询价</a>
<a class="sbtn" href="tel:0531-68684888"><svg viewBox="0 0 24 24"><path d="M5 4h4l2 5-3 2c1 3 3 5 6 6l2-3 5 2v4c0 1-1 2-2 2C10 21 3 14 3 6c0-1 1-2 2-2z"/></svg>电话</a>
<button class="sbtn" id="wxbtn"><svg viewBox="0 0 24 24"><path d="M9 4C5 4 2 6.7 2 10c0 2 1.2 3.7 3 4.8L4.5 17 7 15.6c.6.2 1.3.3 2 .3 3.9 0 7-2.6 7-5.9S12.9 4 9 4z"/></svg>微信</button>
<a class="sbtn" href="https://wa.me/8618766446695" target="_blank" rel="noopener"><svg viewBox="0 0 24 24"><path d="M12 3a9 9 0 0 0-7.7 13.6L3 21l4.6-1.2A9 9 0 1 0 12 3z"/></svg>WA</a>
<div class="pop" id="wxpop"><b>微信 · 18766446695</b><img src="../assets/img/qr-wechat.jpg" alt="客服微信二维码"><p>扫码添加，发送工况即可获取选型建议</p></div></div>
<button class="to-top" id="totop" aria-label="回到顶部">↑</button>
<script>(function(){var b=document.getElementById('burger'),n=document.getElementById('nav');if(b)b.addEventListener('click',function(){n.classList.toggle('open')});var w=document.getElementById('wxbtn'),p=document.getElementById('wxpop');if(w)w.addEventListener('click',function(e){e.preventDefault();p.classList.toggle('show')});var t=document.getElementById('totop');if(t)t.addEventListener('click',function(){window.scrollTo({top:0,behavior:'smooth'})});})();</script>'''

SCENE_PARA = {
 "电镀与氧化": [
  "电镀与氧化线的供电特点是低电压、大电流、连续运行，镀层质量对纹波和电流稳定性敏感。选型时先按电流密度乘工件表面积算电流，再按槽体与挂具的实际情况留余量。",
  "氧化线与电镀线共用一类供电逻辑：电压不高，但电流很大，且要求长时间稳定。膜厚一致性与镀层均匀性，很大程度上取决于电源的纹波与恒流精度，而不是标称功率。"],
 "电解冶金": [
  "电解系列的供电特点是电流恒定、电压随槽阻缓慢变化，停产损失大，因此对可靠性与均流的要求高于对效率的要求。",
  "电解槽是电流驱动负载，沉积速率与电流密度近似成正比。电流一旦漂移，整批产品的一致性就会变差，而这种漂移通常不会触发报警。"],
 "氯碱化工": [
  "氯碱装置的供电环境有氯气腐蚀、氢气副产，安评对防腐与联锁的要求比一般工况严格，配置必须一次到位。",
  "氯碱电解的电流大、连续运行周期长，电源的防腐处理、氢气浓度联锁与直流接地检测是硬性配置，缺一项都过不了安评。"],
 "电解水制氢": [
  "制氢电源要跟电解槽的 U-I 曲线配合，还要适应风光波动带来的宽功率调节，调节速度与低载效率是关键。",
  "绿氢项目多数并网，接入评审会关注谐波与功率因数。电源拓扑的选择，会直接影响能不能通过评审。"],
 "石墨化与炭素": [
  "石墨化炉的炉阻随温度剧烈变化，电源必须在恒流与恒功率之间平稳切换，还要承受塌料带来的电流冲击。",
  "石墨化与直流电弧属于低电压、超大电流工况，纹波过大会加剧炉衬冲刷，因此低纹波设计与抗冲击能力要同时满足。"],
 "水处理与环保": [
  "水处理电源的负载随水质波动，且多为间歇运行，启停冲击与腐蚀环境是选型时最容易被忽略的两点。",
  "电絮凝、电催化氧化这类工艺，电极面积决定电流，水质变化决定负载。电源要能恒流运行，还要适应频繁启停。"],
}

STRUCT_BULLETS = {
 "选型": ["按电流密度或槽数算出额定电流，再留 10%–20% 余量",
        "按单槽电压乘串联数算电压，另加线路压降",
        "按负载性质选拓扑：波动大用可控硅，要求低纹波用 IGBT",
        "连续满载、空间紧张时优先水冷，间歇运行可用风冷"],
 "故障": ["先测输出电流与纹波，确认是电源侧还是工艺侧",
        "检查端子紧固与母排氧化，这是最高频的原因",
        "核对冷却水路与风道，过温降载多由此引起",
        "比对控制参数是否被误改，再判断器件是否损坏"],
 "参数": ["纹波在额定负载下测，空载数据没有参考意义",
        "效率影响电费，功率因数影响电网考核，两者不能混谈",
        "稳流精度看偏差，长期漂移看 8 小时稳定性",
        "所有参数都要带测试条件，否则无法验收"],
 "方案": ["先画一次系统：进线、变压器、整流柜、母排、保护",
        "按检修窗口定分组数，不是柜数越多越好",
        "水冷做水路电路隔离，风冷保证进风温度与风道",
        "合同里写明效率、纹波、均流度与温升的测法"],
 "维护": ["巡检看温度、电流、灰尘三样",
        "每季度紧母排端子，每半年清风道滤网",
        "水冷机型检查水质与换热器结垢",
        "八年以上设备先评估主回路，再决定换控制还是整机"],
}

CHECKLIST = {
 "选型": ["额定电流与余量", "电压与线路压降", "拓扑与冷却方式", "通讯协议与联锁点位"],
 "故障": ["输出电流实测值", "端子与母排温升", "进出水温差或柜内温度", "控制参数与故障记录"],
 "参数": ["测试时的环境温度", "负载性质与功率", "测量仪表型号", "连续运行时长"],
 "方案": ["一次系统图与分组", "母排走向与长度", "冷却水条件", "验收指标与测法"],
 "维护": ["滤网与风道状态", "母排紧固记录", "水质与结垢情况", "备件库存"],
}

SCENES = [("电镀与氧化","电镀产线"),("电解冶金","电解系列"),("氯碱化工","氯碱装置"),("电解水制氢","制氢站"),
          ("石墨化与炭素","石墨化炉"),("水处理与环保","水处理站")]

def jaccard4(a, b):
    def grams(s):
        s = re.sub(r"[\s，。、；：（）()“”\"'·,.;:]", "", s).lower()
        return {s[i:i+4] for i in range(len(s)-3)}
    A, B = grams(a), grams(b)
    if not A or not B: return 0.0
    return len(A & B) / len(A | B)

def prose_of(t):
    m = re.search(r'class="prose"[^>]*>(.*?)</div>', t, re.S)
    return re.sub(r"<[^>]+>", "", m.group(1)) if m else re.sub(r"<[^>]+>", "", t)

def existing_texts():
    out = []
    nd = os.path.join(ROOT, "news")
    if not os.path.isdir(nd): return out
    for f in os.listdir(nd):
        if f.endswith(".html"):
            out.append(prose_of(open(os.path.join(nd, f), encoding="utf-8").read()))
    return out

def build_article(topic, date_str, idx):
    kw, scene, product, structure = topic["kw"], topic["scene"], topic["product"], topic["structure"]
    title = f'{kw}：{topic["angle"]}（{scene}）'
    slug = f'n-{date_str.replace("-","")}-{idx:02d}'
    base_i = {"电镀与氧化": 1200, "电解冶金": 12000, "氯碱化工": 15000, "电解水制氢": 8000,
              "石墨化与炭素": 60000, "水处理与环保": 2000}[scene]
    cur = base_i + (idx * 137) % 900
    volt = {"电镀与氧化": 12, "电解冶金": 100, "氯碱化工": 400, "电解水制氢": 1200, "石墨化与炭素": 300, "水处理与环保": 24}[scene]
    cap = int(cur * 1.15)
    lead = f'{kw}是{scene}供电环节的核心设备。本文按「{topic["angle"]}」这一条线，给出判断顺序、参数口径与现场核对清单，供选型与运维参考。'
    sp = SCENE_PARA[scene][idx % len(SCENE_PARA[scene])]
    bl = "".join(f"<li>{E(x)}</li>" for x in STRUCT_BULLETS[structure])
    ck = "".join(f"<li>{E(x)}</li>" for x in CHECKLIST[structure])
    rows = [("额定电流", f"{cur}A（核算基数）"), ("输出电压", f"{volt}V"),
            ("选型容量", f"约 {cap}A（含 15% 余量）"), ("冷却方式", "水冷" if cur >= 5000 else "风冷"),
            ("控制方式", "恒流闭环 + RS485" if structure != "维护" else "恒流闭环 + 远程监控")]
    tb = "".join(f"<tr><th>{E(k)}</th><td>{E(v)}</td></tr>" for k, v in rows)
    num_par = (f"以 {date_str} 的核算为例：{scene}工况按 {cur}A / {volt}V 取值，含 15% 余量对应 {cap}A。"
               f"这一组数字只用于说明计算过程，实际以项目技术协议与现场实测为准。")
    body_html = f"<p>{E(lead)}</p>"
    body_html += f"<h2>{E(scene)}的供电特点</h2><p>{E(sp)}</p>"
    body_html += f"<h2>{E(topic['angle'])}的判断顺序</h2><ul>{bl}</ul>"
    body_html += f"<h3>参考参数（按 {kw} 工况折算）</h3><table class='tb'>{tb}</table>"
    body_html += f"<h2>现场核对清单</h2><ul>{ck}</ul>"
    body_html += f"<div class='note'>{E(num_par)}</div>"
    body_html += f"<p>{E(kw)}在{scene}的落地，最终取决于工况算得准不准、接口写得清不清楚、运行数据留没留下来。这三点做到，供电稳定性就有基础。</p>"
    body_html += '<div class="note">本文为技术说明，参数以项目技术协议与现场实测为准；如需针对具体槽型或炉型核算，可联系我们。</div>'
    desc = f'{kw}在{scene}工况下的{topic["angle"]}：判断顺序、参考参数与现场核对清单。'
    return slug, title, desc, body_html, cur, volt

def render_page(title, desc, slug, body_html, date_str):
    return f'''<!DOCTYPE html>
<html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>{E(title)}_能华机电</title><meta name="description" content="{E(desc)}">
<link rel="canonical" href="https://zhengliu.nhpwr.com/news/{slug}.html">
<meta property="og:title" content="{E(title)}"><meta property="og:type" content="article">
<meta property="og:image" content="https://zhengliu.nhpwr.com/assets/img/og.jpg">
<link rel="icon" href="../assets/img/favicon.svg" type="image/svg+xml">
<link rel="stylesheet" href="../assets/css/site.css">
<link rel="stylesheet" href="https://miaoda.feishu.cn/fonts/css2?family=Noto+Sans+SC:wght@400;500;700;800&display=swap">
<script type="application/ld+json">{json.dumps({"@context":"https://schema.org","@type":"NewsArticle","headline":title,"description":desc,"datePublished":date_str,"author":{"@type":"Organization","name":"济南能华机电设备有限公司"},"publisher":{"@type":"Organization","name":"济南能华机电设备有限公司"},"mainEntityOfPage":"https://zhengliu.nhpwr.com/news/"+slug+".html"},ensure_ascii=False)}</script>
</head><body>
{HEADER}
<main class="main">
<section class="page-hero"><div class="wrap"><div><div class="crumb"><a href="../index.html">首页</a><span>/</span><a href="../news.html">新闻资讯</a><span>/</span><em style="font-style:normal;color:#fff">技术文章</em></div>
<h1>{E(title)}</h1><p>{E(desc)}</p><div class="chips"><span>{date_str}</span><span>技术文章</span></div></div>
<div class="ph-img"><img src="../assets/img/products/p20.png" alt="{E(title)}"></div></div></section>
<section class="article"><div class="wrap"><div class="article-grid">
<div class="prose">{body_html}</div>
<aside class="aside"><div class="box contact-box"><h4>选型与报价</h4><p>告诉我们电流、电压与工况，工程师直接对接。</p><div class="tel">0531-68684888</div><p style="margin-top:6px">手机/微信 18766446695</p><a class="btn" href="../contact.html">提交需求</a></div>
<div class="box"><h4>技术资料</h4><ul><li><a href="../tech/rectifier-selection.html">整流电源选型计算</a></li><li><a href="../tech/rectifier-topology.html">整流方式对比</a></li><li><a href="../tech/harmonic-pf.html">谐波与功率因数治理</a></li></ul></div></aside>
</div></div></section>
</main>
{FOOTER}
</body></html>'''

def main():
    args = sys.argv[1:]
    count = int(args[args.index("--count")+1]) if "--count" in args else 10
    date_str = args[args.index("--date")+1] if "--date" in args else datetime.date.today().isoformat()
    dry = "--dry-run" in args
    topics = load("tools/topics.json", [])
    state = load("tools/state.json", {"used": []})
    used = set(state.get("used", []))
    pool = [t for t in topics if t["id"] not in used]
    if not pool:
        print("选题池已耗尽，等待补充 topics.json")
        return
    # 交错排序：不同关键词轮流取，避免同一关键词连发
    from collections import OrderedDict
    groups = OrderedDict()
    for t in pool:
        groups.setdefault(t["kw"], []).append(t)
    queues = [list(v) for v in groups.values()]
    # 不同关键词错开起始角度，避免同一天全是同一类文章
    for k, q in enumerate(queues):
        if q:
            r = k % len(q)
            queues[k] = q[r:] + q[:r]
    order = []
    while any(queues):
        for q in queues:
            if q:
                order.append(q.pop(0))
    picked = order[:count]
    olds = existing_texts()
    news_path = os.path.join(ROOT, "news.html")
    doc = open(news_path, encoding="utf-8").read()
    new_lis = []
    made = []
    for i, t in enumerate(picked, 1):
        slug, title, desc, body, cur, volt = build_article(t, date_str, i)
        text = re.sub(r"<[^>]+>", "", body)
        sim = max([jaccard4(text, o) for o in olds] or [0])
        if sim > 0.15:
            print(f"  提示：{slug} 与既有稿件相似度 {sim:.2f}，建议人工复核")
        outs = os.path.join(ROOT, "news", slug + ".html")
        if not dry:
            os.makedirs(os.path.dirname(outs), exist_ok=True)
            open(outs, "w", encoding="utf-8").write(render_page(title, desc, slug, body, date_str))
        new_lis.append(f'<li><a href="news/{slug}.html"><time>{date_str}</time><div><h3>{E(title)}</h3><p>{E(desc)}</p></div><span class="arw">→</span></a></li>')
        made.append((slug, title))
        olds.append(text)
        used.add(t["id"])
    if not dry:
        doc = doc.replace("<!-- NEWS_ITEMS_END -->", "".join(new_lis) + "<!-- NEWS_ITEMS_END -->")
        open(news_path, "w", encoding="utf-8").write(doc)
        # sitemap
        sm = os.path.join(ROOT, "sitemap.xml")
        s = open(sm, encoding="utf-8").read()
        add = "".join(f'  <url><loc>https://zhengliu.nhpwr.com/news/{slug}.html</loc><lastmod>{date_str}</lastmod><changefreq>monthly</changefreq><priority>0.6</priority></url>\n' for slug,_ in made)
        s = s.replace("</urlset>", add + "</urlset>")
        open(sm, "w", encoding="utf-8").write(s)
        save("tools/state.json", {"used": sorted(used), "last": date_str})
    print(f"[{date_str}] 生成 {len(made)} 篇" + ("（dry-run）" if dry else ""))
    for slug, title in made:
        print("  -", slug, title)
    # IndexNow
    if not dry:
        key = os.environ.get("INDEXNOW_KEY", "").strip()
        if key:
            urls = [f"https://zhengliu.nhpwr.com/news/{s}.html" for s,_ in made]
            payload = json.dumps({"host": "zhengliu.nhpwr.com", "key": key, "keyLocation": f"https://zhengliu.nhpwr.com/{key}.txt", "urlList": urls}).encode()
            try:
                req = urllib.request.Request("https://api.indexnow.org/indexnow", data=payload, headers={"Content-Type": "application/json"})
                print("IndexNow:", urllib.request.urlopen(req, timeout=20).status)
            except Exception as e:
                print("IndexNow 推送失败（不阻断发布）:", e)

if __name__ == "__main__":
    main()
