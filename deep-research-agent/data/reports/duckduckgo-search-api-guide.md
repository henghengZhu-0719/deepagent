# DuckDuckGo 搜索 API 使用与对接完整指南

## 一、引言

DuckDuckGo 是一家以隐私为核心的搜索引擎，与 Google、Bing 不同，它不追踪用户行为，不建立用户画像。许多开发者希望将 DuckDuckGo 的搜索能力集成到自己的应用中。然而，DuckDuckGo 的 API 生态与 Google 或 Bing 有本质区别——它**不提供官方的付费商业搜索 API**，而是通过一个免费的即时回答 API 和社区维护的第三方库来实现搜索功能。本文将全面介绍 DuckDuckGo 搜索 API 的各种使用方式、对接方法以及注意事项。

---

## 二、DuckDuckGo 的官方 API：Instant Answer API

DuckDuckGo 唯一官方提供的 API 是 **Instant Answer API**（也被称为 "Zero-Click Info API"），这是一个完全免费、无需 API 密钥的接口。

### 2.1 接口端点

```
GET https://api.duckduckgo.com/
```

### 2.2 请求参数

| 参数名 | 类型 | 必填 | 说明 |
|--------|------|------|------|
| `q` | string | 是 | 搜索查询关键词 |
| `format` | string | 否 | 返回格式，可选 `json` 或 `xml`，默认 `xml` |
| `no_html` | integer | 否 | 设为 `1` 可移除结果中的 HTML 标签 |
| `skip_disambig` | integer | 否 | 设为 `1` 可跳过消歧义页面 |
| `t` | string | 否 | 应用名称，用于 API 使用统计（可选） |

### 2.3 调用示例

```
https://api.duckduckgo.com/?q=Python+编程&format=json&no_html=1
```

### 2.4 JSON 响应结构

```json
{
  "Abstract": "Python是一种广泛使用的解释型、高级编程语言...",
  "AbstractText": "Python是一种广泛使用的解释型、高级编程语言...",
  "AbstractSource": "Wikipedia",
  "AbstractURL": "https://en.wikipedia.org/wiki/Python_(programming_language)",
  "Answer": "",
  "AnswerType": "",
  "Heading": "Python (programming language)",
  "Image": "https://duckduckgo.com/i/...",
  "RelatedTopics": [...],
  "Results": [...],
  "Type": "A",
  "Redirect": ""
}
```

各字段含义：
- **Abstract**：维基百科风格的摘要文本
- **AbstractText**：纯文本摘要（无 HTML）
- **AbstractSource**：摘要来源名称
- **AbstractURL**：来源 URL
- **Answer**：即时回答（如计算结果 "42"）
- **AnswerType**：回答类型（如 "calculated"）
- **Heading**：结果标题
- **RelatedTopics**：相关主题数组
- **Results**：附加结果
- **Type**：类型标识（A=文章, C=分类, D=消歧义, E=独占, N=无结果）

### 2.5 重要限制

Instant Answer API **不返回完整的网页搜索结果（organic results）**。它只返回 DuckDuckGo 搜索结果页面上"即时回答"框内的内容，例如知识面板、定义、计算结果等。如果你需要获取常规的网页搜索结果，则必须使用其他方式 [11]。

---

## 三、获取完整搜索结果的方案：HTML/Lite 端点

由于 DuckDuckGo 没有提供官方 API 返回完整的网页搜索结果，社区普遍采用**对 DuckDuckGo 网页前端进行解析**的方式。

### 3.1 HTML 端点

```
POST https://html.duckduckgo.com/html/
```

通过 POST 请求发送 `q` 参数，返回完整的 HTML 搜索结果页面。可以使用 BeautifulSoup 等工具解析 HTML 提取结果。

### 3.2 Lite 端点

```
POST https://lite.duckduckgo.com/lite/
```

DuckDuckGo 还提供了一个轻量级纯文本版本，响应数据更小，解析速度更快。同样通过 POST 发送 `q` 参数。

### 3.3 公共查询参数

| 参数 | 可选值 | 说明 |
|------|--------|------|
| `kl` | `us-en`, `uk-en`, `fr-fr`, `cn-zh` 等 | 地区/语言 |
| `kp` | `1`（严格）, `-1`（中等）, `-2`（关闭） | 安全搜索 |
| `df` | `d`（天）, `w`（周）, `m`（月）, `y`（年） | 时间筛选 |

