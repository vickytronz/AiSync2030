# -*- coding: utf-8 -*-
"""BOT RADAR — Configuration hub: Global Tech + 3D, VFX & Tech sources, taxonomy, entities, weights.

Design principle: zero third-party dependencies (stdlib only). All sources and
rules are data-driven so the agent stays maintainable over time.

NOTE: Chinese terms that remain in keyword/entity lists are *detection patterns*
for Chinese-language sources, not UI text. All report output is English.
"""
from __future__ import annotations

AGENT_NAME = "BOT RADAR"
AGENT_VERSION = "1.2"
AGENT_TAGLINE = "Realtime Global Tech & 3D, VFX & Tech AI Intelligence — Daily Context Report"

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
USER_AGENT = "BOT-RADAR/1.2 (+daily AI & VFX intelligence report; contact: local)"

# ================================================================
# 3D, VFX & TECH STREAM CONFIGURATION
# ================================================================
VFX_DEFAULT_HOURS = 168  # 7-day rolling window for studio journals & arXiv cs.GR

# Live-verified RSS & Atom channels for 3D, VFX, Animation, Compositing & Neural Rendering
VFX_RSS_SOURCES = [
    # Trusted VFX / CG-native channels (kept unconditionally after hard-noise check)
    {"id": "fxguide", "name": "fxguide", "url": "https://www.fxguide.com/feed/",
     "authority": 0.95, "region": "global", "kind": "rss", "trusted_vfx": True},
    {"id": "befores_afters", "name": "befores & afters", "url": "https://beforesandafters.com/feed/",
     "authority": 0.94, "region": "global", "kind": "rss", "trusted_vfx": True},
    {"id": "vfxvoice", "name": "VFX Voice (VES)", "url": "https://www.vfxvoice.com/feed/",
     "authority": 0.93, "region": "global", "kind": "rss", "trusted_vfx": True},
    {"id": "siggraph_blog", "name": "ACM SIGGRAPH Blog", "url": "https://blog.siggraph.org/feed/",
     "authority": 0.95, "region": "global", "kind": "rss", "trusted_vfx": True},
    {"id": "comfy_blog", "name": "ComfyUI Blog", "url": "https://blog.comfy.org/feed/",
     "authority": 0.92, "region": "global", "kind": "rss", "trusted_vfx": True},
    {"id": "cgpress", "name": "CGPress", "url": "https://cgpress.org/feed",
     "authority": 0.88, "region": "global", "kind": "rss", "trusted_vfx": True},
    {"id": "blender_news", "name": "Blender.org News", "url": "https://www.blender.org/feed/",
     "authority": 0.92, "region": "global", "kind": "rss", "trusted_vfx": True},
    {"id": "blender_dev", "name": "Blender Developers Blog", "url": "https://code.blender.org/feed/",
     "authority": 0.94, "region": "global", "kind": "rss", "trusted_vfx": True},
    {"id": "blendernation", "name": "BlenderNation", "url": "https://www.blendernation.com/feed/",
     "authority": 0.80, "region": "global", "kind": "rss", "trusted_vfx": True},
    {"id": "reallusion", "name": "Reallusion Magazine", "url": "https://magazine.reallusion.com/feed/",
     "authority": 0.82, "region": "global", "kind": "rss", "trusted_vfx": True},
    {"id": "postperspective", "name": "postPerspective", "url": "https://postperspective.com/feed/",
     "authority": 0.86, "region": "global", "kind": "rss", "trusted_vfx": True},
    {"id": "godot_news", "name": "Godot Engine News", "url": "https://godotengine.org/rss.xml",
     "authority": 0.84, "region": "global", "kind": "rss", "trusted_vfx": True},
    # Broad CG / Film / Game / GPU channels (filtered via is_vfx_relevant)
    {"id": "80level", "name": "80 Level", "url": "https://80.lv/feed/",
     "authority": 0.88, "region": "global", "kind": "rss", "trusted_vfx": False},
    {"id": "cartoonbrew", "name": "Cartoon Brew", "url": "https://www.cartoonbrew.com/feed",
     "authority": 0.86, "region": "global", "kind": "rss", "trusted_vfx": False},
    {"id": "awn", "name": "Animation World Network", "url": "https://www.awn.com/rss.xml",
     "authority": 0.85, "region": "global", "kind": "rss", "trusted_vfx": False},
    {"id": "provideocoalition", "name": "ProVideo Coalition", "url": "https://www.provideocoalition.com/feed/",
     "authority": 0.85, "region": "global", "kind": "rss", "trusted_vfx": False},
    {"id": "cined", "name": "CineD", "url": "https://www.cined.com/feed/",
     "authority": 0.82, "region": "global", "kind": "rss", "trusted_vfx": False},
    {"id": "nvidia_dev", "name": "NVIDIA Technical Blog", "url": "https://developer.nvidia.com/blog/feed/",
     "authority": 0.92, "region": "global", "kind": "rss", "trusted_vfx": False},
    {"id": "unity_blog", "name": "Unity Blog", "url": "https://blog.unity.com/feed",
     "authority": 0.84, "region": "global", "kind": "rss", "trusted_vfx": False},
]
VFX_TRUSTED_RSS_IDS = {s["id"] for s in VFX_RSS_SOURCES if s.get("trusted_vfx")}

