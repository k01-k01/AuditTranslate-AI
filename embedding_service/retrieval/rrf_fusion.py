"""
RRF（Reciprocal Rank Fusion）融合模块
用于融合多个检索路线的结果
"""
import logging
from typing import List, Dict, Tuple, Any
from langchain_core.documents import Document

import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from config import RRF_K_VALUE

logger = logging.getLogger(__name__)


class RRFFusion:
    """
    RRF融合器
    使用RRF算法融合多路检索结果
    """
    
    def __init__(self, k: int = RRF_K_VALUE):
        """
        初始化RRF融合器
        
        Args:
            k: RRF参数，通常设置为60
        """
        self.k = k
        logger.info(f"RRF融合器初始化完成，k={k}")
    
    def fuse_results(
        self,
        ranked_lists: List[List[Tuple[Any, float, Document]]]
    ) -> List[Document]:
        """
        融合多个排序列表
        
        Args:
            ranked_lists: 多个排序列表，每项为 (doc_id, score, document) 元组列表
            
        Returns:
            融合后的排序结果
        """
        logger.info(f"开始RRF融合，{len(ranked_lists)}个排序列表")
        
        if not ranked_lists:
            logger.warning("没有排序列表需要融合")
            return []
        
        if len(ranked_lists) == 1:
            logger.info("只有一个排序列表，直接返回")
            return [doc for _, _, doc in ranked_lists[0]]
        
        # 创建文档到分数的映射
        doc_scores: Dict[str, float] = {}
        doc_map: Dict[str, Document] = {}
        
        # 对每个排序列表计算RRF分数
        for list_idx, ranked_list in enumerate(ranked_lists):
            logger.debug(f"处理排序列表 {list_idx + 1}, 包含 {len(ranked_list)} 个文档")
            
            for rank, (doc_id, score, doc) in enumerate(ranked_list):
                # 存储文档
                doc_map[doc_id] = doc
                
                # 计算RRF分数
                # RRF = 1 / (k + rank)
                rrf_score = 1 / (self.k + rank)
                
                # 累加分数（多路检索共同决定最终排名）
                doc_scores[doc_id] = doc_scores.get(doc_id, 0) + rrf_score
        
        # 按RRF分数排序
        sorted_doc_ids = sorted(
            doc_scores.keys(),
            key=lambda x: doc_scores[x],
            reverse=True
        )
        
        # 返回排序后的文档
        result = [doc_map[doc_id] for doc_id in sorted_doc_ids]
        
        logger.info(f"RRF融合完成，返回 {len(result)} 个文档")
        return result
    
    def fuse_documents_by_lists(
        self,
        ranked_document_lists: List[List[Document]]
    ) -> List[Document]:
        """
        融合多个文档列表（每个文档包含唯一标识）
        
        Args:
            ranked_document_lists: 多个文档列表
            
        Returns:
            融合后的文档列表
        """
        logger.info(f"开始文档列表RRF融合，{len(ranked_document_lists)}个列表")
        
        # 转换为(doc_id, score, document)格式
        ranked_lists = []
        for doc_list in ranked_document_lists:
            ranked = []
            for doc in doc_list:
                doc_id = self._get_doc_id(doc)
                score = doc.metadata.get('score', 1.0) if hasattr(doc, 'metadata') else 1.0
                ranked.append((doc_id, score, doc))
            ranked_lists.append(ranked)
        
        return self.fuse_results(ranked_lists)
    
    def _get_doc_id(self, doc: Document) -> str:
        """获取文档唯一ID"""
        if hasattr(doc, 'id'):
            return str(doc.id)
        if hasattr(doc, 'metadata') and 'id' in doc.metadata:
            return str(doc.metadata['id'])
        # 使用内容hash作为ID
        content = doc.page_content if hasattr(doc, 'page_content') else str(doc)
        return str(hash(content))
    
    def compute_rrf_score(self, rank: int) -> float:
        """
        计算单个排名的RRF分数
        
        Args:
            rank: 排名（从0开始）
            
        Returns:
            RRF分数
        """
        return 1 / (self.k + rank + 1)


