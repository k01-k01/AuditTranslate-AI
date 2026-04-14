# 🎯 审计场景AI翻译系统

基于 **RAG（检索增强生成）** 技术的智能审计文档翻译系统，为安永审计组实习项目设计实现。

## ✨ 核心特性

- 🔍 **智能RAG检索** - BGE-M3向量检索 + Reranker精排 + 三路检索RRF融合
- 🤖 **AI Agent报告** - LangGraph Agent自动生成审计翻译实操报告
- 📚 **知识库管理** - 支持.docx/.txt文档上传和向量索引管理
- 🔐 **用户认证系统** - JWT认证 + 多设备会话管理
- 🌐 **双语翻译** - 中译英/英译中，自动应用审计术语
- 📊 **历史追踪** - 翻译历史和报告历史完整记录

## 🏗️ 技术架构

```
┌─────────────────────────────────────────────────────────────────────┐
│                           用户界面层                                 │
│  ┌──────────┐  ┌──────────────┐  ┌────────────────┐  ┌──────────┐  │
│  │  翻译页面  │  │ Agent报告页面 │  │   知识库管理    │  │  个人中心 │  │
│  └──────────┘  └──────────────┘  └────────────────┘  └──────────┘  │
└─────────────────────────────────────────────────────────────────────┘
                                    │
                                    ▼
┌─────────────────────────────────────────────────────────────────────┐
│                         Vue 3 Frontend                              │
│                 (Element Plus + TypeScript + Pinia)                  │
└─────────────────────────────────────────────────────────────────────┘
                                    │
                    ┌───────────────┼───────────────┐
                    │               │               │
                    ▼               ▼               ▼
            ┌──────────┐   ┌──────────────┐   ┌──────────────┐
            │  MySQL 8  │   │  Redis 7   │   │Embedding:8000│
            └──────────┘   └──────────────┘   └──────┬───────┘
                                                    │
┌───────────────────────────────────────────────────┼───────────────────┐
│                    Spring Boot Backend           │                   │
│           (REST API + JWT + MyBatis)             │                   │
└───────────────────────────────────────────────────┼───────────────────┘
                                                    │
                    ┌───────────────────────────────┼───────────────────┐
                    │                               │                   │
                    ▼                               ▼                   ▼
            ┌──────────────┐           ┌──────────────────┐   ┌──────────────┐
            │ 意图识别链    │           │    三路检索器     │   │  Reranker   │
            │ Intent Chain │           │ Multi-Retrieval   │   │    Model     │
            └──────────────┘           └──────────────────┘   └──────────────┘
                    │                               │
                    ▼                               ▼
            ┌──────────────┐           ┌──────────────────┐   ┌──────────────┐
            │ 实体抽取链    │           │   ChromaDB向量库   │   │  BGE-M3      │
            │ Entity Chain │           │                  │   │   Embedding  │
            └──────────────┘           └──────────────────┘   └──────────────┘
                                                    │
                                                    ▼
                                            ┌──────────────┐
                                            │  DeepSeek API │
                                            │   LLM翻译     │
                                            └──────────────┘
```

## 📁 项目结构