# Live-verified tight English Google News queries for 3D, VFX, Animation, Gen-Video & Compositing
VFX_GOOGLE_NEWS_QUERIES = [
    ('"Gaussian Splatting" OR "3D Gaussian" OR "text-to-3D" OR "image-to-3D" OR "AI 3D" when:7d', "global"),
    ('"VFX" AI OR "visual effects" AI OR "neural rendering" OR "AI relighting" when:7d', "global"),
    ('"AI animation" OR "motion capture" AI OR "digital human" OR "Audio2Face" when:7d', "global"),
    ('"Runway" AI video OR "Kling AI" OR "OpenAI Sora" OR "Google Veo" OR "Luma Dream Machine" OR "World Labs" when:7d', "global"),
    ('"generative video" OR "video generation" AI OR "world model" 3D OR "diffusion video" when:7d', "global"),
    ('"ComfyUI" OR "Stable Diffusion" OR "Black Forest Labs" OR "ControlNet" OR "Midjourney" when:7d', "global"),
    ('("Foundry Nuke" OR "SideFX Houdini" OR "Blender" OR "Unreal Engine" OR "Autodesk Maya" OR "DaVinci Resolve") AI when:7d', "global"),
    ('"AI rotoscoping" OR "VFX compositing" OR "OpenUSD" OR "NVIDIA Omniverse" OR "SIGGRAPH" OR "virtual production" AI when:7d', "global"),
]

VFX_HN_QUERIES = [
    "Gaussian Splatting", "Blender", "3D generation", "ComfyUI",
    "Unreal Engine", "shader", "video generation", "VFX", "OpenUSD", "Houdini",
]

VFX_ARXIV_QUERY = (
    "cat:cs.GR OR (cat:cs.CV AND ("
    "ti:3D OR ti:Gaussian OR ti:Video OR ti:Mesh OR ti:Avatar OR ti:Motion OR "
    "ti:Relighting OR ti:Animation OR ti:Compositing OR ti:Inpainting OR ti:Rendering OR ti:VFX))"
)

# 6 studio-calibrated 3D, VFX & Tech disciplines
VFX_CATEGORIES = [
    {
        "id": "geometry3d",
        "label": "3D & Neural Geometry",
        "color": "#38bdf8",
        "kw": [
            "gaussian splatting", "3dgs", "4dgs", "4d gaussian", "nerf", "neural radiance",
            "text-to-3d", "image-to-3d", "3d generation", "generative 3d", "mesh", "retopology",
            "quad mesh", "uv unwrap", "pbr", "material generation", "photogrammetry", "trellis",
            "hunyuan3d", "meshy", "tripo", "rodin", "point cloud", "signed distance", "sdf",
            "nerfstudio", "radiance field", "3d asset", "asset generation", "normal map",
            "displacement", "geometry", "textured mesh", "3d reconstruction",
        ],
    },
    {
        "id": "vfx_sim",
        "label": "VFX, Simulation & Neural Render",
        "color": "#2dd4bf",
        "kw": [
            "vfx", "visual effects", "neural rendering", "path tracing", "ray tracing",
            "denoiser", "optix", "dlss", "neural shading", "neural texture", "houdini",
            "fluid simulation", "pyro", "destruction", "crowd sim", "vellum", "flip",
            "physics simulation", "differentiable rendering", "volume", "volumetric",
            "neural physics", "particle", "karma", "arnold", "redshift", "renderman",
            "cycles", "relighting", "neural lighting", "hdr", "ibl", "lookdev",
        ],
    },
    {
        "id": "animation",
        "label": "Animation, Rigging & Digital Humans",
        "color": "#f59e0b",
        "kw": [
            "animation", "keyframe", "in-between", "inbetween", "rigging", "auto-rig",
            "skinning", "motion capture", "mocap", "markerless", "pose estimation",
            "digital human", "metahuman", "facial animation", "lip sync", "lipsync",
            "audio2face", "blendshape", "retargeting", "text-to-motion", "character animation",
            "avatar", "cloth sim", "hair sim", "muscle sim", "cascadeur", "wonder studio",
            "move.ai", "kinetix", "control rig", "locomotion",
        ],
    },
    {
        "id": "gen_media",
        "label": "Generative Video, Image & World Models",
        "color": "#fb7185",
        "kw": [
            "generative video", "video generation", "text-to-video", "image-to-video",
            "video-to-video", "world model", "world labs", "sora", "veo", "runway",
            "gen-3", "gen-4", "kling", "luma", "dream machine", "hailuo", "minimax",
            "wan2", "hunyuan video", "mochi", "cogvideo", "seedance", "flux",
            "black forest labs", "stable diffusion", "sdxl", "sd3", "midjourney",
            "comfyui", "controlnet", "ip-adapter", "lora", "storyboard", "previs",
            "concept art", "camera control", "consistent character", "temporal consistency",
            "diffusion", "flow matching",
        ],
    },
    {
        "id": "compositing",
        "label": "Compositing, Roto, Cleanup & Color",
        "color": "#34d399",
        "kw": [
            "compositing", "rotoscoping", "roto", "matting", "alpha matte", "keying",
            "greenscreen", "cleanplate", "clean plate", "wire removal", "inpainting",
            "video inpainting", "object removal", "depth estimation", "depth map", "z-depth",
            "optical flow", "copycat", "nuke", "flame", "fusion", "after effects",
            "natron", "segment anything", "sam 2", "sam2", "tracking", "matchmove",
            "camera tracking", "color grading", "aces", "ocio", "hdr conversion",
            "sdr to hdr", "super resolution", "upscaling", "deblur", "de-aging",
            "face swap", "aov", "relight",
        ],
    },
    {
        "id": "pipeline_dcc",
        "label": "Pipeline, DCCs & Real-Time Tech",
        "color": "#fb923c",
        "kw": [
            "openusd", "usd", "materialx", "omniverse", "hydra", "blender", "unreal engine",
            "ue5", "ue6", "unity", "godot", "maya", "3ds max", "zbrush", "cinema 4d",
            "substance", "marvelous designer", "davinci resolve", "virtual production",
            "led volume", "icvfx", "pipeline", "shotgrid", "flow production tracking",
            "ftrack", "kitsu", "render farm", "deadline", "openexr", "alembic",
            "vulkan", "webgpu", "nanite", "lumen", "c2pa", "content credentials",
            "siggraph", "foundry", "sidefx", "autodesk", "maxon", "chaos", "v-ray",
            "corona", "blackmagic", "nim", "tensorrt", "vram", "studio",
        ],
    },
]
VFX_CATEGORY_MAP = {c["id"]: c for c in VFX_CATEGORIES}
VFX_DEFAULT_CATEGORY = "pipeline_dcc"

