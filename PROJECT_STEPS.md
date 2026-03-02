# 项目步骤概览 — 做什么 / 怎么做 / 为什么

本文档按执行顺序概括各步骤，便于你快速熟悉项目并对照代码阅读。

---

## 步骤 0：环境与配置

| 做什么 | 怎么做 | 为什么 |
|--------|--------|--------|
| 准备 Python 与依赖 | `pip install -r requirements.txt`，复制 `.env.example` 为 `.env` 并填写 | 技术栈为 Python；密钥和 OpenSearch 地址不能写死在代码里 |
| 准备 OpenSearch | 使用 AWS OpenSearch 或本地 Docker 起一个 OpenSearch 服务 | 简历要求「AWS OpenSearch」；本地用 Docker 可先跑通流程 |

---

## 步骤 1：配置模块（config）

| 做什么 | 怎么做 | 为什么 |
|--------|--------|--------|
| 集中管理配置 | `config/settings.py` 用 pydantic-settings 从 `.env` 读取并校验 | 各模块统一从这里拿 API Key、OpenSearch 地址、chunk 大小等，便于切换环境 |

---

## 步骤 2：文档摄取与分块（ingestion）

| 做什么 | 怎么做 | 为什么 |
|--------|--------|--------|
| 加载行业报告 | 用 LangChain 的 PyPDFLoader、TextLoader 按路径加载 .pdf / .txt / .md | 对应「处理 50+ 行业报告」的输入 |
| 分块 | RecursiveCharacterTextSplitter 按 chunk_size/chunk_overlap 切分，保留 source | 大文档必须分块才能做向量检索；保留 source 用于证据追溯 |

**入口**：`load_and_split_documents(path)` → 返回 `List[Document]`。

---

## 步骤 3：向量化与存储（embeddings + vector_store）

| 做什么 | 怎么做 | 为什么 |
|--------|--------|--------|
| 文本转向量 | 用 OpenAI Embeddings API（embedding_service.py） | 简历要求「OpenAI embeddings」；向量是语义检索的基础 |
| 写入 OpenSearch | LangChain 的 OpenSearchVectorSearch：对每个 chunk 做 embedding 后写入索引 | 简历要求「AWS OpenSearch」；向量存这里才能做 kNN 检索 |
| 语义检索 | `similarity_search_with_score(query, k)` 返回最相似的 k 条及分数 | RAG 的「检索」步骤依赖于此 |

**入口**：`add_documents(docs)` 入库；`search_similar(query, k)` 检索。

---

## 步骤 4：RAG 管道（rag）

| 做什么 | 怎么做 | 为什么 |
|--------|--------|--------|
| 检索相关文档 | 用 query 在 OpenSearch 中检索 top_k 条 | 先找到与问题相关的证据 |
| 拼 prompt 并生成 | 把检索到的文档作为 context，与 query 一起发给 LLM | 用「检索到的文档」约束生成，减少幻觉，对应「RAG pipeline」 |
| 返回回答与来源 | 返回 (answer, docs_with_score)，便于证据追溯 | 为后续 SWOT 的置信度与证据提供输入 |

**入口**：`query_rag(query, top_k, return_sources=True)`。

---

## 步骤 5：SWOT 分析与证据（analysis）

| 做什么 | 怎么做 | 为什么 |
|--------|--------|--------|
| 生成 SWOT 四项 | 基于 RAG 的 context，用 LLM 按 JSON 格式输出 S/W/O/T 及 confidence | 对应简历「generate SWOT analysis」与「confidence scoring」 |
| 证据追溯 | 将 RAG 检索到的文档作为证据池，与每条 SWOT 项关联 | 对应简历「evidence tracing」 |
| 结构化输出 | 解析为 SWOTResult（SWOTItem + EvidenceItem） | 方便 API 返回和前端展示 |

**入口**：`generate_swot(query, top_k)` → `(SWOTResult, docs_with_score)`。

---

## 步骤 6：API 层（api）

| 做什么 | 怎么做 | 为什么 |
|--------|--------|--------|
| 暴露 HTTP 接口 | FastAPI 路由：/api/health、/api/ingest、/api/search、/api/swot | 简历要求「FastAPI」；供前端或其它系统调用，实现自动化工作流 |
| 请求校验与响应 | 使用 Pydantic 模型（schemas）做请求体/响应体 | 类型安全与自动文档 |

**入口**：`main.py` 挂载 router，`uvicorn main:app` 启动。

---

## 步骤 7：入库与使用

| 做什么 | 怎么做 | 为什么 |
|--------|--------|--------|
| 首次或增量入库 | 把报告放到 `sample_docs/`，运行 `python scripts/ingest_documents.py` 或调用 `POST /api/ingest` | 向量索引需要先有数据才能检索与生成 SWOT |
| 调用 SWOT 分析 | `POST /api/swot` 传入 `query`（如「新能源汽车行业 2024」） | 端到端体验：从文档到 SWOT + 置信度 + 证据 |

---

## 技术栈与简历对应关系

| 简历描述 | 项目中的位置 |
|----------|----------------|
| Python | 全项目语言 |
| LangChain | ingestion、rag、analysis、vector_store 的文档/链/LLM |
| FastAPI | `main.py`、`src/api/routes.py` |
| AWS OpenSearch | `src/vector_store/opensearch_store.py` |
| OpenAI embeddings | `src/embeddings/embedding_service.py`、RAG 与 SWOT 中的 LLM 调用 |
| RAG pipeline | `src/rag/rag_pipeline.py` + 与 vector_store、analysis 的衔接 |
| 置信度与证据追溯 | `src/analysis/swot_analyzer.py`、`src/models/schemas.py` 中的 SWOTItem/EvidenceItem |

按上述顺序阅读代码，即可从「配置 → 文档 → 向量 → 检索 → 生成 → API」完整走通并熟悉项目。