def fuse_two_lists(
    list1: List[Document],
    list2: List[Document],
    k: int = RRF_K_VALUE
) -> List[Document]:
    """
    融合两个文档列表（便捷函数）
    
    Args:
        list1: 第一个排序列表
        list2: 第二个排序列表
        k: RRF参数
        
    Returns:
        融合后的列表
    """
    fusion = RRFFusion(k=k)
    return fusion.fuse_documents_by_lists([list1, list2])


def rrf_fusion(
    documents: List[Document],
    k_value: int = RRF_K_VALUE
) -> List[Document]:
    """
    对文档列表进行RRF融合（便捷函数）
    
    Args:
        documents: 待融合的文档列表
        k_value: RRF参数
        
    Returns:
        融合后的文档列表
    """
    if not documents:
        return []
    
    fusion = RRFFusion(k=k_value)
    # 按原始顺序包装为单个列表
    return fusion.fuse_documents_by_lists([documents])


def weighted_fuse(
    ranked_lists: List[List[Tuple[Any, float, Document]]],
    weights: List[float],
    k: int = RRF_K_VALUE
) -> List[Document]:
    """
    加权RRF融合
    
    Args:
        ranked_lists: 多个排序列表
        weights: 每个列表的权重
        k: RRF参数
        
    Returns:
        融合后的列表
    """
    logger.info(f"开始加权RRF融合，{len(ranked_lists)}个列表")
    
    if len(weights) != len(ranked_lists):
        raise ValueError("权重数量必须与列表数量一致")
    
    # 归一化权重
    total_weight = sum(weights)
    normalized_weights = [w / total_weight for w in weights]
    
    doc_scores: Dict[str, float] = {}
    doc_map: Dict[str, Document] = {}
    
    for list_idx, ranked_list in enumerate(ranked_lists):
        weight = normalized_weights[list_idx]
        
        for rank, (doc_id, score, doc) in enumerate(ranked_list):
            doc_map[doc_id] = doc
            # 加权RRF分数
            rrf_score = weight * (1 / (k + rank + 1))
            doc_scores[doc_id] = doc_scores.get(doc_id, 0) + rrf_score
    
    # 排序
    sorted_doc_ids = sorted(doc_scores.keys(), key=lambda x: doc_scores[x], reverse=True)
    return [doc_map[doc_id] for doc_id in sorted_doc_ids]


# 测试
if __name__ == "__main__":
    logging.basicConfig(level=logging.DEBUG)
    
    from langchain.schema import Document
    
    # 创建测试文档
    docs_a = [
        Document(page_content="文档A1", metadata={"id": "a1", "score": 0.9}),
        Document(page_content="文档A2", metadata={"id": "a2", "score": 0.8}),
        Document(page_content="文档A3", metadata={"id": "a3", "score": 0.7}),
    ]
    
    docs_b = [
        Document(page_content="文档B1", metadata={"id": "b1", "score": 0.95}),
        Document(page_content="文档A2", metadata={"id": "a2", "score": 0.85}),  # 与A列表重复
        Document(page_content="文档B3", metadata={"id": "b3", "score": 0.75}),
    ]
    
    docs_c = [
        Document(page_content="文档A1", metadata={"id": "a1", "score": 0.92}),  # 与A列表重复
        Document(page_content="文档C2", metadata={"id": "c2", "score": 0.82}),
        Document(page_content="文档B1", metadata={"id": "b1", "score": 0.72}),  # 与B列表重复
    ]
    
    # 融合三路检索结果
    fusion = RRFFusion(k=60)
    result = fusion.fuse_documents_by_lists([docs_a, docs_b, docs_c])
    
    print("融合结果:")
    for i, doc in enumerate(result, 1):
        print(f"{i}. {doc.page_content} (id: {doc.metadata.get('id')})")