VFX_ENTITIES = {
    "Blender": ["blender", "cycles", "eevee", "grease pencil", "blender foundation"],
    "Foundry Nuke": ["nuke", "copycat", "foundry", "katana", "mari", "cara vr"],
    "SideFX Houdini": ["houdini", "sidefx", "solaris", "karma", "pdg", "copernicus"],
    "Unreal Engine": ["unreal engine", "ue5", "ue6", "epic games", "nanite", "lumen", "metahuman", "realityscan"],
    "Autodesk": ["autodesk", "maya", "3ds max", "arnold", "flame", "flow production tracking", "shotgrid", "wonder dynamics", "wonder studio"],
    "NVIDIA": ["nvidia", "omniverse", "dlss", "optix", "audio2face", "cosmos", "edify", "fVDB", "fvdb", "ace", "tensorrt", "rtx"],
    "ComfyUI": ["comfyui", "comfy org", "comfy"],
    "Black Forest Labs": ["black forest labs", "flux"],
    "Runway": ["runway", "gen-3", "gen-4", "act-one", "frames"],
    "OpenAI Sora": ["sora"],
    "Google Veo / Genie": ["veo", "genie", "imagen", "lumiere", "deepmind"],
    "Kling AI": ["kling", "kuaishou"],
    "Luma AI": ["luma", "dream machine", "ray 2", "ray2", "genie 3d"],
    "World Labs": ["world labs", "fei-fei li", "marble"],
    "Stability AI": ["stability ai", "stable diffusion", "sdxl", "sd3", "sv3d", "stable virtual camera"],
    "Midjourney": ["midjourney"],
    "Adobe": ["adobe", "firefly", "after effects", "substance 3d", "premiere", "frame.io"],
    "Blackmagic Design": ["blackmagic", "davinci resolve", "fusion"],
    "Maxon / Chaos": ["maxon", "cinema 4d", "redshift", "zbrush", "chaos", "v-ray", "corona"],
    "Pixar / OpenUSD": ["openusd", "usd", "pixar", "renderman", "materialx", "aousd"],
    "Meta / SAM": ["segment anything", "sam 2", "sam2", "sapiens", "movie gen"],
    "Tencent Hunyuan3D": ["hunyuan3d", "hunyuan video", "hunyuan-3d"],
    "Meshy / Tripo / Rodin": ["meshy", "tripo", "tripo3d", "hyper3d", "rodin", "deemos", "neural4d"],
    "3D Gaussian Splatting": ["gaussian splatting", "3dgs", "4dgs", "4d gaussian", "nerfstudio", "gsplat", "postshot", "jawset"],
    "Kling / Wan / Hailuo": ["wan2", "wan 2", "hailuo", "minimax", "seedance", "vidu"],
    "Reallusion / Cascadeur": ["reallusion", "iclone", "character creator", "cascadeur", "move.ai", "rokoko"],
    "SIGGRAPH / VES": ["siggraph", "ves", "visual effects society", "aswf", "academy software foundation"],
    "Godot / Unity": ["godot", "unity"],
    "ILM / Wētā / Sony": ["ilm", "industrial light", "weta", "wētā", "sony pictures imageworks", "framestore", "dneg", "mpc", "digital domain", "bot vfx"],
    "Lightricks / Pika": ["pika", "lightricks", "ltx"],
}