### 3.4 直接请求示例（Python）

```python
import requests
from bs4 import BeautifulSoup

data = {"q": "Python programming"}
headers = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"}
response = requests.post(
    "https://html.duckduckgo.com/html/",
    data=data,
    headers=headers
)

soup = BeautifulSoup(response.text, "html.parser")
results = soup.select(".result__body")

for r in results:
    title_el = r.select_one(".result__title a")
    snippet_el = r.select_one(".result__snippet")
    if title_el:
        print(f"标题: {title_el.text.strip()}")
        print(f"URL: {title_el.get('href')}")
        print(f"摘要: {snippet_el.text.strip() if snippet_el else 'N/A'}")
        print("---")
```

---

## 四、最佳实践：使用 `ddgs` 第三方库

### 4.1 库简介

`ddgs`（原 `duckduckgo-search`）是目前最流行的 DuckDuckGo 搜索 Python 库，由开发者 deedy5 维护，GitHub 上拥有 2600+ Star，被 1100+ 其他仓库使用 [5]。该库封装了 HTML/Lite 端点的解析逻辑，并自动处理错误重试和备用后端切换。

### 4.2 安装

```bash
pip install ddgs
```

> 注意：旧版 `duckduckgo-search` 已更名为 `ddgs`，推荐使用新版本 [3]。

### 4.3 文本搜索

```python
from ddgs import DDGS

results = DDGS().text(
    keywords="Python编程教程",
    region="cn-zh",       # 地区：中国中文
    safesearch="moderate", # 安全搜索级别
    timelimit="y",         # 时间限制：y=年，m=月，w=周，d=天
    max_results=10         # 最大返回结果数
)

for r in results:
    print(f"标题: {r['title']}")
    print(f"链接: {r['href']}")
    print(f"摘要: {r['body']}")
    print("---")
```

### 4.4 图片搜索

```python
results = DDGS().images(
    keywords="自然风景",
    region="cn-zh",
    safesearch="off",
    color="color",           # 筛选图片颜色
    size="Large",            # 筛选图片尺寸
    max_results=20
)

for img in results:
    print(f"标题: {img['title']}")
    print(f"来源: {img['source']}")
    print(f"图片URL: {img['image']}")
    print(f"缩略图: {img['thumbnail']}")
    print("---")
```

### 4.5 新闻搜索

```python
results = DDGS().news(
    keywords="artificial intelligence",
    timelimit="w",           # 过去一周
    max_results=10
)
```

### 4.6 视频搜索

```python
results = DDGS().videos(
    keywords="机器学习",
    duration="medium",       # medium=4-20分钟
    max_results=10
)
```

### 4.7 使用代理

对于需要更高稳定性或突破频率限制的场景，可以配置代理：

```python
ddgs = DDGS(
    proxy="socks5h://127.0.0.1:9150",  # 支持 HTTP/HTTPS/SOCKS
    timeout=20
)
results = ddgs.text("query", max_results=50)
```

### 4.8 异常处理

```python
from ddgs import DDGS
from ddgs.exceptions import RatelimitException, TimeoutException

try:
    results = DDGS().text("Python", max_results=10)
except RatelimitException:
    print("请求频率过高，请稍后再试")
except TimeoutException:
    print("请求超时")
except Exception as e:
    print(f"搜索出错: {e}")
```

---

## 五、对接集成方案总结

### 5.1 各方案对比

| 方案 | 返回完整搜索结果 | 费用 | 认证 | 可靠性 | 推荐场景 |
|------|:---:|:---:|:---:|:---:|---------|
| **Instant Answer API** | ❌ | 免费 | 无 | 高 | 获取知识卡片、定义、计算结果 |
| **HTML/Lite 端点解析** | ✅ | 免费 | 无 | 中（有频率限制） | 个人项目、原型开发 |
| **`ddgs` 库** | ✅ | 免费 | 无 | 中（自动容错） | **大多数个人/教育项目首选** |
| **SerpApi**（第三方） | ✅ | 付费 | API Key | 高 | 生产环境、商业应用 |
| **Bright Data**（第三方） | ✅ | 付费 | API Key | 高 | 企业级大规模搜索需求 |

