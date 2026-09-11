# Agent 知识库项目 · 准备工作清单

> 目标：独立交付一个**最小可跑**的 RAG 知识库项目（文档 → 检索 → 生成 → 带引用的问答 → 前端）
> 架构决策（已定）：**MySQL 存会话历史 + 文档元数据，向量交给 Chroma**
> 本文档只做"要做哪些准备、按什么顺序做、每步怎么验收"，不涉及具体环境改动。

---

## 第一部分 · 先搞懂：LLM / Embedding API 到底是什么

### 1. 为什么必须用 API

大模型跑在别人机房的显卡上（几十 GB 显存，你本机跑不动），所以用法是：
**你发一个 HTTP 请求 → 它返回结果**。这就是"API"。你不需要下载模型文件，只需要注册账号拿到一把钥匙（API Key）。

### 2. 两个**完全不同**的接口，缺一不可

| | LLM API（生成） | Embedding API（向量化） |
|---|---|---|
| 干什么 | 给它对话消息，它返回**人话答案** | 给它一段文本，它返回**一串浮点数** |
| 输入 | `messages: [{role, content}]` | `input: ["一段文本"]` |
| 输出 | `"根据文档，年假是 10 天。"` | `[0.0123, -0.0456, ...]`（如 1024 个数字） |
| 在 RAG 里的角色 | **读**到片段后组织答案 | 把"文档片段"和"用户问题"变成同一种数学形式，好比"像不像" |
| 相对价格 | 贵（按输入+输出 token 计） | 便宜很多（只按输入 token 计） |
| 是否可省 | ❌ 不能省 | ❌ 不能省（除非用本地 BGE 模型） |

**一句话串起来：**
> Embedding 负责**找**（把问题变成向量，去向量库找最像的片段）；
> LLM 负责**答**（把找到的片段塞进提示词，让它只依据片段生成答案）。
> 这就是 RAG 的全部骨架。

### 3. 一个请求长什么样

**LLM 请求（OpenAI 兼容格式，国产平台 95% 都兼容）**
```
POST https://api.deepseek.com/chat/completions
Authorization: Bearer sk-你的key
Content-Type: application/json

{
  "model": "deepseek-chat",
  "messages": [
    {"role": "system", "content": "你是知识库助手，只依据参考资料回答"},
    {"role": "user", "content": "参考资料：...\n\n问题：年假几天？"}
  ],
  "temperature": 0.2
}
```
返回：
```json
{"choices": [{"message": {"content": "根据文档，年假是 10 天。"}}]}
```

**Embedding 请求**
```
POST https://api.siliconflow.cn/v1/embeddings
Authorization: Bearer sk-你的key

{"model": "BAAI/bge-m3", "input": ["年假政策是什么"]}
```
返回：
```json
{"data": [{"embedding": [0.0123, -0.0456, ...]}]}
```

**所以要准备的三样东西**（不管哪家平台都一样）：
```
base_url  → 平台接口地址
api_key   → 平台给你的钥匙（sk- 开头，充钱才有效）
model     → 模型名字（如 deepseek-chat、text-embedding-v3）
```

### 4. 平台怎么选（新手建议：一个平台拿两把 Key）

| 平台 | LLM 模型 | Embedding 模型 | 备注 |
|---|---|---|---|
| **阿里百炼（通义）** | `qwen-plus` / `qwen-max` | `text-embedding-v3` | ⭐ **一站式，一个账号两把 Key，国内最省事，推荐** |
| 智谱 BigModel | `glm-4-plus` | `embedding-3` | 有免费额度，适合先试 |
| 硅基流动 | 各家开源模型 | `BAAI/bge-m3` | embedding 特别便宜 |
| **DeepSeek** | `deepseek-chat` | ❌ **没有 embedding** | 便宜好用，但要另找一家做 embedding |
| OpenAI | `gpt-4o-mini` | `text-embedding-3-small` | 需要网络条件 |

> ⚠️ **选平台的第一原则**：`base_url` + `api_key` + `model` 三个参数填对，代码一行都不用改。所以先用一个平台跑通，以后再换。

### 5. 注册到能用的完整步骤

