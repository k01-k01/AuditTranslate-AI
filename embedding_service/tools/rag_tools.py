"""
RAG 检索工具
使用 LangChain 的 BaseTool 实现
"""
import logging
from typing import Type
from pydantic import BaseModel, Field
from langchain_core.tools import BaseTool
from langchain_core.callbacks import CallbackManagerForToolRun

import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from config import FINAL_TOP_K
from services.multi_retrieval import get_multi_retriever
from chains.answer_chain import format_context

logger = logging.getLogger(__name__)


class RAGSearchInput(BaseModel):
    """RAG检索工具输入"""
    query: str = Field(description="用户的问题或查询内容")
    top_k: int = Field(default=5, description="返回的文档数量，默认为5")


class RAGSearchTool(BaseTool):
    """
    RAG文档检索工具
    
    当需要从知识库中查找相关信息时使用此工具。
    此工具会执行完整的RAG流程：
    1. 意图识别
    2. 实体抽取
    3. 元数据过滤
    4. 三路检索（原始查询、查询重写、HyDE）
    5. RRF融合
    6. Reranker精排
    7. 返回top-K文档
    
    返回格式化的文档内容，可直接用于回答问题或生成报告。
    """
    
    name: str = "rag_search"
    description: str = """根据用户问题检索知识库文档。

当需要从审计翻译知识库中查找相关信息来回答问题、生成报告或翻译时使用。

输入参数：
- query: 用户的问题（必填）
- top_k: 返回的文档数量，默认为5

返回：包含相关文档内容的字符串，每个文档包含来源和内容。
"""
    
    args_schema: Type[BaseModel] = RAGSearchInput
    
    def _run(
        self,
        query: str,
        top_k: int = 5,
        run_manager: CallbackManagerForToolRun | None = None
    ) -> str:
        """执行RAG检索"""
        logger.info(f"=" * 60)
        logger.info(f"RAG检索工具被调用: {query[:50]}...")
        logger.info(f"=" * 60)
        
        try:
            # 调用多路检索器
            multi_retriever = get_multi_retriever(
                initial_top_k=50,
                final_top_k=top_k,
                use_reranker=True
            )
            
            # 执行检索
            docs, retrieval_info = multi_retriever.retrieve(query)
            
            # 格式化结果
            result = format_context(docs)
            
            logger.info(f"RAG检索完成，返回{len(docs)}个文档")
            logger.info(f"=" * 60)
            
            return result
            
        except Exception as e:
            logger.error(f"RAG检索失败: {str(e)}")
            import traceback
            traceback.print_exc()
            return f"检索失败: {str(e)}"
    
    async def _arun(
        self,
        query: str,
        top_k: int = 5,
        run_manager: CallbackManagerForToolRun | None = None
    ) -> str:
        """异步执行RAG检索"""
        return self._run(query, top_k, run_manager)


# 创建工具实例
rag_search_tool = RAGSearchTool()


def get_all_tools():
    """获取所有可用工具"""
    return [rag_search_tool]


# 测试
if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    
    tool = RAGSearchTool()
    
    # 测试检索
    query = "商誉减值测试的步骤是什么？"
    result = tool.run(query)
    
    print(f"\n查询: {query}")
    print(f"\n检索结果:")
    print(result[:500] if len(result) > 500 else result)
