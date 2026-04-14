"""
混合检索器
结合向量检索和BM25进行混合检索
"""
import logging
from typing import List, Dict, Any, Optional, Tuple
from langchain_core.documents import Document
from langchain_community.retrievers import BM25Retriever

import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from config import RRF_K_VALUE
from .chroma_client import get_chroma_client

logger = logging.getLogger(__name__)


class HybridRetriever:
    """
    混合检索器
    结合密集向量检索和BM25关键词检索
    """
    
    def __init__(
        self,
        vector_weight: float = 0.6,
        bm25_weight: float = 0.4,
        k: int = 20,
        filter: Optional[Dict] = None
    ):
        """
        初始化混合检索器
        
        Args:
            vector_weight: 向量检索权重
            bm25_weight: BM25检索权重
            k: 初始检索数量
            filter: 元数据过滤条件
        """
        self.vector_weight = vector_weight
        self.bm25_weight = bm25_weight
        self.k = k
        self.filter = filter
        
        # 获取ChromaDB客户端
        self.chroma_client = get_chroma_client()
        
        # 初始化向量检索器
        search_kwargs = {"k": k}
        if filter:
            search_kwargs["filter"] = filter
        
        self.vector_retriever = self.chroma_client.vectorstore.as_retriever(
            search_kwargs=search_kwargs
        )
        
        logger.info(f"混合检索器初始化完成: 向量权重={vector_weight}, BM25权重={bm25_weight}, k={k}, filter={filter}")
    
    def retrieve(self, query: str, return_separate: bool = False, filter: Optional[Dict] = None) -> List[Document]:
        """
        执行混合检索
        
        Args:
            query: 查询文本
            return_separate: 是否返回分离的结果（向量结果和BM25结果）
            filter: 元数据过滤条件
            
        Returns:
            检索结果列表，或 (vector_results, bm25_results) 元组
        """
        logger.info(f"执行混合检索: {query[:50]}...")
        
        # 合并过滤条件
        combined_filter = filter or self.filter
        
        try:
            # 如果有filter，使用直接API；否则使用retriever
            if combined_filter:
                vector_results = self.chroma_client.similarity_search(
                    query, k=self.k, filter=combined_filter
                )
            else:
                vector_results = self.vector_retriever.invoke(query)
            
            logger.debug(f"向量检索返回{len(vector_results)}个结果")
            
            # 尝试获取BM25检索结果
            bm25_results = self._bm25_retrieve(query)
            logger.debug(f"BM25检索返回{len(bm25_results)}个结果")
            
            # 如果需要返回分离结果
            if return_separate:
                return vector_results, bm25_results
            
            # 执行内部RRF融合
            if bm25_results:
                # 合并结果
                combined = self._merge_results(vector_results, bm25_results)
                logger.info(f"混合检索(RRF融合)完成，返回{len(combined)}个结果")
                return combined
            else:
                logger.info("BM25检索无结果，返回向量检索结果")
                return vector_results
                
        except Exception as e:
            logger.error(f"混合检索失败: {str(e)}")
            return []
    
    def _bm25_retrieve(self, query: str) -> List[Document]:
        """
        执行BM25检索
        
        Args:
            query: 查询文本
            
        Returns:
            BM25检索结果
        """
        try:
            # 创建BM25检索器
            # 注意：BM25需要文档列表，这里从向量存储中获取
            all_docs = self._get_all_documents()
            
            if not all_docs or len(all_docs) < 10:
                logger.warning("文档数量不足，跳过BM25检索")
                return []
            
            bm25_retriever = BM25Retriever.from_texts(
                texts=[doc.page_content for doc in all_docs],
                metadatas=[doc.metadata for doc in all_docs],
                k=self.k
            )
            
            results = bm25_retriever.invoke(query)
            logger.debug(f"BM25检索返回{len(results)}个结果")
            return results
            
        except Exception as e:
            logger.warning(f"BM25检索失败: {str(e)}")
            return []
    
    def _get_all_documents(self) -> List[Document]:
        """获取所有文档"""
        try:
            # 从向量存储中获取所有文档
            # ChromaDB没有直接的get_all方法，这里用搜索获取
            results = self.chroma_client.similarity_search("*", k=10000)
            return results
        except Exception as e:
            logger.error(f"获取所有文档失败: {str(e)}")
            return []
    
    def _merge_results(
        self,
        vector_results: List[Document],
        bm25_results: List[Document]
    ) -> List[Document]:
        """
        合并向量检索和BM25检索结果
        使用RRF（Reciprocal Rank Fusion）算法
        
        Args:
            vector_results: 向量检索结果
            bm25_results: BM25检索结果
            
        Returns:
            合并后的结果列表
        """
        logger.debug("开始合并检索结果（RRF融合）...")
        
        # 创建文档ID到文档的映射
        doc_map = {}
        
        # 添加向量检索结果
        for rank, doc in enumerate(vector_results):
            doc_id = self._get_doc_id(doc)
            doc_map[doc_id] = doc
            
        # 添加BM25检索结果
        for rank, doc in enumerate(bm25_results):
            doc_id = self._get_doc_id(doc)
            if doc_id in doc_map:
                # 如果文档已存在，合并元数据
                if 'bm25_rank' not in doc_map[doc_id].metadata:
                    doc_map[doc_id].metadata['bm25_rank'] = rank
            else:
                doc_map[doc_id] = doc
                doc_map[doc_id].metadata['bm25_rank'] = rank
        
        # 计算RRF分数
        doc_scores = {}
        
        for rank, doc in enumerate(vector_results):
            doc_id = self._get_doc_id(doc)
            # RRF分数 = 1 / (k + rank)
            rrf_score = self.vector_weight * (1 / (RRF_K_VALUE + rank + 1))
            doc_scores[doc_id] = doc_scores.get(doc_id, 0) + rrf_score
        
        for rank, doc in enumerate(bm25_results):
            doc_id = self._get_doc_id(doc)
            rrf_score = self.bm25_weight * (1 / (RRF_K_VALUE + rank + 1))
            doc_scores[doc_id] = doc_scores.get(doc_id, 0) + rrf_score
        
        # 按分数排序
        sorted_doc_ids = sorted(doc_scores.keys(), key=lambda x: doc_scores[x], reverse=True)
        
        # 返回排序后的文档
        result = [doc_map[doc_id] for doc_id in sorted_doc_ids]
        
        logger.debug(f"RRF融合完成，{len(result)}个文档参与排序")
        return result
    
    def _get_doc_id(self, doc: Document) -> str:
        """获取文档ID"""
        # 优先使用metadata中的id，否则使用内容hash
        if hasattr(doc, 'metadata') and 'id' in doc.metadata:
            return doc.metadata['id']
        return str(hash(doc.page_content))
    
    def invoke(self, query: str) -> List[Document]:
        """LangChain接口"""
        return self.retrieve(query)


# 测试
if __name__ == "__main__":
    logging.basicConfig(level=logging.DEBUG)
    
    # 创建混合检索器
    retriever = HybridRetriever(k=10)
    
    # 测试检索
    query = "商誉减值测试"
    results = retriever.retrieve(query)
    
    print(f"\n查询: {query}")
    print(f"检索结果数量: {len(results)}")
    
    for i, doc in enumerate(results[:5], 1):
        print(f"\n--- 结果{i} ---")
        print(doc.page_content[:150])