```
demo_test/
│
├── 📂 src/                              # Spring Boot 后端源码
│   ├── main/java/com/example/demo_test/
│   │   ├── controller/                  # REST API控制器
│   │   │   ├── AuthController.java      # 用户认证（登录/注册/登出）
│   │   │   ├── SessionController.java   # 会话管理（多设备管控）
│   │   │   ├── TranslationController.java  # 翻译接口
│   │   │   ├── AuditTermController.java    # 审计术语CRUD
│   │   │   ├── DocumentController.java      # 文档管理
│   │   │   ├── HistoryController.java       # 历史记录
│   │   │   └── EmbeddingProxyController.java # Embedding代理
│   │   │
│   │   ├── service/                     # 业务逻辑层
│   │   │   ├── AuthService.java         # 认证服务
│   │   │   ├── SessionService.java      # 会话服务
│   │   │   ├── TranslationService.java  # 翻译服务
│   │   │   ├── AuditTermService.java    # 术语服务
│   │   │   ├── DocumentService.java      # 文档服务
│   │   │   ├── ReportService.java        # 报告服务
│   │   │   ├── TranslationHistoryService.java  # 翻译历史
│   │   │   └── RedisService.java         # Redis缓存
│   │   │
│   │   ├── mapper/                      # MyBatis Mapper接口
│   │   │   ├── UserMapper.java
│   │   │   ├── AuditTermMapper.java
│   │   │   ├── TranslationHistoryMapper.java
│   │   │   └── ReportHistoryMapper.java
│   │   │
│   │   ├── entity/                      # 数据实体
│   │   │   ├── User.java
│   │   │   ├── AuditTerm.java
│   │   │   ├── TranslationHistory.java
│   │   │   └── ReportHistory.java
│   │   │
│   │   ├── dto/                         # 数据传输对象
│   │   │   ├── LoginRequest.java
│   │   │   ├── RegisterRequest.java
│   │   │   └── Result.java              # 统一响应格式
│   │   │
│   │   ├── config/                      # 配置类
│   │   │   ├── SecurityConfig.java       # Spring Security配置
│   │   │   ├── MyBatisConfig.java        # MyBatis配置
│   │   │   └── RedisConfig.java          # Redis配置
│   │   │
│   │   ├── filter/                      # 过滤器
│   │   │   └── JwtAuthenticationFilter.java  # JWT认证过滤器
│   │   │
│   │   ├── util/                        # 工具类
│   │   │   └── JwtUtil.java             # JWT工具
│   │   │
│   │   └── DemoTestApplication.java     # 启动类
│   │
│   └── resources/
│       ├── application.yml               # 应用配置
│       └── schema.sql                    # 数据库初始化脚本
│
├── 📂 frontend/                         # Vue3 前端项目
│   ├── src/
│   │   ├── views/                       # 页面组件
│   │   │   ├── LoginView.vue           # 登录页面
│   │   │   ├── TranslationView.vue      # 翻译页面
│   │   │   ├── AgentReportView.vue      # Agent报告生成
│   │   │   ├── KnowledgeBaseView.vue   # 知识库管理
│   │   │   └── ProfileView.vue          # 个人中心
│   │   │
│   │   ├── api/                         # API封装
│   │   │   └── index.ts                 # 所有接口定义
│   │   │
│   │   ├── router/                      # 路由配置
│   │   │   └── index.ts                 # Vue Router配置
│   │   │
│   │   ├── App.vue                      # 根组件
│   │   └── main.ts                      # 入口文件
│   │
│   ├── package.json                      # 前端依赖
│   ├── vite.config.ts                   # Vite配置
│   └── index.html                        # HTML模板
│
├── 📂 embedding_service/                # Python RAG服务
│   ├── app.py                           # FastAPI主程序
│   ├── config.py                        # 配置文件
│   │
│   ├── agents/                          # LangGraph Agent
│   │   └── report_agent.py             # 审计报告生成Agent
│   │
│   ├── chains/                          # LangChain Chains
│   │   ├── intent_chain.py             # 意图识别链
│   │   ├── entity_chain.py             # 实体抽取链
│   │   ├── answer_chain.py             # 回答生成链
│   │   ├── hyde_chain.py               # HyDE查询增强
│   │   └── query_rewrite_chain.py      # 查询重写链
│   │
│   ├── retrieval/                       # 检索模块
│   │   ├── chroma_client.py            # ChromaDB客户端
│   │   ├── hybrid_retriever.py         # 混合检索器
│   │   └── rrf_fusion.py                # RRF融合算法
│   │
│   ├── services/                        # 核心服务
│   │   ├── rag_service.py              # RAG主服务
│   │   ├── document_service.py         # 文档处理服务
│   │   ├── multi_retrieval.py           # 多路检索服务
│   │   └── pipeline.py                 # 处理流水线
│   │
│   ├── models/                          # 模型服务
│   │   ├── embedding_model.py          # BGE-M3嵌入模型
│   │   └── reranker_model.py           # Reranker模型
│   │
│   ├── tools/                           # RAG工具
│   │   └── rag_tools.py                # LangChain Tools
│   │
│   ├── utils/                           # 工具函数
│   │   ├── prompt_templates.py         # 提示词模板
│   │   └── text_splitter.py            # 文本分割
│   │
│   ├── data/                            # 审计资料数据
│   │   ├── 国际审计准则中英文对照.txt
│   │   ├── 审计翻译实操规范手册.txt
│   │   └── 跨国审计业务中英文翻译规范.txt
│   │
│   ├── vector_store/                    # 向量数据库存储
│   │   └── chroma_db/                   # Chroma持久化数据
│   │
│   ├── requirements.txt                 # Python依赖
│   └── 启动指南.md                       # Embedding服务启动指南
│
├── 📂 docker/                           # Docker配置
│   ├── nginx.conf                       # Nginx配置
│   └── DEPLOY.md                        # Docker部署指南
│
├── 📂 utils/                             # 通用工具
│
├── 📄 Dockerfile.backend                 # Spring Boot后端Dockerfile
├── 📄 Dockerfile.frontend                # Vue前端Dockerfile
├── 📄 Dockerfile.embedding               # Embedding服务Dockerfile
├── 📄 docker-compose.yml                 # Docker容器编排
├── 📄 .env.example                       # 环境变量示例
├── 📄 pom.xml                            # Maven配置
├── 📄 mvnw / mvnw.cmd                    # Maven Wrapper脚本
├── 📄 启动指南.md                         # 本地开发启动指南
└── 📄 README.md                          # 项目说明文档
```

