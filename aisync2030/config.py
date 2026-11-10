# -*- coding: utf-8 -*-
"""AiSync2030 — Configuration hub: sources, taxonomy, entity lexicon, scoring weights.

Design principle: zero third-party dependencies (stdlib only). All sources and
rules are data-driven so the agent stays maintainable over time.

NOTE: Chinese terms that remain in keyword/entity lists are *detection patterns*
for Chinese-language sources, not UI text. All report output is English.
"""
from __future__ import annotations

AGENT_NAME = "AiSync2030"
AGENT_VERSION = "1.1.0"
AGENT_TAGLINE = "Realtime AI & Tech Intelligence — Daily Context Report"

# ---------------------------------------------------------------- Source registry
# authority: source credibility 0-1, used in the importance score
# region: global / cn / us / eu, used for coverage stats
RSS_SOURCES = [
    {"id": "openai", "name": "OpenAI Blog", "url": "https://openai.com/blog/rss.xml",
     "authority": 0.98, "region": "us", "kind": "rss"},
    {"id": "google_ai", "name": "Google AI Blog", "url": "https://blog.google/technology/ai/rss/",
     "authority": 0.96, "region": "us", "kind": "rss"},
    {"id": "techcrunch_ai", "name": "TechCrunch AI", "url": "https://techcrunch.com/category/artificial-intelligence/feed/",
     "authority": 0.84, "region": "us", "kind": "rss"},
    {"id": "theverge_ai", "name": "The Verge AI", "url": "https://www.theverge.com/rss/ai-artificial-intelligence/index.xml",
     "authority": 0.84, "region": "us", "kind": "atom"},
    {"id": "mit_tr", "name": "MIT Technology Review", "url": "https://www.technologyreview.com/feed/",
     "authority": 0.90, "region": "us", "kind": "rss"},
    {"id": "wired_ai", "name": "WIRED AI", "url": "https://www.wired.com/feed/tag/ai/latest/rss",
     "authority": 0.82, "region": "us", "kind": "rss"},
    {"id": "github_ai", "name": "GitHub Blog · AI/ML", "url": "https://github.blog/ai-and-ml/feed/",
     "authority": 0.80, "region": "us", "kind": "rss"},
    {"id": "deepmind", "name": "Google DeepMind", "url": "https://deepmind.google/blog/rss.xml",
     "authority": 0.96, "region": "eu", "kind": "rss"},
    {"id": "nvidia_blog", "name": "NVIDIA Blog", "url": "https://blogs.nvidia.com/feed/",
     "authority": 0.90, "region": "us", "kind": "rss"},
    {"id": "hf_blog", "name": "Hugging Face Blog", "url": "https://huggingface.co/blog/feed.xml",
     "authority": 0.86, "region": "global", "kind": "atom"},
    {"id": "venturebeat_ai", "name": "VentureBeat AI", "url": "https://venturebeat.com/category/ai/feed/",
     "authority": 0.78, "region": "us", "kind": "rss"},
    {"id": "arstechnica_ai", "name": "Ars Technica AI", "url": "https://arstechnica.com/ai/feed/",
     "authority": 0.82, "region": "us", "kind": "rss"},
]

# Google News RSS: realtime aggregation covering long-tail outlets and Chinese media.
# "when:1d" restricts results to the last 24 hours.
GOOGLE_NEWS_QUERIES = [
    ("\"artificial intelligence\" OR \"AI models\" when:1d", "global"),
    ("OpenAI OR Anthropic OR \"Google DeepMind\" when:1d", "global"),
    ("\"AI model\" OR \"model release\" OR \"open weights\" when:1d", "global"),
    ("\"AI agent\" OR agentic OR \"computer use\" when:1d", "global"),
    ("\"AI chip\" OR Nvidia OR GPU OR datacenter when:1d", "global"),
    ("\"AI funding\" OR \"AI acquisition\" OR \"AI IPO\" when:1d", "global"),
    ("\"AI regulation\" OR \"AI policy\" OR \"AI law\" when:1d", "global"),
    ("\"AI security\" OR vulnerability OR \"AI safety\" when:1d", "global"),
    ("\"AI research\" OR arXiv OR benchmark when:1d", "global"),
    ("人工智能 OR 大模型 OR 智能体 when:1d", "cn"),
    ("开源模型 OR 具身智能 OR 算力 when:1d", "cn"),
    ("AI 芯片 OR AI 融资 OR AI 监管 when:1d", "cn"),
]