VFX_HOT_ENTITIES = {
    "Foundry Nuke", "SideFX Houdini", "Blender", "Unreal Engine", "NVIDIA",
    "ComfyUI", "Black Forest Labs", "Runway", "OpenAI Sora", "Google Veo / Genie",
    "3D Gaussian Splatting", "Pixar / OpenUSD", "World Labs", "Adobe", "Autodesk",
}

VFX_CORE_STRONG = [
    "vfx", "visual effects", "3dgs", "4dgs", "gaussian splatting", "3d gaussian",
    "nerf", "neural radiance", "neural rendering", "neural shading", "neural texture",
    "text-to-3d", "image-to-3d", "generative 3d", "3d generation", "3d asset",
    "text-to-video", "image-to-video", "generative video", "video generation",
    "world model", "ai animation", "character animation", "facial animation",
    "motion capture", "mocap", "markerless mocap", "digital human", "metahuman",
    "audio2face", "auto-rig", "rigging", "retopology", "rotoscoping", "roto",
    "compositing", "vfx compositing", "nuke", "copycat", "houdini", "sidefx",
    "blender", "unreal engine", "maya", "cinema 4d", "zbrush", "davinci resolve",
    "after effects", "substance 3d", "comfyui", "stable diffusion", "black forest labs",
    "controlnet", "sora", "veo", "runway", "kling", "luma", "dream machine",
    "world labs", "hunyuan3d", "meshy", "tripo", "rodin", "openusd", "omniverse",
    "materialx", "renderman", "arnold", "redshift", "siggraph", "virtual production",
    "icvfx", "relighting", "neural relighting", "inpainting", "depth estimation",
    "optical flow", "alpha matte", "matting", "cleanplate", "clean plate",
    "path tracing", "ray tracing", "dlss", "optix", "shader", "pbr",
]

VFX_CORE_WEAK = [
    "3d", "mesh", "texture", "render", "rendering", "animation", "lighting",
    "simulation", "cloth", "fluid", "volumetric", "photogrammetry", "avatar",
    "keyframe", "pipeline", "usd", "vulkan", "webgpu", "upscaling", "diffusion",
    "storyboard", "previs", "cinema", "film", "camera", "video", "image",
]

VFX_HARD_NOISE_PATTERNS = [
    # Aviation / geography false positives for "runway"
    "airport", "airline", "flight", "aircraft", "plane", "collide", "collision",
    "moose", "boeing", "airbus", "faa ", "tarmac", "landing gear",
    # Sports / finance / general news false positives for "flux" / "luma" / "pipeline"
    "seahawks", "nfl", "nba", "espn", "quarterback", "running back",
    "nasdaq", "s&p 500", "stock market", "stocks mixed", "carbon mapping",
    "land use", "idaho legislators", "state controller", "midterm election",
    # Medical / clinical false positives for "3D" / "compositing" / "body shape" / "rendering"
    "ct-derived", "body composition", "clinical", "radiology", "mri ", "tumor",
    "cancer", "surgical", "patient", "diagnosis", "biomarker", "medical imaging",
    "pathology", "orthopedic", "ultrasound", "ecg ",
    # Autonomous driving / robotics LiDAR noise from arXiv
    "autonomous driving", "lidar outlier", "traffic sign", "pedestrian detection",
    "lane detection", "self-driving", "ego-vehicle",
    # Consumer phone / SEO listicle / non-CG LLM false positives
    "best ai music video", "best ai video", "top 11 ai", "9 best ai",
    "video ad generator", "for performance marketing", "prompts for midjourney",
    "mate 90", "iphone ", "galaxy s", "airpods", "earbuds",
    "free skill file", "crypto", "bitcoin", "real estate",
    "flung 8b", "language model", "text model", "language flow model", "blender for llms",
]