1. 打开平台官网 → 注册（一般要手机号 + 实名）
2. 进"API Keys / 密钥管理" → 创建 Key → **立刻复制，只显示一次**
3. 进"充值 / 费用中心" → 充 **10 元**（够你把这个 demo 从头跑到尾还有剩）
4. 记下**接口地址（base_url）**和**模型名**（在文档里，通常叫"兼容 OpenAI 格式"）
5. 把 Key 写进项目根目录的 `.env`：
   ```bash
   LLM_BASE_URL=https://dashscope.aliyuncs.com/compatible-mode/v1
   LLM_API_KEY=sk-xxxxxxxx
   LLM_MODEL=qwen-plus
   EMB_BASE_URL=https://dashscope.aliyuncs.com/compatible-mode/v1
   EMB_API_KEY=sk-xxxxxxxx
   EMB_MODEL=text-embedding-v3
   MYSQL_URL=mysql+pymysql://root:你的密码@127.0.0.1:3306/rag_demo?charset=utf8mb4
   ```
6. **`.env` 必须写进 `.gitignore`**，Key 泄露会被盗刷——这是面试官必看的细节

### 6. 成本心里有数（避免不敢用）

- Embedding：几千字的文档建索引 ≈ **几分钱**
- LLM：一次问答 ≈ **几厘到几分钱**
- 整个 demo 从开发到演示完 ≈ **5 元以内**

---

## 第二部分 · 工作清单（按顺序执行，打勾用）

### 阶段 0 · 环境收尾（机器上四个组件其实都已装好，只差收尾）

| # | 事项 | 说明 / 验收 |
|---|---|---|
| 0.1 | 修 PowerShell 执行策略 | `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`；否则 `npm.ps1`、`*.ps1` 全被拦 |
| 0.2 | **重开终端** | 组件装在 `D:`（Git / MySQL84 / VS Code / Python314），旧终端的 PATH 里没有，会误判"没装" |
| 0.3 | 确认 MySQL 服务已启动 | `Get-Service *mysql*`；能 `mysql -uroot -p` 进去并 `SHOW DATABASES;` |
| 0.4 | 建项目目录，**别用中文路径** | `C:\dev\rag-demo`（`Desktop\新建文件夹` 这种非 ASCII 路径部分工具链会出问题） |
| 0.5 | 装 `uv`（Python 包管理器） | 一条命令装好，比 pip 快 10 倍，还能一行装别的 Python 版本 |
| 0.6 | **给项目装 Python 3.12** | 你现有的是 3.14.7，太新，AI 生态（torch/faiss/onnxruntime）wheel 常滞后。用 `uv python install 3.12` 装一个专门给项目用 |
| 0.7 | 建虚拟环境 + `requirements.txt` | 项目内 `uv venv`，**绝不用全局环境装包** |
| 0.8 | `git init` + `.gitignore` | `.gitignore` 至少含 `.env`、`venv/`、`__pycache__/`、`data/chroma/` |
| 0.9 | VS Code 扩展 | Python、Pylance、Ruff、SQLTools（或 Database Client） |
| 0.10 | 一个能连 MySQL 的图形客户端 | MySQL 8.4 自带 Workbench，或用 DBeaver CE |

**验收**：新终端里 `python -V`、`git --version`、`mysql --version`、`code -v` 全部有输出；项目目录里 `uv run python -V` 显示 3.12。

---

### 阶段 1 · 拿 Key 与建库（半天）

| # | 事项 | 验收 |
|---|---|---|
| 1.1 | 选平台 → 注册 → 创建 **LLM Key** | 能用 curl 打通一次 |
| 1.2 | 同平台创建 **Embedding Key** | 能用 curl 拿到一段向量 |
| 1.3 | 各充 10 元 | 调用不再报 `insufficient balance` |
| 1.4 | 写 `.env`，确认 `.env` 不在 git 里 | `git status` 看不到 `.env` |
| 1.5 | 建库 `rag_demo`（`utf8mb4`） | `SHOW TABLES;` 能执行 |

**验收命令（不写代码也能先验）**：
```bash
curl https://dashscope.aliyuncs.com/compatible-mode/v1/chat/completions \
  -H "Authorization: Bearer $LLM_API_KEY" -H "Content-Type: application/json" \
  -d '{"model":"qwen-plus","messages":[{"role":"user","content":"说一句话"}]}'
```

---

### 阶段 2 · 语料与解析（半天）

| # | 事项 | 建议 |
|---|---|---|
| 2.1 | 选语料：**3~5 份自己的文档就够** | 直接用你手边的 `.md` / `.pdf` / `.docx`（桌面上现成的一堆） |
| 2.2 | 装解析库 | `pypdf`（PDF）、`python-docx`（Word）、md 直接读 |
| 2.3 | 统一解析成 `{text, source, page}` | 保留来源和页码，后面要显示引用 |
| 2.4 | 清洗 | 去页眉页脚、去连续空行、去乱码；中文注意编码 `utf-8` |
| 2.5 | 定切块策略 | 起步值：**chunk 512 字符 / overlap 50~80 字符**，按 `\n\n` → `\n` → 句号递归切 |
| 2.6 | 中文语料注意 | 别用按空格切的英文逻辑，按中文字符数 + 中文标点切 |

