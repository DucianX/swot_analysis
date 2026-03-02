# GenAI 市场分析系统 — SWOT 自动化分析

根据简历项目还原：使用 **Python + LangChain + FastAPI + AWS OpenSearch + OpenAI Embeddings** 构建的行业报告 SWOT 分析系统，支持置信度评分与证据追溯，将分析时间从 2–3 天缩短至 10 分钟内。

---

## 一、项目总览

### 做什么（What）

- **输入**：多份行业报告、竞品文档（支持 50+ 份）。
- **处理**：文档解析 → 分块 → 向量化 → 存入 OpenSearch → RAG 检索 → LLM 生成。
- **输出**：结构化 SWOT 分析，带置信度分数和可追溯的证据来源。

### 怎么做（How）

1. **文档摄取**：读取 PDF/文本，按语义分块（chunk），便于后续检索。
2. **向量化与存储**：用 OpenAI Embeddings 生成向量，写入 AWS OpenSearch。
3. **RAG 管道**：用户/API 提问 → 向量检索相关片段 → 将片段与问题一起交给 LLM 生成答案。
4. **SWOT 分析**：在 RAG 基础上，用固定 prompt 生成 S/W/O/T 四项，并为每项计算置信度、绑定证据来源。
5. **API 层**：FastAPI 暴露「上传/入库」「检索」「生成 SWOT」等接口。

### 为什么这样做（Why）

- **RAG**：避免仅靠 LLM 记忆，用「检索到的文档」作为依据，提高准确性和可解释性。
- **向量检索**：用语义相似度找相关段落，比关键词搜索更贴合「行业/市场」类问题。
- **OpenSearch**：托管式向量+全文搜索，适合企业级文档量与扩展。
- **置信度与证据**：方便人工复核和审计，符合「市场分析」对可追溯性的需求。

---

## 二、模块与步骤说明

| 步骤 | 模块 | 做什么 | 怎么做 | 为什么 |
|------|------|--------|--------|--------|
| 1 | **config** | 集中管理环境变量与配置 | 从 `.env` 和常量读取 API Key、OpenSearch 地址等 | 避免硬编码，方便开发/生产切换 |
| 2 | **ingestion** | 解析并分块行业报告 | 用 LangChain 的 Document Loader + Text Splitter，输出 Document 列表 | 大文档需切成小块才能做向量化和精准检索 |
| 3 | **embeddings** | 将文本转为向量 | 调用 OpenAI Embeddings API | 向量化是语义检索的基础 |
| 4 | **vector_store** | 向量存储与检索 | 使用 LangChain 的 OpenSearch 集成，写入/查询向量 | OpenSearch 负责存向量并做相似度搜索 |
| 5 | **rag** | RAG 检索+生成 | 先检索相关 chunk，再拼进 prompt 调用 LLM | 用「检索到的证据」增强生成，减少幻觉 |
| 6 | **analysis** | SWOT 生成与置信度/证据 | 基于 RAG 结果，用结构化 prompt 生成 S/W/O/T，并解析置信度与引用 | 满足简历中的「置信度评分与证据追溯」 |
| 7 | **api** | 对外 HTTP 接口 | FastAPI 路由：健康检查、入库、检索、SWOT 分析 | 供前端或其它系统调用，实现「自动化工作流」 |

---

## 三、目录结构

```
swot_analysis/
├── README.md                 # 本文件：总览与模块说明
├── requirements.txt          # Python 依赖
├── .env.example              # 环境变量示例（复制为 .env 后填写）
├── config/
│   └── settings.py           # 配置集中定义
├── src/
│   ├── __init__.py
│   ├── ingestion/            # 文档摄取与分块
│   │   └── document_loader.py
│   ├── embeddings/           # 嵌入模型封装
│   │   └── embedding_service.py
│   ├── vector_store/         # OpenSearch 向量存储与检索
│   │   └── opensearch_store.py
│   ├── rag/                  # RAG 管道
│   │   └── rag_pipeline.py
│   ├── analysis/             # SWOT 分析与置信度/证据
│   │   └── swot_analyzer.py
│   ├── models/               # 请求/响应数据模型
│   │   └── schemas.py
│   └── api/                  # FastAPI 路由
│       └── routes.py
├── main.py                   # FastAPI 应用入口
├── scripts/
│   └── ingest_documents.py  # 批量入库脚本
└── sample_docs/              # 可放置示例 PDF/文本（.gitkeep 占位）
```

---

## 四、快速开始

1. **环境**：Python 3.10+，创建虚拟环境后安装依赖。
   ```bash
   python -m venv .venv
   .venv\Scripts\activate   # Windows
   pip install -r requirements.txt
   ```

2. **配置**：复制 `.env.example` 为 `.env`，填写：
   - `OPENAI_API_KEY`
   - `OPENSEARCH_HOST`、`OPENSEARCH_USER`、`OPENSEARCH_PASSWORD`（或本地 OpenSearch 地址）
   - 本地开发可用 Docker 启动 OpenSearch：`docker run -p 9200:9200 -p 9600:9600 -e "discovery.type=single-node" opensearchproject/opensearch:2`，`.env` 中设 `OPENSEARCH_HOST=http://localhost`

3. **入库**：将行业报告放入 `sample_docs/`，运行：
   ```bash
   python scripts/ingest_documents.py
   ```

4. **启动 API**：
   ```bash
   uvicorn main:app --reload
   ```

5. **调用**：访问 `http://localhost:8000/docs` 查看 Swagger，可测试「检索」和「生成 SWOT 分析」等接口。

---

## 五、技术栈对应（与简历一致）

- **Python**：主语言。
- **LangChain**：Document Loader、Text Splitter、OpenSearch 集成、LLM 调用与 RAG 链。
- **FastAPI**：提供 REST API。
- **AWS OpenSearch**：向量索引与语义检索。
- **OpenAI Embeddings**：文本向量化。

通过上述模块划分和步骤说明，你可以按「配置 → 摄取 → 向量 → RAG → 分析 → API」的顺序阅读代码并熟悉整个项目。