# 7 Ordered Studio Pipeline Stages for the interactive SVG Pipeline Map
VFX_PIPELINE_STAGES = [
    {
        "id": "previs",
        "short": "Previs & Lookdev",
        "label": "Concept, Storyboard & Previs",
        "verdict": "ADOPT NOW",
        "tools": ["ComfyUI + FLUX", "Runway / Veo / Kling", "Unreal Sequencer", "Midjourney"],
        "kw": ["storyboard", "concept art", "previs", "pitchvis", "lookdev", "moodboard",
               "camera block", "world model", "runway", "veo", "kling", "sora", "flux",
               "midjourney", "comfyui"],
        "artist": "Rapidly iterate moodboards, camera blocking, and color keys with ControlNet / IP-Adapter depth passes locked to rough geo.",
        "supervisor": "Use gen-video beats for editorial timing and client sign-off early, while enforcing clean reference plates separate from shot plates.",
        "tech_head": "Deploy local ComfyUI + FLUX node graphs behind studio SSO with C2PA provenance logging so concept assets stay off public clouds.",
        "bottleneck": "Prompt drift across shots and non-deterministic framing until camera trajectories are constrained via 3D depth/pose.",
    },
    {
        "id": "assets",
        "short": "3D Assets & Geo",
        "label": "Modeling, 3DGS & Texturing",
        "verdict": "PILOT",
        "tools": ["Hunyuan3D / Trellis", "Meshy / Tripo", "3D Gaussian Splatting", "Substance 3D"],
        "kw": ["text-to-3d", "image-to-3d", "3d generation", "mesh", "retopology",
               "uv unwrap", "gaussian splatting", "3dgs", "photogrammetry", "pbr",
               "material", "texture", "trellis", "hunyuan3d", "meshy", "tripo", "rodin"],
        "artist": "Accelerate background props, kitbash variations, and PBR tiling maps; hero assets still need clean quad edge-flow and hand UV polish.",
        "supervisor": "Tier asset specs strictly: allow AI meshes / 3DGS for mid-ground & set extensions, forbid un-retopologized triangles on deforming heroes.",
        "tech_head": "Build USD ingest validators checking manifold topology, UDIM layout, linear albedo/roughness spaces, and 3DGS-to-mesh fallback.",
        "bottleneck": "Baked-in lighting in generated textures, messy triangle soup, and lack of layered PBR maps for close-up hero inspection.",
    },
    {
        "id": "animation",
        "short": "Anim & Rigging",
        "label": "Rigging, Mocap & Digital Humans",
        "verdict": "PILOT",
        "tools": ["Audio2Face", "Wonder Studio", "Move.ai / Rokoko", "Cascadeur / MetaHuman"],
        "kw": ["animation", "rigging", "auto-rig", "mocap", "motion capture", "markerless",
               "digital human", "metahuman", "audio2face", "lip sync", "facial",
               "blendshape", "retargeting", "in-between", "cascadeur", "avatar", "pose"],
        "artist": "Use markerless video mocap and AI physics-assisted posing to build strong first-pass blocking before hand-animating subtle acting.",
        "supervisor": "Validate foot-locking, eye-line fidelity, and FACS blendshape weight isolation early so lip-sync passes don't fight dialogue nuance.",
        "tech_head": "Standardize USD Skel / FBX retargeting rigs and run Audio2Face microservices locally for multi-language episodic dubbing pipelines.",
        "bottleneck": "Foot sliding, finger interpenetration, and uncanny micro-expressions in hero close-ups requiring animator cleanup.",
    },
    {
        "id": "fx_sim",
        "short": "FX & Simulation",
        "label": "Simulations, Surrogates & Procedural AI",
        "verdict": "WATCH",
        "tools": ["Houdini + Copernicus", "NVIDIA fVDB", "Neural Physics", "PDG / TOPs"],
        "kw": ["houdini", "simulation", "fluid", "pyro", "destruction", "cloth", "vellum",
               "hair", "crowd", "physics", "fvdb", "volume", "volumetric", "particle", "sim"],
        "artist": "Lean on AI-assisted Houdini VEX/Python copilots and ML cloth/deformer surrogates to cut iteration wait times between art-direction notes.",
        "supervisor": "Keep hero hero-destruction and pyro art-directed via deterministic Houdini caches; test neural surrogates only on secondary crowds/cloth.",
        "tech_head": "Benchmark GPU memory footprint of neural sim surrogates vs OpenVDB/fVDB farm costs before replacing deterministic solvers.",
        "bottleneck": "Temporal instability and art-directability gaps when trying to match exact director curve-driven timing notes.",
    },
    {
        "id": "lighting",
        "short": "Lighting & Render",
        "label": "Neural Rendering, Relighting & Denoising",
        "verdict": "ADOPT NOW",
        "tools": ["OptiX / OIDN", "DLSS Ray Reconstruction", "Neural Relighting", "Unreal Lumen"],
        "kw": ["rendering", "neural rendering", "path tracing", "ray tracing", "denoiser",
               "optix", "dlss", "relight", "relighting", "lumen", "nanite", "karma",
               "cycles", "arnold", "redshift", "renderman", "shader", "ibl"],
        "artist": "Use AI denoisers and neural viewport previews for real-time interactive lookdev; always verify final beauty vs raw variance AOVs.",
        "supervisor": "Mandate temporal denoiser validation on fine hair, foliage, and motion-blurred sparks to eliminate boiling across frame ranges.",
        "tech_head": "Roll out NVIDIA OptiX / OpenImageDenoise 2.x across farm nodes to cut render-farm sample counts 30-50% with strict AOV QC.",
        "bottleneck": "Temporal shimmer ('boiling') in fine sub-pixel speculars and volumetric motion blur at aggressive sample reductions.",
    },
    {
        "id": "compositing",
        "short": "Comp & Cleanup",
        "label": "Rotoscoping, Paint, Matting & Color",
        "verdict": "ADOPT NOW",
        "tools": ["Nuke CopyCat / AIR", "SAM 2 / Matte AI", "DaVinci Resolve Neural", "ACES / OCIO"],
        "kw": ["compositing", "rotoscoping", "roto", "matting", "alpha matte", "keying",
               "cleanplate", "wire removal", "inpainting", "object removal", "depth",
               "optical flow", "copycat", "nuke", "flame", "sam 2", "sam2", "matchmove",
               "color grading", "aces", "ocio", "upscaling", "hdr"],
        "artist": "Train shot-specific CopyCat networks on 5-15 hero frames for tricky motion-blur roto, rig removal, and de-aging cleanup passes.",
        "supervisor": "Require strict ACEScg 32-bit float plate fidelity: check edge premultiplication, film grain re-synthesis, and zero hallucinated detail.",
        "tech_head": "Package vetted ONNX/TorchScript CatFile models inside Nuke gizmos with shot-tracker hooks and reproducible GPU inference containers.",
        "bottleneck": "8-bit/sRGB clamping in third-party gen-tools breaks ACES linear dynamic range unless wrapped in OCIO color transforms.",
    },
    {
        "id": "delivery_pipeline",
        "short": "Pipeline & DI",
        "label": "OpenUSD, Render Ops, C2PA & Review",
        "verdict": "ADOPT NOW",
        "tools": ["OpenUSD / Hydra", "NVIDIA Omniverse", "ShotGrid / Kitsu", "C2PA"],
        "kw": ["openusd", "usd", "materialx", "omniverse", "hydra", "pipeline", "shotgrid",
               "kitsu", "ftrack", "render farm", "deadline", "c2pa", "content credentials",
               "openexr", "alembic", "virtual production", "icvfx", "studio"],
        "artist": "Work cleanly inside standardized USD asset schemas and automated QC publishes so upstream changes propagate without manual re-wiring.",
        "supervisor": "Enforce clear lineage tags distinguishing live plate, CG render, and AI-synthesized pixels during dailies and client turnovers.",
        "tech_head": "Unify cross-DCC data via OpenUSD + MaterialX, pair local inference queues with farm schedulers, and maintain legal/IP audit trails.",
        "bottleneck": "Fragmented Python/CUDA dependencies across DCC versions (Nuke, Houdini, Maya, Blender) creating studio IT deployment friction.",
    },
]