## 🚀 快速开始

### 📦 方式一：Docker一键部署（推荐）

#### 1. 配置环境变量

```bash
# 复制环境变量示例文件
cp .env.example .env

# 编辑 .env 文件，配置以下必填项
cat > .env << EOF
# MySQL配置
MYSQL_ROOT_PASSWORD=your_mysql_root_password
MYSQL_USER=audituser
MYSQL_PASSWORD=auditpass123

# DeepSeek API配置（必需）
DEEPSEEK_API_KEY=sk-your-deepseek-api-key
DEEPSEEK_BASE_URL=https://api.deepseek.com
DEEPSEEK_MODEL=deepseek-chat

# JWT配置
JWT_SECRET=your-secret-key-at-least-256-bits-long-for-hs256
JWT_EXPIRATION=86400000
EOF
```

#### 2. 构建并启动所有服务

```bash
# 构建所有镜像（首次运行）
docker-compose build

# 启动所有服务
docker-compose up -d

# 查看服务状态
docker-compose ps
```

#### 3. 访问系统

| 服务 | 地址 | 说明 |
|------|------|------|
| 主应用 | http://localhost | 前端界面 |
| 后端API | http://localhost:8080 | REST API |
| Embedding | http://localhost:8000 | RAG服务 |
| API文档 | http://localhost:8000/docs | FastAPI Swagger文档 |

### 💻 方式二：本地开发

#### 前置准备

- Java 17+
- Node.js 18+
- Python 3.10+
- MySQL 8.0
- Redis 7.0

#### 1. 启动MySQL和Redis

```bash
# 使用Docker快速启动
docker run -d --name audit-mysql \
  -e MYSQL_ROOT_PASSWORD=rootpass123 \
  -e MYSQL_DATABASE=audit_translation \
  -p 3306:3306 \
  mysql:8.0

docker run -d --name audit-redis \
  -p 6379:6379 \
  redis:7-alpine
```

#### 2. 启动Embedding服务

```bash
cd embedding_service

# 安装Python依赖
pip install -r requirements.txt

# 配置API密钥
export DEEPSEEK_API_KEY=sk-your-api-key

# 启动服务
python app.py
# 服务运行在 http://localhost:8000
```

#### 3. 启动Spring Boot后端

```bash
# 配置application.yml中的数据库连接
# 编辑 src/main/resources/application.yml

# 启动后端
./mvnw spring-boot:run
# 或在IDE中直接运行
# 服务运行在 http://localhost:8080
```

#### 4. 启动Vue前端

```bash
cd frontend

# 安装依赖
npm install

# 启动开发服务器
npm run dev
# 服务运行在 http://localhost:5173
```

## 📋 核心功能详解

### 1. 🔐 用户认证系统

- **用户注册**：支持用户名、密码、邮箱注册
- **用户登录**：JWT Token认证
- **会话管理**：查看当前登录设备，支持强制登出指定设备或全部设备
- **个人资料**：查看和修改个人信息

### 2. 🔍 智能翻译

**RAG翻译流程**：

```
用户输入 → 意图识别 → 实体抽取 → 元数据过滤
    ↓
三路检索（向量/关键词/全文）→ RRF融合 → Reranker精排
    ↓
上下文组装 → DeepSeek LLM翻译 → 结果输出
```

**功能特点**：
- 支持中译英、英译中
- 自动识别源语言和目标语言
- 根据审计准则类型动态过滤检索范围
- 显示翻译参考的文档来源

### 3. 🤖 Agent报告生成

**LangGraph Agent架构**：

```
用户问题 → LLM决策 → [需查文档?] 
              ↓
         是 → RAG检索 → 生成报告
              ↓
         否 → 直接回答
```

**支持的问题类型**：
- 生成XXX的审计翻译实操报告
- 请帮我翻译XXX并生成报告
- XXX的审计流程是什么？

### 4. 📚 知识库管理

- **文档上传**：支持.docx和.txt格式
- **自动处理**：文档分割、清洗、向量化
- **索引管理**：查看已索引文档，删除不需要的文档
- **向量检索**：ChromaDB持久化存储

### 5. 📊 历史记录

