"""
BGE-Reranker-v2-M3模型封装
用于对检索结果进行精排
"""
import logging
from typing import List, Tuple, Union
import torch
import numpy as np

from transformers import AutoModelForSequenceClassification, AutoTokenizer

import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from config import BGE_RERANKER_MODEL_PATH

logger = logging.getLogger(__name__)


class BGERerankerModel:
    """
    BGE-Reranker模型封装类
    用于对文档进行相关性评分和排序
    """
    
    def __init__(self, model_path: str = BGE_RERANKER_MODEL_PATH):
        """
        初始化BGE-Reranker模型
        
        Args:
            model_path: 模型文件路径
        """
        logger.info(f"正在加载BGE-Reranker模型 from: {model_path}")
        try:
            # 加载tokenizer和模型
            self.tokenizer = AutoTokenizer.from_pretrained(model_path)
            self.model = AutoModelForSequenceClassification.from_pretrained(model_path)
            
            # 设置设备
            self.device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
            self.model.to(self.device)
            self.model.eval()
            
            logger.info(f"BGE-Reranker模型加载成功，设备: {self.device}")
        except Exception as e:
            logger.error(f"BGE-Reranker模型加载失败: {str(e)}")
            raise
    
    def rerank(
        self,
        query: str,
        documents: List[str],
        top_k: int = 10
    ) -> List[Tuple[int, float, str]]:
        """
        对文档进行重排序
        
        Args:
            query: 查询文本
            documents: 文档列表
            top_k: 返回前k个最相关的文档
            
        Returns:
            List of (doc_index, score, document) tuples, 按分数降序排列
        """
        if not documents:
            logger.warning("文档列表为空，跳过重排序")
            return []
        
        logger.info(f"开始重排序: 查询长度={len(query)}, 文档数量={len(documents)}")
        
        try:
            # 构建query-document对
            pairs = [[query, doc] for doc in documents]
            
            # 批量编码
            inputs = self.tokenizer(
                pairs,
                padding=True,
                truncation=True,
                max_length=512,
                return_tensors="pt"
            )
            
            # 移动到设备
            inputs = {k: v.to(self.device) for k, v in inputs.items()}
            
            # 推理
            with torch.no_grad():
                outputs = self.model(**inputs)
                scores = outputs.logits.squeeze(-1).cpu().numpy()
            
            # 处理单个文档情况
            if len(documents) == 1:
                scores = [float(scores)]
            else:
                scores = scores.tolist()
            
            # 排序并返回top_k
            doc_scores = list(zip(range(len(documents)), scores, documents))
            doc_scores.sort(key=lambda x: x[1], reverse=True)
            
            result = doc_scores[:top_k]
            logger.info(f"重排序完成，返回{len(result)}个结果")
            
            return result
            
        except Exception as e:
            logger.error(f"重排序失败: {str(e)}")
            # 失败时返回原始顺序
            return [(i, 1.0, doc) for i, doc in enumerate(documents[:top_k])]
    
    def compute_score(self, query: str, document: str) -> float:
        """
        计算单个query-document对的分数
        
        Args:
            query: 查询文本
            document: 文档文本
            
        Returns:
            相关性分数
        """
        try:
            inputs = self.tokenizer(
                [query],
                [document],
                padding=True,
                truncation=True,
                max_length=512,
                return_tensors="pt"
            )
            
            inputs = {k: v.to(self.device) for k, v in inputs.items()}
            
            with torch.no_grad():
                output = self.model(**inputs)
                score = output.logits.squeeze(-1).cpu().item()
            
            return float(score)
        except Exception as e:
            logger.error(f"分数计算失败: {str(e)}")
            return 0.0


class BGEReranker:
    """
    LangChain兼容的Reranker类
    实现LangChain的BaseDocumentCompressor接口
    """
    
    def __init__(
        self,
        model_path: str = BGE_RERANKER_MODEL_PATH,
        top_k: int = 5
    ):
        """
        初始化BGE-Reranker
        
        Args:
            model_path: 模型路径
            top_k: 返回的top-k结果数
        """
        self.model = BGERerankerModel(model_path)
        self.top_k = top_k
    
    def compress_documents(
        self,
        documents: List,
        query: str
    ) -> List:
        """
        LangChain兼容的文档压缩接口
        
        Args:
            documents: Document对象列表
            query: 查询文本
            
        Returns:
            排序后的Document列表
        """
        # 提取文档内容
        doc_texts = [doc.page_content if hasattr(doc, 'page_content') else str(doc) for doc in documents]
        
        # 重排序
        reranked = self.model.rerank(query, doc_texts, top_k=self.top_k)
        
        # 返回原始Document对象（保持LangChain格式）
        result = []
        for idx, score, _ in reranked:
            doc = documents[idx]
            # 添加score元数据
            if hasattr(doc, 'metadata'):
                doc.metadata['reranker_score'] = score
            result.append(doc)
        
        return result
    
    def __call__(self, query: str, documents: List) -> List[Tuple[int, float, str]]:
        """直接调用接口"""
        doc_texts = [doc.page_content if hasattr(doc, 'page_content') else str(doc) for doc in documents]
        return self.model.rerank(query, doc_texts, top_k=self.top_k)