HN_QUERIES = ["AI", "LLM", "OpenAI", "Claude", "agent", "GPU", "model release"]

ARXIV_QUERY = "cat:cs.AI OR cat:cs.CL OR cat:cs.LG OR cat:cs.CV"

# ---------------------------------------------------------------- Taxonomy
CATEGORIES = [
    {"id": "models", "label": "Frontier Models & Releases", "color": "#8b6cff",
     "kw": ["model release", "launch", "launches", "released", "unveil", "unveiled", "new model",
            "gpt", "claude", "gemini", "llama", "kimi", "deepseek", "qwen", "hunyuan", "grok",
            "frontier model", "flagship", "open weights", "open-weight", "参数", "发布模型",
            "大模型发布", "新一代模型", "version", "preview", "升级", "迭代"]},
    {"id": "research", "label": "Research & Papers", "color": "#4ea8ff",
     "kw": ["arxiv", "paper", "researchers", "study", "preprint", "benchmark", "evaluate",
            "training method", "architecture", "reasoning", "transformer", "circuit",
            "论文", "研究", "实验", "基准测试", "学术", "scientists", "findings", "dataset"]},
    {"id": "opensource", "label": "Open Source Ecosystem", "color": "#37c9a3",
     "kw": ["open source", "open-source", "open weights", "open-weight", "hugging face",
            "apache 2.0", "mit license", "github", "weights released", "download",
            "开源", "开放权重", "下载量", "生态共建", "衍生模型"]},
    {"id": "products", "label": "Products & Applications", "color": "#ffb454",
     "kw": ["app", "feature", "product", "tool", "assistant", "copilot", "workspace",
            "integration", "rollout", "users", "api", "pricing", "available now",
            "产品", "应用", "上线", "功能", "助手", "落地", "场景"]},
    {"id": "infra", "label": "Compute · Chips · Infrastructure", "color": "#ff7a7a",
     "kw": ["gpu", "chip", "nvidia", "tpu", "datacenter", "data centre", "data center",
            "compute", "power", "energy", "cluster", "cloud", "inference cost", "capacity",
            "算力", "芯片", "数据中心", "电力", "集群", "推理成本"]},
    {"id": "business", "label": "Capital & Business", "color": "#f278d0",
     "kw": ["funding", "raise", "valuation", "acquisition", "acquire", "ipo", "s-1",
            "revenue", "quarter", "billion", "million", "invest", "deal", "shares",
            "融资", "估值", "收购", "营收", "上市", "投资", "财报"]},
    {"id": "policy", "label": "Policy & Governance", "color": "#9bd45b",
     "kw": ["regulation", "policy", "law", "ban", "government", "senate", "congress",
            "eu ai act", "copyright", "robots.txt", "standard", "self-discipline",
            "治理", "监管", "法规", "立法", "峰会", "共识", "标准", "合规"]},
    {"id": "safety", "label": "Safety · Alignment · Risk", "color": "#ff8f5c",
     "kw": ["vulnerability", "vulnerabilities", "exploit", "exploits", "security", "safety",
            "alignment", "jailbreak", "attack", "breach", "patch", "risk", "misuse",
            "hallucination", "bug", "bugs", "flaw", "flaws", "cve", "privilege escalation",
            "lpe", "zero-day", "malware", "cybersecurity", "cyber", "hacking", "root exploit",
            "安全", "漏洞", "风险", "对齐", "攻击", "补丁"]},
    {"id": "robotics", "label": "Embodied AI & Robotics", "color": "#63d2e8",
     "kw": ["robot", "robotics", "embodied", "humanoid", "autonomous vehicle", "drone",
            "机器人", "具身智能", "人形", "自动驾驶", "灵波", "机械臂"]},
    {"id": "industry", "label": "Industry & Workforce", "color": "#c4a6ff",
     "kw": ["enterprise", "adoption", "workforce", "jobs", "productivity", "hiring",
            "engineers", "manufacturing", "factory", "industry", "spending",
            "产业", "就业", "生产力", "制造业", "工厂", "企业", "工程师"]},
]
CATEGORY_MAP = {c["id"]: c for c in CATEGORIES}
DEFAULT_CATEGORY = "industry"
# Title-level safety signals used to correct a story cluster's domain when the
# same event is reported with very different wording across outlets.
SAFETY_TITLE_TERMS = ["vulnerability", "vulnerabilities", "exploit", "exploits",
                      "privilege escalation", "cve", "bug", "bugs", "flaw", "flaws",
                      "zero-day", "malware", "breach", "patch", "hacking", "cybersecurity",
                      "漏洞", "攻击", "补丁"]