- **翻译历史**：记录所有翻译内容，支持删除和清空
- **报告历史**：记录生成的报告，支持查看详情和删除

## 🔌 API接口

### 认证接口

| 方法 | 路径 | 说明 |
|------|------|------|
| POST | /api/auth/register | 用户注册 |
| POST | /api/auth/login | 用户登录 |
| POST | /api/auth/logout | 用户登出 |
| GET | /api/auth/profile | 获取个人资料 |

### 会话管理

| 方法 | 路径 | 说明 |
|------|------|------|
| GET | /api/session/list | 获取登录设备列表 |
| POST | /api/session/logout/{sessionId} | 登出指定设备 |
| POST | /api/session/logout-all | 登出所有设备 |

### 翻译接口

| 方法 | 路径 | 说明 |
|------|------|------|
| POST | /api/v1/translate | 翻译文本 |
| POST | /api/v1/query | RAG查询 |
| POST | /api/v1/search | 纯向量检索 |

### 文档管理

| 方法 | 路径 | 说明 |
|------|------|------|
| POST | /api/documents/upload | 上传文档 |
| GET | /api/documents | 获取文档列表 |
| DELETE | /api/documents/{source} | 删除文档 |

### 历史记录

| 方法 | 路径 | 说明 |
|------|------|------|
| GET | /api/history/translations | 获取翻译历史 |
| DELETE | /api/history/translations/{id} | 删除单条记录 |
| DELETE | /api/history/translations/clear | 清空翻译历史 |
| GET | /api/history/reports | 获取报告历史 |
| DELETE | /api/history/reports/{id} | 删除报告 |

## ⚙️ 环境变量配置

### 后端配置 (application.yml)

```yaml
spring:
  datasource:
    url: jdbc:mysql://localhost:3306/audit_translation
    username: audituser
    password: auditpass123
  data:
    redis:
      host: localhost
      port: 6379

deepseek:
  api-key: sk-your-api-key
  base-url: https://api.deepseek.com
  model: deepseek-chat

jwt:
  secret: your-secret-key-256-bits
  expiration: 86400000

embedding:
  base-url: http://localhost:8000
  timeout: 120000
```

### Embedding服务配置 (config.py)

```python
API_HOST = "0.0.0.0"
API_PORT = 8000

DEEPSEEK_API_KEY = "sk-your-api-key"
DEEPSEEK_BASE_URL = "https://api.deepseek.com"
DEEPSEEK_MODEL = "deepseek-chat"

# ChromaDB配置
CHROMA_COLLECTION_NAME = "audit_documents"

# 检索配置
INITIAL_TOP_K = 20   # 初始检索数量
FINAL_TOP_K = 5      # 最终返回数量
```

## 📦 技术栈版本

### 后端

| 组件 | 版本 |
|------|------|
| Java | 17 |
| Spring Boot | 4.0.5 |
| MyBatis | 3.0.4 |
| MySQL | 8.0 |
| Redis | 7.0 |
| JJWT | 0.12.5 |

### 前端

| 组件 | 版本 |
|------|------|
| Vue | 3.4+ |
| Element Plus | 2.5+ |
| TypeScript | 5.3+ |
| Vite | 5.0+ |
| Pinia | 2.1+ |
| Vue Router | 4.2+ |

### Embedding服务

| 组件 | 版本 |
|------|------|
| Python | 3.10+ |
| FastAPI | 0.135+ |
| LangChain | 1.2+ |
| LangGraph | 1.1+ |
| ChromaDB | 1.5+ |
| BGE-M3 | latest |
| Transformers | 4.57+ |

## 🎓 总结



### 前端开发
- ✅ Vue 3 组合式API（Composition API）
- ✅ TypeScript类型系统
- ✅ Element Plus组件库
- ✅ Pinia状态管理
- ✅ Vue Router路由守卫
- ✅ Axios/Fetch API调用

### 后端开发
- ✅ Spring Boot 4.0 RESTful API
- ✅ MyBatis数据库操作
- ✅ Spring Security安全框架
- ✅ JWT Token认证机制
- ✅ Redis缓存应用
- ✅ Spring Actuator健康检查

### RAG与AI
- ✅ RAG检索增强技术原理
- ✅ BGE-M3向量嵌入模型
- ✅ 混合检索策略（向量+关键词+全文）
- ✅ RRF融合算法
- ✅ Reranker精排模型
- ✅ LangChain框架应用
- ✅ LangGraph Agent开发

### DevOps
- ✅ Docker容器化部署
- ✅ Docker Compose服务编排
- ✅ 多阶段构建优化
- ✅ Nginx反向代理配置