# 12 Capability Nodes for the 2D Production Readiness Quadrant SVG (x=Maturity 0-100, y=Impact 0-100)
VFX_RADAR_CAPABILITIES = [
    {"id": "ai_denoise", "label": "AI Render Denoising (OptiX/OIDN)", "short": "AI Denoisers",
     "x": 92, "y": 68, "category": "vfx_sim", "verdict": "ADOPT NOW",
     "kw": ["denoiser", "optix", "oidn", "dlss", "ray reconstruction", "path tracing"],
     "summary": "Standardized across Cycles, Arnold, Karma, RenderMan, and Nuke; cuts ray-tracing farm cost 30-50% when validated against fine hair/volumetric temporal stability."},
    {"id": "nuke_copycat", "label": "Shot-Trained Comp ML (CopyCat / Roto / Matte)", "short": "Comp ML & Roto",
     "x": 89, "y": 90, "category": "compositing", "verdict": "ADOPT NOW",
     "kw": ["copycat", "rotoscoping", "roto", "matting", "alpha matte", "sam 2", "sam2", "nuke"],
     "summary": "Highest-ROI studio AI pattern: artists train compact models on 5-15 hero frames inside Nuke/Flame to automate tricky roto, paint, and rig cleanup in 32-bit float."},
    {"id": "previs_gen", "label": "Controlled Concept & Storyboard Gen (FLUX/ComfyUI)", "short": "Controlled Previs",
     "x": 83, "y": 54, "category": "gen_media", "verdict": "ADOPT NOW",
     "kw": ["comfyui", "flux", "controlnet", "storyboard", "concept art", "ip-adapter"],
     "summary": "Production staple in art departments and pitchvis when locked with ControlNet depth/pose passes and executed locally with studio LoRAs."},
    {"id": "depth_flow", "label": "AI Depth, Optical Flow & Cleanplate Inpainting", "short": "Depth & Cleanup",
     "x": 78, "y": 76, "category": "compositing", "verdict": "ADOPT NOW",
     "kw": ["depth estimation", "depth map", "optical flow", "inpainting", "cleanplate", "wire removal"],
     "summary": "Monocular depth priors and temporal video inpainting sharply reduce paint/prep turnaround, provided high-frequency plate grain is preserved."},
    {"id": "openusd_omni", "label": "OpenUSD + Neural Scene Pipelines", "short": "OpenUSD + Neural",
     "x": 71, "y": 60, "category": "pipeline_dcc", "verdict": "ADOPT NOW",
     "kw": ["openusd", "usd", "materialx", "omniverse", "hydra"],
     "summary": "Unifying interchange layer connecting Houdini, Maya, Blender, Unreal, and neural scene representations (3DGS/NeRF) in multi-vendor pipelines."},
    {"id": "markerless_mocap", "label": "Markerless Video Mocap & Facial Audio2Face", "short": "Mocap & Face AI",
     "x": 64, "y": 42, "category": "animation", "verdict": "PILOT",
     "kw": ["markerless", "motion capture", "mocap", "audio2face", "facial", "lip sync", "wonder studio"],
     "summary": "Strong for previs, background crowds, and multi-language dubbing; hero dialogue performances still require blendshape polish by senior animators."},
    {"id": "gsplat_vfx", "label": "3D Gaussian Splatting (3DGS) Set Extensions", "short": "3DGS Environments",
     "x": 61, "y": 82, "category": "geometry3d", "verdict": "PILOT",
     "kw": ["gaussian splatting", "3dgs", "radiance field", "nerfstudio", "postshot"],
     "summary": "Fast photoreal environment capture & virtual production backdrops; active industry push on relighting, shadows, and native USD/Nuke/Unreal compositing."},
    {"id": "gen_video_shots", "label": "Generative Video Models (Sora / Veo / Runway / Kling)", "short": "Gen-Video Shots",
     "x": 50, "y": 91, "category": "gen_media", "verdict": "PILOT",
     "kw": ["generative video", "video generation", "sora", "veo", "runway", "kling", "luma", "wan2"],
     "summary": "Rapidly improving camera control and 1080p/4K temporal coherence; high value for previs, backgrounds, and stylized elements; ACES/EXR gaps persist for hero shots."},
    {"id": "gen_3d_assets", "label": "Text/Image-to-3D Mesh & PBR Material Gen", "short": "Gen-3D Assets",
     "x": 48, "y": 62, "category": "geometry3d", "verdict": "PILOT",
     "kw": ["text-to-3d", "image-to-3d", "hunyuan3d", "trellis", "meshy", "tripo", "rodin", "pbr"],
     "summary": "Minutes-scale proxy and background asset creation with improving quad topology and PBR maps; still needs lookdev harmonization for hero assets."},
    {"id": "neural_relight", "label": "Neural Relighting & Intrinsic AOV Decomposition", "short": "Neural Relighting",
     "x": 36, "y": 75, "category": "vfx_sim", "verdict": "WATCH",
     "kw": ["relighting", "neural lighting", "aov", "intrinsic", "ibl"],
     "summary": "Emerging breakthrough allowing relighting of live plates or gen-video from custom HDRIs and scene lights in comp — high supervisor watch priority."},
    {"id": "world_models_4d", "label": "4D Dynamic Splats & Interactive 3D World Models", "short": "4DGS & World Models",
     "x": 22, "y": 86, "category": "gen_media", "verdict": "WATCH",
     "kw": ["4dgs", "4d gaussian", "world model", "world labs", "genie", "marble"],
     "summary": "Persistent, camera-navigable 3D/4D scenes generated from prompts or video — poised to reshape virtual production, previs, and real-time environments."},
    {"id": "neural_physics", "label": "Neural Physics & Simulation Surrogates", "short": "Neural Sim",
     "x": 20, "y": 46, "category": "vfx_sim", "verdict": "WATCH",
     "kw": ["neural physics", "fvdb", "fluid", "pyro", "surrogate", "differentiable"],
     "summary": "Order-of-magnitude viewport speedups for cloth, secondary fluid, and volume previews; deterministic solvers still rule final pixel FX delivery."},
]