### 5.2 推荐集成路径

**个人项目/学习研究**：使用 `ddgs` 库，一行安装即可使用，支持文本、图片、新闻、视频多种搜索类型，内置异常处理和容错机制。

**生产环境/商业应用**：建议使用 SerpApi 或 Bright Data 等商业服务，它们提供稳定的 SLA、结构化 JSON 输出和更高的请求限额 [8][10]。虽然需要付费，但避免了被 IP 封锁的风险。

**仅需要即时回答**：直接调用 Instant Answer API（`api.duckduckgo.com`），零配置、零成本。

### 5.3 快速集成模板

```python
"""
DuckDuckGo 搜索集成示例
"""
from ddgs import DDGS
from typing import Optional

class DuckDuckGoSearcher:
    def __init__(self, proxy: Optional[str] = None):
        self.ddgs = DDGS(proxy=proxy)
    
    def search_web(self, query: str, max_results: int = 10) -> list:
        """网页搜索"""
        return list(self.ddgs.text(query, max_results=max_results))
    
    def search_images(self, query: str, max_results: int = 10) -> list:
        """图片搜索"""
        return list(self.ddgs.images(query, max_results=max_results))
    
    def search_news(self, query: str, max_results: int = 10) -> list:
        """新闻搜索"""
        return list(self.ddgs.news(query, max_results=max_results))
    
    def search_videos(self, query: str, max_results: int = 10) -> list:
        """视频搜索"""
        return list(self.ddgs.videos(query, max_results=max_results))


# 使用示例
searcher = DuckDuckGoSearcher()
results = searcher.search_web("DuckDuckGo API", max_results=5)
for r in results:
    print(f"{r['title']}: {r['href']}")
```

---

## 六、注意事项与法律考量

### 6.1 使用条款

根据 DuckDuckGo 的服务条款和可接受使用政策 [1][2]：
- 禁止干扰服务的完整性或性能
- 禁止转售服务中的任何部分
- 禁止未经授权访问服务

### 6.2 频率限制

DuckDuckGo 没有公开具体的频率限制数据，但社区实践经验表明：
- 每秒 1 个请求是相对安全的节奏
- 大量并发请求会触发 IP 临时封禁（返回 403）
- 高频使用建议配置代理轮换

### 6.3 免责声明

`ddgs` 等第三方库的文档明确指出，这些库**仅用于教育目的**，不应用于商业用途或任何违反 DuckDuckGo 服务条款的场景 [5]。

---

## 七、结论

DuckDuckGo 搜索 API 的使用方式取决于你的具体需求。如果需要获取知识面板类的即时回答，直接调用免费的 Instant Answer API 是最简单的方式。如果需要完整的网页搜索结果，`ddgs` 库提供了最便捷的 Python 集成方案，适合个人项目和原型开发。对于生产环境的商业应用，建议选择 SerpApi 或 Bright Data 等商业服务以获得稳定的服务质量。无论选择哪种方案，都应注意遵守 DuckDuckGo 的使用条款，合理控制请求频率。

---

### Sources

[1] DuckDuckGo Terms of Service: https://duckduckgo.com/terms
[2] DuckDuckGo Acceptable Use Policy: https://duckduckgo.com/acceptable-use
[3] ddgs PyPI (deedy5): https://pypi.org/project/ddgs/
[4] duckduckgo-search PyPI (deprecated): https://pypi.org/project/duckduckgo-search/
[5] ddgs GitHub Repository: https://github.com/deedy5/ddgs
[6] duckduckpy GitHub Repository: https://github.com/ivankliuk/duckduckpy
[7] duckduckgo-search-api PyPI: https://pypi.org/project/duckduckgo-search-api/
[8] SerpApi DuckDuckGo Search API: https://serpapi.com/duckduckgo-search-api
[9] SerpApi DuckDuckGo Light API: https://serpapi.com/duckduckgo-light-api
[10] Bright Data DuckDuckGo SERP API: https://brightdata.com/products/serp-api/duckduckgo-search
[11] Postman DuckDuckGo Instant Answer API Documentation: https://www.postman.com/api-evangelist/duckduckgo/documentation/i9r819s/duckduckgo-instant-answer-api
