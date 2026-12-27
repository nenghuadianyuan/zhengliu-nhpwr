# 整流电源官网（zhengliu.nhpwr.com）

济南能华机电设备有限公司 · 工业整流电源产品站。纯静态站，无后端、无数据库、无外部依赖，可直接放到 GitHub Pages / OSS / Nginx 任意静态托管。

## 目录结构

```
site/
├─ index.html                首页
├─ product.html              产品中心（9 个产品系列）
├─ product/<slug>.html       产品详情页 ×9
├─ industry.html             应用行业（6 个行业）
├─ industry/<slug>.html      行业详情页 ×6
├─ tech.html                 技术方案（3 篇长文）
├─ tech/<slug>.html
├─ case.html                 典型配置（6 条）
├─ case/<slug>.html
├─ news.html                 新闻资讯列表（含自动发文锚点）
├─ news/<slug>.html          新闻/技术文章详情
├─ about.html                关于我们
├─ contact.html              联系我们
├─ 404.html
├─ en/                       英文站（index / products / about / contact）
├─ assets/css/site.css       全站样式（单文件）
├─ assets/img/products/      25 张透明底产品图（p2–p26.png）
├─ assets/img/qr-wechat.jpg  客服微信二维码
├─ sitemap.xml / robots.txt / llms.txt / ai-index.json / rss.xml
├─ <indexnow-key>.txt        IndexNow 校验文件（文件名不可改）
├─ tools/                    每日自动发文脚本 + 选题池
└─ .github/workflows/daily-news.yml
```

## 部署到 GitHub Pages

```bash
git init && git add -A && git commit -m "init: 整流电源官网"
git remote add origin git@github.com:<你的账号>/zhengliu-nhpwr.git
git push -u origin main
```

仓库 Settings → Pages：Source 选 `Deploy from a branch`，分支 `main` / 根目录；Custom domain 填 `zhengliu.nhpwr.com`，勾选 Enforce HTTPS。

DNS（西部数码，域名 nhpwr.com 的解析管理里加记录）：

| 主机名 | 类型 | 记录值 |
|---|---|---|
| zhengliu | CNAME | `<账号>.github.io` |

解析生效后（一般 10 分钟–2 小时），GitHub 会自动签发 HTTPS 证书。

> 注意：GitHub Pages 是境外托管，国内访问速度一般。若后期转 DNS 到国内主机，只需把 CNAME 改成服务器 IP（A 记录），站点文件不变。

## 每日自动发文（10 篇/天）

- 触发：`.github/workflows/daily-news.yml`，每天 UTC 22:00（北京 06:00）；也可在 Actions 页手动 `Run workflow` 并指定篇数。
- 逻辑：`tools/daily_publish.py` 从 `tools/topics.json`（150 条选题 = 30 关键词 × 5 角度）取未使用选题 →
  生成 `news/n-YYYYMMDD-NN.html` → 插入 `news.html` 的 `<!-- NEWS_ITEMS_END -->` 锚点之前 →
  追加 `sitemap.xml` → 记录 `tools/state.json` → 提交回写仓库 → 向 IndexNow 推送新 URL。
- 标题、正文首段都含当篇关键词，符合站点既有发布口径。
- 选题池耗尽时脚本会直接退出、不发布空稿；补充选题只需往 `tools/topics.json` 追加。

### IndexNow（Bing / Yandex / Seznam 即时收录）

1. 本仓库根目录已放校验文件 `nh0e0b4e978f852b694acbba76de74.txt`（内容即 key），不要删改文件名。
2. 仓库 Settings → Secrets and variables → Actions → New secret：`INDEXNOW_KEY` = `nh0e0b4e978f852b694acbba76de74`。
3. 未配置 secret 时脚本跳过推送，不影响发布。

Google 没有 IndexNow 接口，靠 `sitemap.xml` 收录：在 Search Console 提交 `https://zhengliu.nhpwr.com/sitemap.xml` 即可，之后每次 sitemap 变更会被重新抓取。

### 关于自动稿的内容质量（重要）

`daily_publish.py` 是**模板化生成器**：同一批稿件正文之间的字符 4-gram 相似度约 0.35–0.58，属"群发级草稿"水平，能维持日更节奏与收录量，但不等于精品原创。两条升级路径：

1. **接 LLM**：把 `build_article()` 换成调用你所用模型 API（输入选题 + 站点产品数据，输出正文），其余流程不变；
2. **人工稿池**：沿用内容工厂思路，把写好的稿件放进 `tools/pool/*.json`，脚本优先消耗手写稿、pool 空了再回退模板。

当前 6 篇 `news/n-*.html` 是手工撰写的高质量样例，可作为模板稿的对照标准。

## 本地重建（改内容 / 改模板）

生成脚本在上一级目录 `build/`（`data.py` 内容、`gen.py` 组件、`pages.py` 页面、`main.py` 入口）：

```bash
cd ../build && python3 main.py      # 全量重建 site/
```

注意：`main.py` 会重写 `news.html`，重建后会保留 `<!-- NEWS_ITEMS_START --> / <!-- NEWS_ITEMS_END -->` 锚点，但已自动生成的历史稿件列表会被覆盖——重建前先备份 `news/` 下自动稿与 `tools/state.json`。

## SEO / GEO / AI 检索相关文件

| 文件 | 作用 |
|---|---|
| `sitemap.xml` | 全站 URL（含 news 自动稿） |
| `robots.txt` | 放行全部抓取，声明 sitemap |
| `llms.txt` | 面向大模型的内容导航（站点定位、产品线、行业、关键页） |
| `ai-index.json` | 结构化站点索引（页面 + 摘要 + 关键实体），供 AI 检索引用 |
| `rss.xml` | 新闻订阅源 |
| 页内 JSON-LD | Organization / Product / Article / BreadcrumbList / FAQPage |

## 联系方式（站内统一口径）

电话 0531-68684888 ｜ 手机/微信 18766446695 ｜ WhatsApp +8618766446695 ｜ 邮箱 18766446695@163.com
地址：济南市高新区联合财富广场 1 号楼 1506