# 5-Wave Evolution Timeline (2020 -> 2026+)
VFX_EVOLUTION_WAVES = [
    {
        "era": "Wave 1 · 2020–2022",
        "title": "Foundations: NeRFs, Early Diffusion & Shot-Level Comp ML",
        "status": "Historical Baseline",
        "breakthroughs": [
            "Mildenhall et al. introduce NeRF (2020), proving neural implicit fields can reconstruct view-dependent radiance from multi-view photos.",
            "Latent Diffusion & Stable Diffusion 1.x (2022) bring open weights to local studio workstations; Foundry ships Nuke CopyCat for artist-trained comp ML.",
            "NVIDIA OptiX and Intel OpenImageDenoise normalize ML render denoising in production ray tracers.",
        ],
        "pipeline_shift": "Moved AI from experimental R&D into isolated comp-roto helpers and concept art inspiration, while NeRFs stayed too slow for real-time DCCs.",
    },
    {
        "era": "Wave 2 · 2023",
        "title": "Control & Real-Time Radiance: 3D Gaussian Splatting & ControlNet",
        "status": "Inflection Point",
        "breakthroughs": [
            "3D Gaussian Splatting (SIGGRAPH 2023) replaces slow ray-marched NeRFs with rasterizable anisotropic Gaussians rendering at 100+ FPS.",
            "ControlNet, IP-Adapter, and ComfyUI turn raw diffusion into modular node-graph pipelines with depth, normal, and pose conditioning.",
            "Wonder Studio and Move.ai prove markerless single-camera / multi-cam video mocap without optical suits.",
        ],
        "pipeline_shift": "Artists gained spatial control (depth/canny/pose) and real-time photogrammetry flythroughs inside Unreal, Blender, and Nuke plugins.",
    },
    {
        "era": "Wave 3 · 2024",
        "title": "Temporal Video, Segment Anything 2 & Multi-View 3D Generation",
        "status": "Production Adoption",
        "breakthroughs": [
            "Sora, Runway Gen-3, Kling, and Luma Dream Machine push generative video from 2-second jitter to coherent multi-second camera motion.",
            "Meta SAM 2 unifies promptable video segmentation & tracking; Depth Anything V2 delivers crisp metric/relative depth maps at interactive speeds.",
            "Multi-view diffusion + LRM (InstantMesh, Tripo, Rodin, Hunyuan3D 1.0) cut image-to-3D proxy mesh generation from hours to under a minute.",
        ],
        "pipeline_shift": "Roto, depth extraction, and background prop blocking saw immediate day-to-day time savings across small and mid-size VFX studios.",
    },
    {
        "era": "Wave 4 · 2025",
        "title": "Native DCC Integration, Relighting, 4DGS & Open Weight Video",
        "status": "Workflow Fusion",
        "breakthroughs": [
            "Open-weight video & 3D generators (Wan 2.x, HunyuanVideo/3D 2.x, TRELLIS) reach commercial-grade quality on studio single/multi-GPU nodes.",
            "Camera-trajectory conditioning, motion brushes, and intrinsic relighting (IC-Light / SwitchLight / Neural AOVs) tackle VFX integration pain points.",
            "Major DCCs ship native AI pipelines: Houdini Copernicus & ML tools, Nuke CopyCat expansions, DaVinci Resolve IntelliTrack, and OpenUSD 3DGS schemas.",
        ],
        "pipeline_shift": "Supervisors shift from banning standalone web tools to embedding vetted open models inside local ComfyUI/Nuke/USD studio wrappers.",
    },
    {
        "era": "Wave 5 · 2026+",
        "title": "Interactive World Models, 4K Controllable Video & Agentic DCC Pipelines",
        "status": "Current Frontier",
        "breakthroughs": [
            "Interactive 3D World Models (World Labs Marble, Google Genie) output persistent camera-navigable environments and splat/mesh exports from prompts or plates.",
            "Fast high-res image/video editing (FLUX 3.x 4K editing, Runway HDR/Ruby, Seedance/Kling/Veo updates) compress lookdev and plate-prep iteration to seconds.",
            "Agentic DCC orchestration bridges natural-language direction with verifiable Blender/Houdini/Unreal Python & USD scene-graph edits.",
        ],
        "pipeline_shift": "Technical Heads focus on OpenUSD interchange, C2PA provenance, local NIM/TensorRT GPU scheduling, and ACEScg linear color guarantees.",
    },
]

