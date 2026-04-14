"""
Embedding Service FastAPI应用
提供RAG检索和翻译的REST API接口
"""
import logging
import sys
import os
from typing import List, Optional, Dict, Any
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field

# 添加项目路径
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from config import API_HOST, API_PORT, INITIAL_TOP_K, FINAL_TOP_K, CHROMA_COLLECTION_NAME
from services.rag_service import RAGService, get_rag_service
from services.document_service import get_document_service
from retrieval.chroma_client import ChromaDBClient
from agents.report_agent import get_report_agent

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s [%(levelname)s] %(message)s'
)
logger = logging.getLogger(__name__)

# 创建FastAPI应用
app = FastAPI(
    title="审计翻译RAG服务",
    description="基于LangChain和DeepSeek的审计文档翻译检索增强生成服务",
    version="1.0.0"
)

# 配置CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 全局变量
_rag_service = None


@app.on_event("startup")
async def startup_event():
    """应用启动时初始化"""
    global _rag_service
    
    logger.info("=" * 60)
    logger.info("启动Embedding Service...")
    logger.info("=" * 60)
    
    try:
        # 初始化RAG服务
        _rag_service = get_rag_service()
        logger.info("RAG服务初始化成功")
        
        # 检查向量存储状态
        chroma_client = ChromaDBClient()
        doc_count = chroma_client.get_collection_count()
        logger.info(f"向量数据库文档数: {doc_count}")
        
        if doc_count == 0:
            logger.warning("向量数据库为空，请先运行 init_vectorstore.py 初始化数据")
        
        logger.info("=" * 60)
        logger.info("Embedding Service 启动成功！")
        logger.info("=" * 60)
        
    except Exception as e:
        logger.error(f"启动失败: {str(e)}")
        import traceback
        traceback.print_exc()


@app.on_event("shutdown")
async def shutdown_event():
    """应用关闭时的清理"""
    logger.info("Embedding Service 关闭...")


# ============ 请求/响应模型 ============

class QueryRequest(BaseModel):
    """查询请求模型"""
    query: str = Field(..., description="用户查询文本")
    use_reranker: bool = Field(default=True, description="是否使用Reranker精排")
    top_k: int = Field(default=5, description="返回结果数量", ge=1, le=20)


class QueryResponse(BaseModel):
    """查询响应模型"""
    success: bool
    query: str
    answer: str
    intent: Optional[Dict[str, Any]] = None
    entities: Optional[Dict[str, Any]] = None
    document_count: int
    documents: List[Dict[str, Any]]
    processing_time: float


class TranslateRequest(BaseModel):
    """翻译请求模型"""
    text: str = Field(..., description="待翻译文本")
    source_lang: str = Field(default="auto", description="源语言")
    target_lang: str = Field(default="中文", description="目标语言")


class TranslateResponse(BaseModel):
    """翻译响应模型"""
    success: bool
    original_text: str
    translated_text: str
    source_lang: str
    target_lang: str
    documents: List[Dict[str, Any]]


class SearchRequest(BaseModel):
    """检索请求模型"""
    query: str = Field(..., description="检索查询")
    top_k: int = Field(default=10, description="返回结果数量", ge=1, le=50)


class SearchResponse(BaseModel):
    """检索响应模型"""
    success: bool
    query: str
    results: List[Dict[str, Any]]


class HealthResponse(BaseModel):
    """健康检查响应"""
    status: str
    vectorstore_docs: int
    rag_service_ready: bool


class AgentRequest(BaseModel):
    """Agent请求模型"""
    query: str = Field(..., description="用户的问题")


class AgentResponse(BaseModel):
    """Agent响应模型"""
    success: bool
    query: str
    output: str
    intermediate_steps: List[Dict[str, Any]]
    processing_time: float


# ============ API接口 ============

@app.get("/", tags=["首页"])
async def root():
    """首页"""
    return {
        "service": "审计翻译RAG服务",
        "version": "1.0.0",
        "docs": "/docs",
        "endpoints": {
            "query": "/api/v1/query - RAG查询",
            "translate": "/api/v1/translate - 翻译",
            "search": "/api/v1/search - 纯检索",
            "health": "/health - 健康检查"
        }
    }


@app.get("/health", response_model=HealthResponse, tags=["系统"])
async def health_check():
    """健康检查"""
    try:
        chroma_client = ChromaDBClient()
        doc_count = chroma_client.get_collection_count()
        
        return HealthResponse(
            status="healthy",
            vectorstore_docs=doc_count,
            rag_service_ready=_rag_service is not None
        )
    except Exception as e:
        logger.error(f"健康检查失败: {str(e)}")
        return HealthResponse(
            status="unhealthy",
            vectorstore_docs=0,
            rag_service_ready=False
        )


