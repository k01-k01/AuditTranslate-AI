"""
检索管道
管理检索流程中的各个阶段
"""
import logging
from typing import List, Dict, Any, Optional
from langchain_core.documents import Document

import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from config import INITIAL_TOP_K, FINAL_TOP_K
from retrieval.hybrid_retriever import HybridRetriever
from retrieval.rrf_fusion import RRFFusion
from models.reranker_model import BGERerankerModel

logger = logging.getLogger(__name__)


class RetrievalPipeline:
    """
    检索管道
    管理从查询到最终结果的全过程
    """
    
    def __init__(self):
        """初始化检索管道"""
        logger.info("初始化检索管道...")
        
        self.hybrid_retriever = HybridRetriever(k=INITIAL_TOP_K)
        self.rrf_fusion = RRFFusion()
        self.reranker = BGERerankerModel()
        
        logger.info("检索管道初始化完成")
    
    def run(
        self,
        query: str,
        queries: Optional[List[str]] = None,
        hyde_docs: Optional[List[str]] = None,
        use_reranker: bool = True
    ) -> Dict[str, Any]:
        """
        运行完整的检索管道
        
        Args:
            query: 原始查询
            queries: 重写后的查询列表（用于路B）
            hyde_docs: 假设性文档列表（用于路C）
            use_reranker: 是否使用Reranker
            
        Returns:
            包含各阶段结果的字典
        """
        logger.info(f"开始检索管道: {query[:50]}...")
        
        result = {
            "path_a": [],
            "path_b": [],
            "path_c": [],
            "fused": [],
            "reranked": [],
            "final": []
        }
        
        try:
            # 路A: 原始查询
            logger.info("\n路A: 原始查询检索")
            result["path_a"] = self.hybrid_retriever.retrieve(query)
            logger.info(f"路A完成: {len(result['path_a'])}个结果")
            
            # 路B: 重写查询
            if queries:
                logger.info(f"\n路B: {len(queries)}个重写查询")
                path_b_lists = [self.hybrid_retriever.retrieve(q) for q in queries]
                result["path_b"] = self.rrf_fusion.fuse_documents_by_lists(path_b_lists)
                logger.info(f"路B完成: {len(result['path_b'])}个结果")
            
            # 路C: HyDE文档
            if hyde_docs:
                logger.info(f"\n路C: {len(hyde_docs)}个HyDE文档")
                path_c_lists = [self.hybrid_retriever.retrieve(doc) for doc in hyde_docs]
                result["path_c"] = self.rrf_fusion.fuse_documents_by_lists(path_c_lists)
                logger.info(f"路C完成: {len(result['path_c'])}个结果")
            
            # 全局融合
            logger.info("\n全局RRF融合...")
            all_paths = [result["path_a"]]
            if result["path_b"]:
                all_paths.append(result["path_b"])
            if result["path_c"]:
                all_paths.append(result["path_c"])
            
            result["fused"] = self.rrf_fusion.fuse_documents_by_lists(all_paths)
            logger.info(f"全局融合完成: {len(result['fused'])}个结果")
            
            # 粗排截取
            coarse = result["fused"][:INITIAL_TOP_K]
            logger.info(f"粗排截取: {len(coarse)}个结果")
            
            # Reranker精排
            if use_reranker and coarse:
                logger.info("执行Reranker精排...")
                reranked = self.reranker.rerank(
                    query,
                    [doc.page_content for doc in coarse],
                    top_k=INITIAL_TOP_K
                )
                result["reranked"] = [coarse[idx] for idx, _, _ in reranked]
            else:
                result["reranked"] = coarse
            
            # 精排截取
            result["final"] = result["reranked"][:FINAL_TOP_K]
            logger.info(f"精排截取: {len(result['final'])}个结果")
            
        except Exception as e:
            logger.error(f"检索管道执行失败: {str(e)}")
            import traceback
            traceback.print_exc()
        
        return result
    
    def simple_retrieve(self, query: str, k: int = 5) -> List[Document]:
        """
        简单的检索接口
        
        Args:
            query: 查询文本
            k: 返回数量
            
        Returns:
            检索结果列表
        """
        try:
            results = self.hybrid_retriever.retrieve(query)
            return results[:k]
        except Exception as e:
            logger.error(f"简单检索失败: {str(e)}")
            return []


# 测试
if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    
    # 创建检索管道
    pipeline = RetrievalPipeline()
    
    # 测试
    query = "商誉减值测试"
    result = pipeline.run(query)
    
    print(f"\n检索结果:")
    print(f"路A: {len(result['path_a'])}个")
    print(f"路B: {len(result['path_b'])}个")
    print(f"路C: {len(result['path_c'])}个")
    print(f"融合后: {len(result['fused'])}个")
    print(f"精排后: {len(result['final'])}个")
    
    print("\n最终结果:")
    for i, doc in enumerate(result["final"], 1):
        print(f"{i}. {doc.page_content[:100]}...")