**验收**：`ingest.py` 跑完能打印出 `文档 5 份 → 切块 183 段`，随便抽一段看是否语义完整（不腰斩）。

---

### 阶段 3 · 建索引 + 检索自测（1 天）

| # | 事项 |
|---|---|
| 3.1 | 写 `embed(texts) -> vectors`：调 Embedding API，**批量 16~32 条一次**，别一条一发 |
| 3.2 | ⚠️ **建库和查询必须用同一个 embedding 模型**（换模型 = 维度变了 = 必须全量重建索引） |
| 3.3 | Chroma 持久化到 `data/chroma/`，collection 名 = `kb_v1`（版本化，方便重建） |
| 3.4 | 每条 chunk 的 metadata 存 `{doc_id, chunk_index, source, page}` |
| 3.5 | 写 `retrieve(question, top_k=5)`：问题向量化 → 查 Chroma → 返回片段 + 距离分数 |
| 3.6 | **先只做检索，不接 LLM**，人工看 top-5 准不准 —— 这一步决定项目成败 |

**验收**：问 10 个你自己知道答案的问题，**top-5 命中正确片段 ≥ 8 次**。达不到就回阶段 2 调切块。

> 面试要点：能说清"为什么调 chunk_size / top_k / 相似度阈值"，比堆框架值钱得多。

---

### 阶段 4 · 生成 + 接口 + 最简前端（1 天，第一个可演示版本）

| # | 事项 |
|---|---|
| 4.1 | 写 prompt 模板：`你是知识库助手，只依据【参考资料】回答；资料里没有就说"资料中未提及"；每个结论后标 [1][2]` |
| 4.2 | `temperature = 0~0.3`（事实问答要稳） |
| 4.3 | 拼装上下文：片段带编号 + 来源，超出 token 预算要从低分片段开始丢 |
| 4.4 | FastAPI `POST /api/chat`，返回 `{answer, citations:[{doc,page,score,snippet}]}` |
| 4.5 | `/api/ingest` 上传/重建索引接口（方便演示） |
| 4.6 | 极简前端：一个输入框 + 答案区 + 引用列表（先 `web/index.html` 一个文件） |
| 4.7 | 用 `uvicorn app.main:app --reload` 跑起来，浏览器直接问 |

**验收**：浏览器输入问题 → 3 秒内出答案 → 答案下面能看到来自哪份文档哪一页。

---

### 阶段 5 · MySQL 接进来（1 天，你已选定的方案）

**分工：MySQL 存业务与元数据，Chroma 只存向量。**

```sql
-- 1. 文档元数据
CREATE TABLE documents (
  id BIGINT PRIMARY KEY AUTO_INCREMENT,
  title VARCHAR(255), source_path VARCHAR(512),
  file_hash CHAR(64),          -- 内容哈希，用于去重和"是否需重建"
  chunk_count INT DEFAULT 0,
  status VARCHAR(20) DEFAULT 'pending',   -- pending/parsing/indexed/failed
  created_at DATETIME DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- 2. 切块原文（存原文，便于溯源和"不换模型重建索引"）
CREATE TABLE chunks (
  id BIGINT PRIMARY KEY AUTO_INCREMENT,
  doc_id BIGINT NOT NULL, chunk_index INT NOT NULL,
  content TEXT, char_count INT,
  chroma_id VARCHAR(64),       -- ⭐ 与 Chroma 里的 id 一一对应
  KEY idx_doc (doc_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- 3. 会话与消息（可观测性都在这里）
CREATE TABLE conversations (
  id BIGINT PRIMARY KEY AUTO_INCREMENT,
  user_id BIGINT, title VARCHAR(255),
  created_at DATETIME DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE messages (
  id BIGINT PRIMARY KEY AUTO_INCREMENT,
  conversation_id BIGINT NOT NULL, role VARCHAR(20), content TEXT,
  retrieved_json JSON,          -- ⭐ 命中的 chunk_id + 分数，面试讲可观测性
  prompt_tokens INT, completion_tokens INT, latency_ms INT,
  created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
  KEY idx_conv (conversation_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- 4. 反馈回流（后续优化的数据来源）
CREATE TABLE feedback (
  id BIGINT PRIMARY KEY AUTO_INCREMENT,
  message_id BIGINT NOT NULL, rating TINYINT, comment TEXT,
  created_at DATETIME DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
```