@app.get("/api/v1/health", response_model=HealthResponse, tags=["系统"])
async def health_check_v1():
    """API v1 健康检查"""
    return await health_check()


@app.post("/api/v1/query", response_model=QueryResponse, tags=["RAG"])
async def rag_query(request: QueryRequest):
    """
    RAG查询接口
    
    执行完整的RAG流程：
    1. 意图识别
    2. 实体抽取
    3. 三路检索
    4. RRF融合
    5. Reranker精排
    6. LLM生成回答
    """
    import time
    start_time = time.time()
    
    logger.info(f"收到RAG查询请求: {request.query[:50]}...")
    
    try:
        if _rag_service is None:
            raise HTTPException(status_code=503, detail="RAG服务未初始化")
        
        # 执行RAG流程
        result = _rag_service.process_query(request.query)
        
        # 格式化文档结果
        docs = []
        for doc in result.get("reranked_documents", []):
            docs.append({
                "content": doc.page_content[:500] if len(doc.page_content) > 500 else doc.page_content,
                "source": doc.metadata.get("source", "未知"),
                "chunk_id": doc.metadata.get("chunk_id", 0)
            })
        
        processing_time = time.time() - start_time
        
        return QueryResponse(
            success=True,
            query=request.query,
            answer=result.get("final_answer", "处理失败"),
            intent=result.get("intent"),
            entities=result.get("entities"),
            document_count=len(docs),
            documents=docs,
            processing_time=round(processing_time, 2)
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"RAG查询失败: {str(e)}")
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/v1/translate", response_model=TranslateResponse, tags=["翻译"])
async def translate(request: TranslateRequest):
    """
    翻译接口
    
    完整流程：
    1. 意图识别
    2. 实体抽取
    3. 元数据过滤
    4. 三路检索
    5. RRF融合
    6. Reranker精排
    7. LLM生成翻译
    """
    import time
    from chains.answer_chain import generate_translation
    from chains.intent_chain import detect_intent
    from chains.entity_chain import extract_entities
    from services.multi_retrieval import get_multi_retriever
    
    start_time = time.time()
    
    logger.info(f"收到翻译请求: {request.text[:50]}...")
    
    try:
        # ====== 步骤1：意图识别 ======
        logger.info("[步骤1] 执行意图识别...")
        intent_result = detect_intent(request.text)
        logger.info(f"意图识别完成: {intent_result.intent}, 置信度: {intent_result.confidence}")
        
        # 如果用户没有明确指定语言，使用识别的语言
        source_lang = request.source_lang
        target_lang = request.target_lang
        
        if source_lang == "auto":
            source_lang = intent_result.source_lang
            target_lang = intent_result.target_lang
        
        # ====== 步骤2：实体抽取 ======
        logger.info("[步骤2] 执行实体抽取...")
        entity_result = extract_entities(request.text)
        logger.info(f"实体抽取完成: {len(entity_result.entities)}个实体")
        
        # 提取实体关键词用于增强检索
        entity_keywords = []
        for entity in entity_result.entities:
            if entity.english:
                entity_keywords.append(entity.english.lower())
            if entity.chinese:
                entity_keywords.append(entity.chinese)
        
        logger.info(f"实体关键词: {entity_keywords[:5]}")
        
        # ====== 步骤3：元数据过滤（基于LangChain + ChromaDB）======
        logger.info("[步骤3] 构建元数据过滤条件...")
        # 根据实体类型构建过滤条件
        # 实体类型：accounting_term(会计术语)、standard(审计准则)、regulation(法规)
        metadata_filter = None
        entity_types = [e.type for e in entity_result.entities if e.type]
        
        # 如果抽取出审计准则类型实体，构建filter优先检索相关文档
        if 'standard' in entity_types:
            # 提取准则编号如 IFRS 3, US GAAP, ISA 315
            standards = [e.english or e.chinese for e in entity_result.entities 
                       if e.type == 'standard']
            if standards:
                # 使用OR条件过滤源文档
                metadata_filter = {
                    "$or": [
                        {"source": {"$contains": s}} for s in standards if s
                    ]
                }
                logger.info(f"审计准则过滤: {standards}")
        
        # ====== 步骤4：三路检索 ======
        logger.info("[步骤4] 执行三路检索（带元数据过滤）...")
        multi_retriever = get_multi_retriever()
        docs, retrieval_info = multi_retriever.retrieve(
            request.text,
            metadata_filter=metadata_filter,
            entity_keywords=entity_keywords
        )
        
        logger.info(f"三路检索完成: 路A={retrieval_info['path_a']['doc_count']}个, "
                   f"路B={retrieval_info['path_b']['doc_count']}个, "
                   f"路C={retrieval_info['path_c']['doc_count']}个")
        
        # ====== 步骤5-6：RRF融合和Reranker精排已在multi_retriever中完成 =====
        logger.info("[步骤5-6] RRF融合和精排已在多路检索中完成")
        
        # ====== 步骤7：LLM生成翻译 ======
        logger.info("[步骤7] 生成翻译...")
        translated = generate_translation(
            request.text,
            source_lang,
            target_lang,
            docs
        )
        
        # 格式化文档（添加检索路径信息）
        ref_docs = []
        for doc in docs[:5]:
            ref_docs.append({
                "content": doc.page_content[:300],
                "source": doc.metadata.get("source", "未知"),
                "retrieval_path": doc.metadata.get("retrieval_path", "?"),
                "path_label": doc.metadata.get("path_label", "")
            })
        
        processing_time = time.time() - start_time
        
        logger.info(f"翻译完成，耗时: {processing_time:.2f}秒")
        
        return TranslateResponse(
            success=True,
            original_text=request.text,
            translated_text=translated,
            source_lang=source_lang,
            target_lang=target_lang,
            documents=ref_docs
        )
        
    except Exception as e:
        logger.error(f"翻译失败: {str(e)}")
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/v1/search", response_model=SearchResponse, tags=["检索"])
async def search(request: SearchRequest):
    """
    纯检索接口
    
    只执行检索流程，不进行LLM生成
    """
    import time
    from retrieval.hybrid_retriever import HybridRetriever
    
    start_time = time.time()
    
    logger.info(f"收到检索请求: {request.query[:50]}...")
    
    try:
        # 执行检索
        retriever = HybridRetriever(k=request.top_k)
        docs = retriever.retrieve(request.query)
        
        # 格式化结果
        results = []
        for i, doc in enumerate(docs, 1):
            results.append({
                "rank": i,
                "content": doc.page_content,
                "source": doc.metadata.get("source", "未知"),
                "chunk_id": doc.metadata.get("chunk_id", 0)
            })
        
        processing_time = time.time() - start_time
        
        logger.info(f"检索完成，返回{len(results)}个结果，耗时: {processing_time:.2f}秒")
        
        return SearchResponse(
            success=True,
            query=request.query,
            results=results
        )
        
    except Exception as e:
        logger.error(f"检索失败: {str(e)}")
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/v1/status", tags=["系统"])
async def get_status():
    """获取服务状态"""
    try:
        chroma_client = ChromaDBClient()
        doc_count = chroma_client.get_collection_count()
        
        return {
            "service": "审计翻译RAG服务",
            "version": "1.0.0",
            "status": "running",
            "vectorstore": {
                "document_count": doc_count,
                "collection": CHROMA_COLLECTION_NAME
            },
            "config": {
                "initial_top_k": INITIAL_TOP_K,
                "final_top_k": FINAL_TOP_K
            }
        }
        
    except Exception as e:
        logger.error(f"获取状态失败: {str(e)}")
        return {
            "service": "审计翻译RAG服务",
            "status": "error",
            "error": str(e)
        }


