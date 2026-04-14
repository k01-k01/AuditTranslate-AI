"""
BGE-M3 Embedding模型封装
支持密集向量嵌入生成
"""
import logging
from typing import List, Union, Optional
import numpy as np
from collections import Counter
import re

from sentence_transformers import SentenceTransformer

import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from config import BGE_M3_MODEL_PATH

logger = logging.getLogger(__name__)


class BGEEmbeddingModel:
    """
    BGE-M3模型封装类
    支持生成密集向量
    """
    
    def __init__(self, model_path: str = BGE_M3_MODEL_PATH):
        """
        初始化BGE-M3模型
        
        Args:
            model_path: 模型文件路径
        """
        logger.info(f"正在加载BGE-M3模型 from: {model_path}")
        try:
            # 使用SentenceTransformer加载BGE-M3
            self.dense_model = SentenceTransformer(model_path)
            logger.info("BGE-M3密集向量模型加载成功")
            
            self.model_path = model_path
            logger.info("BGE-M3模型初始化完成")
        except Exception as e:
            logger.error(f"BGE-M3模型加载失败: {str(e)}")
            raise
    
    def embed_queries(self, texts: Union[str, List[str]]) -> np.ndarray:
        """
        为查询生成密集向量嵌入
        
        Args:
            texts: 单个文本或文本列表
            
        Returns:
            numpy数组，形状为 (n, embedding_dim)
        """
        if isinstance(texts, str):
            texts = [texts]
        
        try:
            embeddings = self.dense_model.encode(texts, normalize_embeddings=True)
            logger.debug(f"生成{len(texts)}个查询嵌入，维度: {embeddings.shape}")
            return embeddings
        except Exception as e:
            logger.error(f"生成查询嵌入失败: {str(e)}")
            raise
    
    def embed_documents(self, texts: Union[str, List[str]]) -> np.ndarray:
        """
        为文档生成密集向量嵌入
        
        Args:
            texts: 单个文本或文本列表
            
        Returns:
            numpy数组，形状为 (n, embedding_dim)
        """
        return self.embed_queries(texts)
    
    def embed_sparse(self, texts: Union[str, List[str]]) -> List[dict]:
        """
        为文本生成稀疏向量（基于TF-IDF的简单实现）
        用于BM25替代或增强检索
        
        Args:
            texts: 单个文本或文本列表
            
        Returns:
            稀疏向量列表，每项为 {token_id: weight} 字典
        """
        if isinstance(texts, str):
            texts = [texts]
        
        try:
            # 简单的TF-IDF风格稀疏表示
            sparse_vectors = []
            
            # 构建全局词汇表（使用token位置作为ID）
            # 这里使用简单的token化方式
            for text in texts:
                # 简单分词
                tokens = re.findall(r'\w+', text.lower())
                # 计算词频
                word_freq = Counter(tokens)
                # 转换为{position: weight}格式（简化版本）
                sparse_vec = {}
                for idx, word in enumerate(tokens):
                    # 使用简单的TF权重
                    sparse_vec[idx] = word_freq[word] / len(tokens)
                sparse_vectors.append(sparse_vec)
            
            logger.debug(f"生成{len(texts)}个稀疏嵌入")
            return sparse_vectors
        except Exception as e:
            logger.warning(f"生成稀疏嵌入失败: {str(e)}")
            return [{} for _ in texts]
    
    def get_embedding_dim(self) -> int:
        """获取嵌入向量维度"""
        return self.dense_model.get_sentence_embedding_dimension()
    
    def get_vocabulary_size(self) -> int:
        """获取词汇表大小"""
        return 250000  # BGE-M3默认词汇表大小


class BGEEmbeddings:
    """
    LangChain兼容的Embedding类
    用于ChromaDB等LangChain向量存储
    """
    
    def __init__(self, model_path: str = BGE_M3_MODEL_PATH):
        self.model = BGEEmbeddingModel(model_path)
    
    def embed_documents(self, texts: List[str]) -> List[List[float]]:
        """LangChain接口：嵌入文档列表"""
        embeddings = self.model.embed_documents(texts)
        return embeddings.tolist()
    
    def embed_query(self, text: str) -> List[float]:
        """LangChain接口：嵌入单个查询"""
        embedding = self.model.embed_queries(text)
        return embedding[0].tolist()
    
    def __call__(self, text: Union[str, List[str]]) -> Union[List[float], List[List[float]]]:
        """通用调用接口"""
        if isinstance(text, str):
            return self.embed_query(text)
        else:
            return self.embed_documents(text)