# Curated Industry Reference Progression Metrics (explicitly badged as Reference Benchmarks in UI)
VFX_EVOLUTION_BENCHMARKS = [
    {"metric": "Neural 3D View Render Rate", "color": "#38bdf8",
     "from_label": "2020 NeRF (~0.03 FPS)", "to_label": "2026 3DGS/4DGS (120+ FPS)", "pct": 96, "delta": "4,000x faster"},
    {"metric": "Coherent Gen-Video Shot Length & Res", "color": "#fb7185",
     "from_label": "2023 (2s @ 512px)", "to_label": "2026 (20s+ @ 1080p/4K)", "pct": 90, "delta": "10x duration"},
    {"metric": "Image-to-Textured-3D Asset Turnaround", "color": "#2dd4bf",
     "from_label": "2022 (~45m SDS opt)", "to_label": "2026 (~15s feed-forward)", "pct": 92, "delta": "180x faster"},
    {"metric": "Shot Roto & Cleanplate Automation", "color": "#34d399",
     "from_label": "2020 Manual Splines", "to_label": "2026 CopyCat + SAM2 (~70% auto)", "pct": 78, "delta": "3x artist throughput"},
    {"metric": "Real-Time Neural Denoise & Viewport", "color": "#f59e0b",
     "from_label": "2020 Offline CPU Denoise", "to_label": "2026 Real-Time Ray Recon", "pct": 88, "delta": "Interactive path tracing"},
]
