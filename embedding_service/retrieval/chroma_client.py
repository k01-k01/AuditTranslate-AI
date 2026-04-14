"""
ChromaDB客户端封装
用于向量存储和检索
"""
import logging
from typing import List, Optional, Dict, Any
from pathlib import Path

import chromadb
from chromadb.config import Settings
from langchain_chroma import Chroma
from langchain_huggingface import HuggingFaceEmbeddings

import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from config import (
    CHROMA_COLLECTION_NAME,
    CHROMA_PERSIST_DIRECTORY,
    BGE_M3_MODEL_PATH
)

logger = logging.getLogger(__name__)


class ChromaDBClient:
    """
    ChromaDB客户端封装类
    提供向量存储和检索功能
    """
    
    _instance = None
    _vectorstore = None
    _embeddings = None
    
    def __new__(cls):
        """单例模式"""
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance
    
    def __init__(self):
        """初始化ChromaDB客户端"""
        if self._vectorstore is None:
            self._initialize()
    
    def _initialize(self):
        """初始化向量存储"""
        logger.info("初始化ChromaDB向量存储...")
        
        try:
            # 确保目录存在
            persist_dir = Path(CHROMA_PERSIST_DIRECTORY)
            persist_dir.mkdir(parents=True, exist_ok=True)
            
            # 初始化embedding模型
            self._embeddings = HuggingFaceEmbeddings(
                model_name=BGE_M3_MODEL_PATH,
                model_kwargs={'device': 'cpu'},
                encode_kwargs={'normalize_embeddings': True}
            )
            logger.info("Embedding模型加载成功")
            
            # 初始化ChromaDB向量存储
            self._vectorstore = Chroma(
                collection_name=CHROMA_COLLECTION_NAME,
                persist_directory=CHROMA_PERSIST_DIRECTORY,
                embedding_function=self._embeddings
            )
            
            # 获取collection信息
            count = self._vectorstore._collection.count()
            logger.info(f"ChromaDB初始化成功，集合名称: {CHROMA_COLLECTION_NAME}, 文档数量: {count}")
            
        except Exception as e:
            logger.error(f"ChromaDB初始化失败: {str(e)}")
            raise
    
    @property
    def vectorstore(self) -> Chroma:
        """获取向量存储实例"""
        return self._vectorstore
    
    @property
    def embeddings(self):
        """获取embedding模型"""
        return self._embeddings
    
    def get_collection_count(self) -> int:
        """获取集合中的文档数量"""
        try:
            return self._vectorstore._collection.count()
        except Exception as e:
            logger.error(f"获取文档数量失败: {str(e)}")
            return 0
    
    def similarity_search(
        self,
        query: str,
        k: int = 5,
        filter: Optional[Dict] = None,
        **kwargs
    ) -> List:
        """
        相似性搜索
        
        Args:
            query: 查询文本
            k: 返回的文档数量
            filter: 元数据过滤条件
            **kwargs: 其他参数
            
        Returns:
            文档列表
        """
        logger.debug(f"执行相似性搜索: {query[:30]}..., k={k}")
        
        try:
            results = self._vectorstore.similarity_search(
                query=query,
                k=k,
                filter=filter,
                **kwargs
            )
            logger.debug(f"相似性搜索完成，返回{len(results)}个结果")
            return results
        except Exception as e:
            logger.error(f"相似性搜索失败: {str(e)}")
            return []
    
    def similarity_search_with_score(
        self,
        query: str,
        k: int = 5,
        filter: Optional[Dict] = None,
        **kwargs
    ) -> List[tuple]:
        """
        带分数的相似性搜索
        
        Args:
            query: 查询文本
            k: 返回的文档数量
            filter: 元数据过滤条件
            **kwargs: 其他参数
            
        Returns:
            (文档, 分数) 元组列表
        """
        logger.debug(f"执行带分数的相似性搜索: {query[:30]}..., k={k}")
        
        try:
            results = self._vectorstore.similarity_search_with_score(
                query=query,
                k=k,
                filter=filter,
                **kwargs
            )
            logger.debug(f"带分数搜索完成，返回{len(results)}个结果")
            return results
        except Exception as e:
            logger.error(f"带分数搜索失败: {str(e)}")
            return []
    
    def add_documents(
        self,
        texts: List[str],
        metadatas: Optional[List[Dict]] = None,
        ids: Optional[List[str]] = None
    ) -> List[str]:
        """
        添加文档到向量存储
        
        Args:
            texts: 文档文本列表
            metadatas: 元数据列表
            ids: 文档ID列表
            
        Returns:
            添加的文档ID列表
        """
        logger.info(f"添加{len(texts)}个文档到向量存储...")
        
        try:
            # 生成文档ID
            if ids is None:
                ids = [f"doc_{i}_{hash(text) % 100000}" for i, text in enumerate(texts)]
            
            # 添加文档
            self._vectorstore.add_texts(
                texts=texts,
                metadatas=metadatas,
                ids=ids
            )
            
            logger.info(f"文档添加成功，ID: {ids[:5]}...")
            return ids
            
        except Exception as e:
            logger.error(f"文档添加失败: {str(e)}")
            raise
    
    def delete_collection(self):
        """删除整个集合"""
        try:
            self._vectorstore.delete_collection()
            logger.info("集合删除成功")
        except Exception as e:
            logger.error(f"集合删除失败: {str(e)}")
    
    def reset(self):
        """重置向量存储"""
        try:
            self._vectorstore.reset()
            logger.info("向量存储重置成功")
        except Exception as e:
            logger.error(f"向量存储重置失败: {str(e)}")


def get_chroma_client() -> ChromaDBClient:
    """获取ChromaDB客户端单例"""
    return ChromaDBClient()


# 测试
if __name__ == "__main__":
    logging.basicConfig(level=logging.DEBUG)
    
    # 获取客户端
    client = get_chroma_client()
    
    print(f"集合文档数量: {client.get_collection_count()}")
    
    # 测试搜索
    results = client.similarity_search("商誉减值", k=3)
    print(f"\n搜索结果数量: {len(results)}")
    for i, doc in enumerate(results, 1):
        print(f"\n--- 结果{i} ---")
        print(doc.page_content[:200])
