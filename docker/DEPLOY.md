# 🚀 Docker部署指南

本指南将帮助你在Docker容器中部署审计翻译系统。

## 📋 前置要求

- Docker 20.10+
- Docker Compose 2.0+
- 至少4GB可用内存
- 20GB可用磁盘空间

## 📁 项目结构

```
demo_test/
├── Dockerfile.backend      # Spring Boot后端Dockerfile
├── Dockerfile.embedding   # Embedding服务Dockerfile
├── Dockerfile.frontend    # Vue前端Dockerfile
├── docker-compose.yml     # Docker编排配置
├── docker/
│   └── nginx.conf         # Nginx配置
├── .env.example           # 环境变量示例
└── src/                   # 后端源代码
    └── main/resources/
        └── schema.sql     # 数据库初始化脚本
```

## 🚀 快速开始

### 1. 复制环境变量文件

```bash
cp .env.example .env
```

编辑 `.env` 文件，填入你的配置：

```env
# MySQL配置
MYSQL_ROOT_PASSWORD=your-mysql-root-password
MYSQL_USER=your-mysql-user
MYSQL_PASSWORD=your-mysql-password

# DeepSeek API配置（必需）
DEEPSEEK_API_KEY=sk-your-actual-api-key
```

### 2. 构建并启动所有服务

```bash
docker-compose up -d --build
```

这将构建所有镜像并启动5个容器：
- `audit-mysql` - MySQL 8.0数据库
- `audit-redis` - Redis 7缓存
- `audit-embedding` - Python Embedding服务
- `audit-backend` - Spring Boot后端
- `audit-frontend` - Vue前端 (Nginx)

### 3. 查看服务状态

```bash
docker-compose ps
```

### 4. 查看日志

```bash
# 查看所有服务日志
docker-compose logs -f

# 查看特定服务日志
docker-compose logs -f backend
docker-compose logs -f embedding
```

## 🌐 访问服务

| 服务 | 地址 | 说明 |
|------|------|------|
| 前端 | http://localhost | 主应用界面 |
| 后端API | http://localhost:8080 | REST API |
| Embedding | http://localhost:8000 | RAG服务 |
| API文档 | http://localhost:8000/docs | FastAPI文档 |

## 🔧 常用命令

### 启动服务
```bash
docker-compose up -d
```

### 停止服务
```bash
docker-compose down
```

### 停止服务并删除数据卷
```bash
docker-compose down -v
```

### 重启服务
```bash
docker-compose restart
```

### 重新构建
```bash
docker-compose up -d --build --force-recreate
```

### 进入容器
```bash
docker exec -it audit-backend /bin/sh
docker exec -it audit-embedding /bin/bash
```

## 🔍 故障排查

### 容器启动失败

1. 检查日志：
```bash
docker-compose logs service_name
```

2. 常见问题：

- **MySQL连接失败**：等待MySQL完全启动，通常需要10-20秒
- **Embedding服务启动慢**：首次启动需要下载BGE-M3模型（约2-3分钟）
- **端口冲突**：确保80、3306、6379、8080、8000端口未被占用

### 数据库初始化

数据库会在首次启动时自动初始化。如果需要手动初始化：

```bash
docker exec -i audit-mysql mysql -uroot -p"$MYSQL_ROOT_PASSWORD" < src/main/resources/schema.sql
```

### 清理所有数据重新开始

```bash
docker-compose down -v
docker system prune -f
docker volume prune -f
```

## 🔐 安全建议

1. **不要提交`.env`文件到Git**
   ```
   echo ".env" >> .gitignore
   ```

2. **生产环境使用更强的密码**

3. **限制MySQL端口访问**
   只在需要时暴露3306端口

4. **定期更新基础镜像**

## 📊 数据持久化

以下数据会被持久化到Docker卷：

| 卷名 | 用途 |
|------|------|
| mysql_data | MySQL数据库文件 |
| redis_data | Redis数据 |
| embedding_models | Hugging Face模型缓存 |
| embedding_data | Chroma向量数据库 |
| backend_logs | 后端日志 |

查看卷：
```bash
docker volume ls | grep audit
```

## 🏗️ 架构说明

```
                          ┌─────────────┐
                          │   Nginx     │
                          │  (Frontend) │
                          │   :80       │
                          └──────┬──────┘
                                 │
                    ┌────────────┼────────────┐
                    │            │            │
                    ▼            ▼            ▼
              ┌──────────┐ ┌──────────┐ ┌─────────────┐
              │  MySQL   │ │  Redis   │ │  Embedding  │
              │  :3306   │ │  :6379   │ │   :8000     │
              └──────────┘ └──────────┘ └──────┬──────┘
                                               │
                                               ▼
                                         ┌──────────┐
                                         │ Backend  │
                                         │  :8080   │
                                         └──────────┘
```

## 📞 获取帮助

如有问题，请检查：
1. Docker日志：`docker-compose logs`
2. 容器状态：`docker-compose ps`
3. 资源使用：`docker stats`