# ---------------------------------------------------------------- Entity lexicon
ENTITIES = {
    "OpenAI": ["openai", "chatgpt", "codex", "sora", "gpt-6", "gpt-5", "gpt-4", "sam altman"],
    "Anthropic": ["anthropic", "claude", "dario amodei"],
    "Google DeepMind": ["deepmind", "google ai", "gemini", "alphago", "isomorphic labs", "google"],
    "Meta AI": ["meta ai", "llama", "yann lecun", "meta platforms"],
    "NVIDIA": ["nvidia", "blackwell", "rubin", "h100", "gb200", "cuda", "英伟达"],
    "Microsoft": ["microsoft", "bing", "copilot", "azure ai", "github"],
    "Apple": ["apple", "apple intelligence", "siri"],
    "Amazon / AWS": ["amazon", "aws", "bedrock", "anthropic clause"],
    "xAI": ["xai", "grok", "elon musk"],
    "Mistral AI": ["mistral"],
    "Hugging Face": ["hugging face", "huggingface"],
    "Moonshot AI": ["moonshot", "kimi", "月之暗面"],
    "DeepSeek": ["deepseek", "深度求索"],
    "Alibaba / Qwen": ["alibaba", "qwen", "通义千问", "阿里"],
    "Tencent / Hunyuan": ["tencent", "hunyuan", "混元", "腾讯", "workbuddy", "hy4", "hy3"],
    "ByteDance": ["bytedance", "doubao", "豆包", "字节跳动", "axion"],
    "Z.ai / Zhipu": ["z.ai", "zhipu", "glm", "智谱"],
    "MiniMax": ["minimax", "m3"],
    "Baidu": ["baidu", "ernie", "文心", "百度"],
    "Huawei": ["huawei", "ascend", "昇腾", "华为"],
    "Cognition / Devin": ["cognition", "devin", "swe-2"],
    "Harvey": ["harvey"],
    "CrowdStrike": ["crowdstrike", "fiddler ai", "dreadnode"],
    "CoreWeave": ["coreweave", "hut 8"],
    "Menlo Ventures": ["menlo ventures"],
    "OpenRouter": ["openrouter"],
    "Scale AI": ["scale ai"],
    "Linux / OSS": ["linux kernel", "linux", "xen project", "patch the planet"],
    "Chinese Regulators": ["ndrc", "发改委", "网信办", "工信部", "basic ai law", "人工智能法"],
    "World Internet Conference": ["world internet conference", "wuzhen", "乌镇峰会", "世界互联网大会"],
    "Shanghai AI Lab": ["上海人工智能实验室", "shanghai ai lab"],
    "AMD / Intel": ["amd", "intel", "tsmc", "台积电"],
}

# High-weight entities (extra score when they appear in a headline)
HOT_ENTITIES = {"OpenAI", "Anthropic", "Google DeepMind", "NVIDIA", "Moonshot AI",
                "DeepSeek", "Tencent / Hunyuan", "Alibaba / Qwen", "Meta AI", "Microsoft"}

# ---------------------------------------------------------------- Signal words
SIGNAL_KEYWORDS = {
    # Strong signals: new releases, major deals, key numbers
    "launches": 6, "launch": 6, "released": 6, "release": 5, "unveils": 6,
    "announces": 5, "introduces": 5, "debut": 5, "ships": 5, "rolls out": 5,
    "open weights": 6, "open-source": 4, "open source": 4, "acquires": 6,
    "acquisition": 6, "raises": 5, "valuation": 5, "billion": 5, "trillion": 6,
    "record": 4, "first ever": 5, "breakthrough": 5, "state-of-the-art": 5,
    "sota": 4, "outperforms": 4, "beats": 3, "banned": 5, "ban": 4,
    "lawsuit": 4, "vulnerability": 5, "exploit": 5, "critical": 4,
    "发布": 6, "开源": 5, "收购": 6, "融资": 5, "突破": 5, "首次": 4,
    "超越": 4, "禁令": 5, "漏洞": 5, "万亿": 5, "亿": 3,
}
# Forward-looking / unconfirmed signals
WATCH_KEYWORDS = ["upcoming", "planned", "expected", "reportedly", "in talks", "rumor",
                  "rumour", "preview", "soon", "next-generation", "will launch", "proposed",
                  "尚未", "即将", "计划", "拟", "传闻", "预计", "预告", "next year", "by 2027"]