| # | 事项 |
|---|---|
| 5.1 | `SQLAlchemy 2.x + PyMySQL`（PyMySQL 已装）建立 engine/session |
| 5.2 | 启动时建表（`Base.metadata.create_all`），或写 Alembic 迁移（加分） |
| 5.3 | 入库流程：`documents` → 解析切块 → `chunks` → embedding → Chroma（写回 `chroma_id`） |
| 5.4 | 问答流程：问题 → 检索 → 生成 → 落 `messages`（含 `retrieved_json` / token / 耗时） |
| 5.5 | ⚠️ **不要在 MySQL 8.4 里存向量**：8.4 没有 `VECTOR` 类型、没有 ANN 索引（9.0 才有 VECTOR 但无 HNSW，真向量检索只有 HeatWave）。硬存只能全表扫描暴力算，玩具都不划算 |

**验收**：一次问答后，`messages` 表里能看到这条记录 + 命中了哪些 chunk + 花了多少 token 和毫秒。

---

### 阶段 6 · 换成真前端（2~4 天，你的强项，几乎零成本）

| # | 事项 |
|---|---|
| 6.1 | Vue3 + Vite 起前端（Node 24 已装好） |
| 6.2 | 后端加 **SSE 流式**接口（`StreamingResponse`），前端逐字显示 |
| 6.3 | ⭐ **引用高亮**：答案里的 `[1]` 可点，点开看原文片段与来源 |
| 6.4 | 会话列表从 MySQL 读，支持历史回看 |
| 6.5 | ⭐ **检索过程可视化**：把"召回 top-5 + 分数"显示出来（这是最能打动面试官的一屏） |
| 6.6 | 文档管理页：上传、看 status、一键重建索引 |
| 6.7 | 错误与空态处理：key 失效、余额不足、检索为空 |

---

### 阶段 7 · 加分项（有余力再做，不要提前做）

- **混合检索**：BM25（或 MySQL 全文索引） + 向量，RRF 融合 —— 讲"为什么纯向量不够"非常出彩
- **重排（Rerank）**：召回 20 → 重排取 5，质量立竿见影
- **查询改写 / 路由**：多轮对话里把"它呢？"补全成完整问题
- **评测集**：手写 30~50 条「问题 → 应命中文档」，算 Recall@5 / MRR，用数据证明优化有效
- **可观测**：Langfuse / LangSmith 接 trace，或自己用 `messages.retrieved_json` 做面板
- **权限与多租户**：`documents` 加 `owner/dept` 字段，检索时按权限过滤

---

## 第三部分 · 别踩的坑（提前知道能省两天）

1. **PATH 陷阱**：组件都在 `D:`，旧终端看不到 → 新开终端；别急着重装。
2. **ExecutionPolicy**：`.ps1` / `npm.ps1` 报"running scripts is disabled" → `RemoteSigned`。
3. **Python 3.14 太新**：AI 包 wheel 可能没跟上 → 项目单独用 3.12。
4. **中文路径**：`新建文件夹` 这类路径会让部分工具链出怪问题 → 用 `C:\dev\rag-demo`。
5. **Key 进 git**：`.env` 必须进 `.gitignore`，泄露会被盗刷。
6. **建库与查询用了不同 embedding 模型**：维度不一致 → 必须全量重建索引；把模型名写进 collection 名（`kb_v1_bge_m3`）防踩。
7. **一上来就全套框架**：LangChain/LlamaIndex 可以先不用，手写 200 行把闭环跑通，再决定要不要框架——面试也更讲得清。
8. **只调 LLM 不看检索**：90% 的"答不准"是检索没召回，不是模型不行。先验 top-5，再动 prompt。
9. **MySQL 当向量库**：8.4 做不到，别耗时间。
10. **不分环境**：`data/chroma/`、`venv/`、`.env` 都别提交。

---

## 第四部分 · 时间预算总览

| 阶段 | 内容 | 预估 |
|---|---|---|
| 0 | 环境收尾 | 1~2 小时 |
| 1 | 拿 Key + 建库 | 半天 |
| 2 | 语料与切块 | 半天 |
| 3 | 索引 + 检索自测 | 1 天 |
| 4 | 生成 + 接口 + 最简前端（**第一个可演示版本**） | 1 天 |
| 5 | MySQL 接进来 | 1 天 |
| 6 | Vue3 前端 + 流式 + 引用高亮 | 2~4 天 |
| 7 | 加分项 | 按需 |

**最短路径：阶段 0→1→2→3→4，约 3 天就能跑出一个"能问、能答、有引用"的知识库。**
后面的所有东西都是在它上面加壳——**先把闭环跑通，再谈架构**。