@app.post("/api/v1/agent/report", response_model=AgentResponse, tags=["Agent"])
async def generate_report(request: AgentRequest):
    """
    Agent报告生成接口
    
    使用 LangChain Agent + Function Calling：
    1. LLM 自动决策是否需要查文档
    2. 如需查文档，调用 rag_search 工具（执行完整RAG流程）
    3. 根据检索结果生成审计翻译实操报告
    
    支持的问题类型：
    - 生成XXX的审计翻译实操报告
    - 请帮我翻译XXX并生成报告
    - XXX的审计流程是什么？
    """
    import time
    start_time = time.time()
    
    logger.info("=" * 60)
    logger.info(f"收到Agent报告生成请求: {request.query[:50]}...")
    logger.info("=" * 60)
    
    try:
        # 获取Agent
        agent = get_report_agent()
        
        # 执行Agent
        result = agent.run(request.query)
        
        processing_time = time.time() - start_time
        
        return AgentResponse(
            success=result["success"],
            query=request.query,
            output=result.get("output", ""),
            intermediate_steps=result.get("intermediate_steps", []),
            processing_time=round(processing_time, 2)
        )
        
    except Exception as e:
        logger.error(f"Agent报告生成失败: {str(e)}")
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/v1/agent/tools", tags=["Agent"])
async def list_tools():
    """
    获取Agent可用工具列表
    
    返回所有可用的 LangChain Tools
    """
    try:
        from tools.rag_tools import get_all_tools
        
        tools = get_all_tools()
        
        return {
            "success": True,
            "tools": [
                {
                    "name": tool.name,
                    "description": tool.description[:200] + "..." if len(tool.description) > 200 else tool.description
                }
                for tool in tools
            ]
        }
        
    except Exception as e:
        logger.error(f"获取工具列表失败: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


# ============ 文档管理接口 ============

from fastapi import UploadFile, File


class DocumentUploadResponse(BaseModel):
    """文档上传响应"""
    success: bool
    uploaded: int
    total_chunks: int
    files: List[Dict[str, Any]]


class DocumentListResponse(BaseModel):
    """文档列表响应"""
    success: bool
    total_count: int
    documents: List[Dict[str, Any]]


class DocumentDeleteResponse(BaseModel):
    """文档删除响应"""
    success: bool
    source: str
    deleted: int
    message: Optional[str] = None


@app.post("/api/v1/documents/upload", response_model=DocumentUploadResponse, tags=["文档管理"])
async def upload_documents(files: List[UploadFile] = File(...)):
    """
    上传文档并向量化
    
    支持 .docx 和 .txt 格式的文件上传。
    文档将被自动分割、清洗并存储到向量数据库中。
    
    - **files**: 文件列表，支持多文件同时上传
    """
    logger.info(f"收到文档上传请求，共 {len(files)} 个文件")
    
    try:
        doc_service = get_document_service()
        results = []
        total_chunks = 0
        
        for file in files:
            # 检查文件类型
            filename = file.filename
            if not filename:
                filename = f"upload_{hash(file) % 10000}.bin"
            
            ext = Path(filename).suffix.lower()
            if ext not in ['.docx', '.txt']:
                logger.warning(f"跳过不支持的文件格式: {filename}")
                results.append({
                    'filename': filename,
                    'success': False,
                    'error': f'不支持的文件格式: {ext}，仅支持 .docx 和 .txt'
                })
                continue
            
            # 读取文件内容
            content = await file.read()
            
            try:
                # 处理文件
                result = doc_service.process_and_add_file(content, filename)
                results.append(result)
                total_chunks += result.get('chunks', 0)
                logger.info(f"文件处理成功: {filename}, 块数: {result.get('chunks', 0)}")
            except Exception as e:
                logger.error(f"处理文件失败: {filename}, 错误: {str(e)}")
                results.append({
                    'filename': filename,
                    'success': False,
                    'error': str(e)
                })
        
        # 统计成功数量
        uploaded_count = sum(1 for r in results if r.get('success', False))
        
        return DocumentUploadResponse(
            success=True,
            uploaded=uploaded_count,
            total_chunks=total_chunks,
            files=results
        )
        
    except Exception as e:
        logger.error(f"文档上传失败: {str(e)}")
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/v1/documents", response_model=DocumentListResponse, tags=["文档管理"])
async def list_documents():
    """
    获取已索引的文档列表
    
    返回向量数据库中所有已索引的文档来源及其块数统计。
    """
    try:
        doc_service = get_document_service()
        documents = doc_service.get_document_list()
        
        return DocumentListResponse(
            success=True,
            total_count=len(documents),
            documents=documents
        )
        
    except Exception as e:
        logger.error(f"获取文档列表失败: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@app.delete("/api/v1/documents/{source}", response_model=DocumentDeleteResponse, tags=["文档管理"])
async def delete_document(source: str):
    """
    删除指定来源的文档
    
    删除向量数据库中所有来自指定源的文档。
    
    - **source**: 文档来源（文件名）
    """
    logger.info(f"收到删除文档请求: {source}")
    
    try:
        # URL解码source参数
        import urllib.parse
        source = urllib.parse.unquote(source)
        
        doc_service = get_document_service()
        result = doc_service.delete_documents_by_source(source)
        
        if result.get('success'):
            return DocumentDeleteResponse(
                success=True,
                source=source,
                deleted=result.get('deleted', 0),
                message=result.get('message')
            )
        else:
            raise HTTPException(status_code=500, detail=result.get('error', '删除失败'))
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"删除文档失败: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


# ============ 异常处理 ============

@app.exception_handler(HTTPException)
async def http_exception_handler(request, exc):
    """HTTP异常处理"""
    return JSONResponse(
        status_code=exc.status_code,
        content={
            "success": False,
            "error": exc.detail,
            "status_code": exc.status_code
        }
    )


@app.exception_handler(Exception)
async def general_exception_handler(request, exc):
    """通用异常处理"""
    logger.error(f"未处理的异常: {str(exc)}")
    import traceback
    traceback.print_exc()
    
    return JSONResponse(
        status_code=500,
        content={
            "success": False,
            "error": str(exc),
            "status_code": 500
        }
    )


# ============ 主程序 ============

def main():
    """主程序入口"""
    import uvicorn
    
    logger.info("=" * 60)
    logger.info("启动 Embedding Service API 服务器...")
    logger.info(f"监听地址: {API_HOST}:{API_PORT}")
    logger.info("=" * 60)
    
    uvicorn.run(
        "app:app",
        host=API_HOST,
        port=API_PORT,
        reload=False,
        log_level="info"
    )


if __name__ == "__main__":
    main()