# Risk signals
RISK_KEYWORDS = ["bubble", "correction", "debt", "loss", "slowdown", "moratorium",
                 "restriction", "backlash", "security", "vulnerability", "exploit",
                 "lawsuit", "fraud", "risk", "concern", "crack", "质疑", "泡沫", "亏损",
                 "放缓", "限制", "反弹", "风险", "漏洞"]

# ---------------------------------------------------------------- Relevance gate
# Google News fuzzy matching pulls in unrelated press releases (health, commodity
# indices...), so the news channel must pass a title-level AI/tech relevance test.
# rss / hn / arxiv come from targeted sources and are trusted by design.
CORE_STRONG = [
    "ai", "a.i.", "artificial intelligence", "llm", "llms", "large language model",
    "gpt", "chatgpt", "claude", "gemini", "openai", "anthropic", "deepmind", "nvidia",
    "copilot", "hugging face", "huggingface", "transformer", "generative ai", "genai",
    "machine learning", "deep learning", "neural network", "agentic", "ai agent",
    "superintelligence", "agi", "chatbot", "codex", "devin", "openrouter", "tpu",
    "moonshot", "deepseek", "qwen", "llama", "mistral", "grok", "sora", "nemotron",
    "人工智能", "大模型", "智能体", "算力", "具身智能", "生成式", "大语言模型",
    "深度学习", "机器学习", "开源模型", "推理模型", "多模态", "预训练", "神经网络",
]
CORE_WEAK = [
    "model", "models", "robot", "robotics", "gpu", "chip", "chips", "datacenter",
    "data center", "data centre", "algorithm", "benchmark", "token", "tokens",
    "prompt", "inference", "training", "autonomous", "semiconductor", "computer use",
    "模型", "芯片", "机器人", "算法", "训练", "推理", "开源", "参数", "数据集", "基准",
]
# Obvious low-value / unrelated press-release markers
NOISE_PATTERNS = [
    "well-being", "wellness", "cheese", "price index", "magic quadrant",
    "named a visionary", "company announcement", "press release", "newswire",
    "beauty", "fashion week", "horoscope", "recipe", "football match", "lottery",
]

# Retail stock-tip listicles are not AI/tech reporting, even when they name a
# chipmaker. These are dropped unconditionally (see context.is_relevant).
HARD_NOISE_PATTERNS = [
    "i'd buy", "i would buy", "stocks i'd buy", "stocks to buy", "should you buy",
    "is a buy", "buy the dip", "price target", "best stocks", "stock picks",
    "top stocks", "buy now", "beat the market", "stocks under", "dividend stock",
    "chip stocks", "millionaire", "retire rich",
]

# ---------------------------------------------------------------- Language policy
# The UI, report copy, analysis and logs are English. Chinese-language Google
# News queries are still collected (they improve coverage of Chinese AI
# activity), but their original headlines are Chinese. By default those items
# are excluded from the delivered report so the dashboard is fully English.
# Set this to True to keep verbatim Chinese source headlines for full coverage.
INCLUDE_CJK_HEADLINES = False

# ---------------------------------------------------------------- Scoring weights
WEIGHTS = {
    "authority": 22.0,        # source credibility
    "corroboration": 9.0,     # per independent source
    "entity": 4.0,            # per high-weight entity
    "signal": 2.2,            # per signal-keyword hit
    "recency": 12.0,          # time freshness (linear decay)
    "engagement": 9.0,        # community heat (log scale)
    "novelty": 5.0,           # first sighting
    "continuity": 3.0,        # multi-day tracking
}
MAX_SCORE_CAP = 100.0

# ---------------------------------------------------------------- Runtime
DEFAULT_HOURS = 30
MAX_PER_SOURCE = 40
HTTP_TIMEOUT = 20
MAX_WORKERS = 12
USER_AGENT = "AiSync2030/1.0 (+daily AI intelligence report; contact: local)"
