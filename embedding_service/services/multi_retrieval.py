"""
多路检索服务
实现完整三路检索+Reranker精排架构：
- 路A：原始查询 + 混合检索（向量+BM25，内部RRF融合）
- 路B：查询重写 + 混合检索
- 路C：HyDE + 混合检索
↓
【单路内部RRF融合】
↓
【三路全局RRF融合】
↓
【粗排截取top-50】
↓
【Reranker精排】
↓
【精排截取top-5】
"""
import logging
from typing import List, Dict, Any, Tuple, Optional
from concurrent.futures import ThreadPoolExecutor
from langchain_core.documents import Document

import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from config import RRF_K_VALUE, INITIAL_TOP_K, FINAL_TOP_K
from retrieval.hybrid_retriever import HybridRetriever
from retrieval.rrf_fusion import RRFFusion
from chains.query_rewrite_chain import rewrite_query
from chains.hyde_chain import generate_hypothetical_documents, get_hypothetical_texts

logger = logging.getLogger(__name__)


class MultiPathRetriever:
    """
    多路检索器
    执行三路检索 + 粗排 + Reranker精排
    """
    
    def __init__(
        self,
        initial_top_k: int = INITIAL_TOP_K,
        final_top_k: int = FINAL_TOP_K,
        use_reranker: bool = True
    ):
        """
        初始化多路检索器
        
        Args:
            initial_top_k: 粗排截取数量
            final_top_k: 精排截取数量
            use_reranker: 是否使用Reranker精排
        """
        self.initial_top_k = initial_top_k
        self.final_top_k = final_top_k
        self.use_reranker = use_reranker
        self.executor = ThreadPoolExecutor(max_workers=4)
        
        # RRF融合器
        self.reranker = None
        if use_reranker:
            self._init_reranker()
        
        logger.info(f"多路检索器初始化完成: 粗排={initial_top_k}, 精排={final_top_k}, Reranker={use_reranker}")
    
    def _init_reranker(self):
        """初始化Reranker模型"""
        try:
            from models.reranker_model import BGEReranker
            self.reranker = BGEReranker(top_k=self.final_top_k)
            logger.info("Reranker模型初始化成功")
        except Exception as e:
            logger.warning(f"Reranker初始化失败，将不使用精排: {str(e)}")
            self.use_reranker = False
    
    def retrieve(
        self,
        query: str,
        return_details: bool = True,
        metadata_filter: Optional[Dict] = None,
        entity_keywords: Optional[List[str]] = None
    ) -> Tuple[List[Document], Dict[str, Any]]:
        """
        执行完整的三路检索 + 精排流程
        
        Args:
            query: 原始查询
            return_details: 是否返回详细过程信息
            metadata_filter: 元数据过滤条件
            entity_keywords: 实体关键词列表（用于增强检索）
            
        Returns:
            (精排后的文档列表, 过程信息)
        """
        logger.info(f"=" * 60)
        logger.info(f"开始多路检索: {query[:50]}...")
        logger.info(f"=" * 60)
        
        # 记录过滤信息
        filter_info = {
            'metadata_filter': metadata_filter,
            'entity_keywords': entity_keywords or []
        }
        
        # ====== 第一步：三路检索 ======
        logger.info("[步骤1] 执行三路检索...")
        
        # 路A：原始查询 + 混合检索（内部RRF融合）
        logger.info("  路A：原始查询 + 混合检索")
        path_a_docs = self._path_a_retrieve(query, metadata_filter)
        
        # 路B：查询重写 + 混合检索
        logger.info("  路B：查询重写 + 混合检索")
        path_b_docs, rewritten_queries = self._path_b_retrieve(query, metadata_filter)
        
        # 路C：HyDE + 混合检索
        logger.info("  路C：HyDE + 混合检索")
        path_c_docs, hypothetical_texts = self._path_c_retrieve(query, metadata_filter)
        
        logger.info(f"三路检索完成: A={len(path_a_docs)}, B={len(path_b_docs)}, C={len(path_c_docs)}")
        
        # ====== 第二步：三路全局RRF融合 ======
        logger.info("[步骤2] 三路全局RRF融合...")
        
        # 标记每条结果的来源路径
        for doc in path_a_docs:
            doc.metadata['retrieval_path'] = 'A'
            doc.metadata['path_label'] = '原始查询'
        for doc in path_b_docs:
            doc.metadata['retrieval_path'] = 'B'
            doc.metadata['path_label'] = '查询重写'
        for doc in path_c_docs:
            doc.metadata['retrieval_path'] = 'C'
            doc.metadata['path_label'] = 'HyDE'
        
        # 全局RRF融合
        fusion = RRFFusion(k=RRF_K_VALUE)
        all_docs = path_a_docs + path_b_docs + path_c_docs
        fused_docs = fusion.fuse_documents_by_lists([path_a_docs, path_b_docs, path_c_docs])
        
        logger.info(f"全局RRF融合完成，融合后文档数: {len(fused_docs)}")
        
        # ====== 第三步：粗排截取top-50 ======
        logger.info(f"[步骤3] 粗排截取 top-{self.initial_top_k}...")
        coarse_docs = fused_docs[:self.initial_top_k]
        logger.info(f"粗排完成，截取后文档数: {len(coarse_docs)}")
        
        # ====== 第四步：Reranker精排 ======
        reranked_docs = coarse_docs
        reranker_scores = []
        
        if self.use_reranker and self.reranker:
            logger.info(f"[步骤4] Reranker精排...")
            try:
                reranked = self.reranker.compress_documents(coarse_docs, query)
                reranked_docs = reranked
                
                # 提取分数
                for doc in reranked_docs:
                    reranker_scores.append(doc.metadata.get('reranker_score', 0))
                
                logger.info(f"Reranker精排完成，返回{len(reranked_docs)}个文档")
            except Exception as e:
                logger.warning(f"Reranker精排失败，使用粗排结果: {str(e)}")
                reranked_docs = coarse_docs
        else:
            logger.info("[步骤4] 跳过Reranker精排")
        
        # ====== 第五步：精排截取top-5 ======
        logger.info(f"[步骤5] 精排截取 top-{self.final_top_k}...")
        final_docs = reranked_docs[:self.final_top_k]
        logger.info(f"精排截取完成，最终文档数: {len(final_docs)}")
        
        # 构建返回信息
        retrieval_info = {
            'query': query,
            'path_a': {
                'label': '原始查询',
                'doc_count': len(path_a_docs)
            },
            'path_b': {
                'label': '查询重写',
                'doc_count': len(path_b_docs),
                'rewritten_queries': rewritten_queries
            },
            'path_c': {
                'label': 'HyDE',
                'doc_count': len(path_c_docs),
                'hypothetical_texts': hypothetical_texts
            },
            'fusion': {
                'total_docs': len(all_docs),
                'fused_docs': len(fused_docs)
            },
            'coarse_ranking': {
                'top_k': self.initial_top_k,
                'doc_count': len(coarse_docs)
            },
            'reranker': {
                'enabled': self.use_reranker,
                'doc_count': len(reranked_docs)
            },
            'final_ranking': {
                'top_k': self.final_top_k,
                'doc_count': len(final_docs)
            }
        }
        
        logger.info(f"=" * 60)
        logger.info(f"多路检索完成！最终返回 {len(final_docs)} 个文档")
        logger.info(f"=" * 60)
        
        return final_docs, retrieval_info
    
    def _path_a_retrieve(self, query: str, metadata_filter: Optional[Dict] = None) -> List[Document]:
        """路A：原始查询 + 混合检索（内部RRF融合）"""
        try:
            retriever = HybridRetriever(k=20, filter=metadata_filter)
            docs = retriever.retrieve(query)
            logger.debug(f"路A检索完成，返回{len(docs)}个文档")
            return docs
        except Exception as e:
            logger.error(f"路A检索失败: {str(e)}")
            return []
    
    def _path_b_retrieve(self, query: str, metadata_filter: Optional[Dict] = None) -> Tuple[List[Document], List[str]]:
        """路B：查询重写 + 混合检索"""
        try:
            # 重写查询
            rewrite_result = rewrite_query(query)
            rewritten_queries = rewrite_result.rewritten_queries
            
            logger.info(f"    路B：生成{len(rewritten_queries)}个重写查询")
            for i, q in enumerate(rewritten_queries):
                logger.debug(f"      重写{i+1}: {q[:50]}...")
            
            # 对每个重写查询执行混合检索
            all_docs = []
            per_query_k = max(5, 20 // len(rewritten_queries)) if rewritten_queries else 5
            retriever = HybridRetriever(k=per_query_k, filter=metadata_filter)
            
            for i, rewritten_query in enumerate(rewritten_queries):
                try:
                    docs = retriever.retrieve(rewritten_query)
                    for doc in docs:
                        doc.metadata['rewrite_index'] = i
                        doc.metadata['rewrite_query'] = rewritten_query[:100]
                    all_docs.extend(docs)
                except Exception as e:
                    logger.warning(f"    重写查询{i+1}检索失败: {str(e)}")
            
            # 路B内部RRF融合
            if len(all_docs) > 1:
                fusion = RRFFusion(k=RRF_K_VALUE)
                # 按重写查询分组
                grouped = [[d for d in all_docs if d.metadata.get('rewrite_index') == i] for i in range(len(rewritten_queries))]
                grouped = [g for g in grouped if g]  # 移除空组
                if len(grouped) > 1:
                    fused = fusion.fuse_documents_by_lists(grouped)
                    logger.debug(f"路B内部RRF融合完成，返回{len(fused)}个文档")
                    return fused, rewritten_queries
            
            logger.debug(f"路B检索完成，返回{len(all_docs)}个文档")
            return all_docs, rewritten_queries
            
        except Exception as e:
            logger.error(f"路B检索失败: {str(e)}")
            return [], []
    
    def _path_c_retrieve(self, query: str, metadata_filter: Optional[Dict] = None) -> Tuple[List[Document], List[str]]:
        """路C：HyDE + 混合检索"""
        try:
            # 生成假设性文档
            hyde_result = generate_hypothetical_documents(query)
            hypothetical_texts = get_hypothetical_texts(hyde_result)
            
            logger.info(f"    路C：生成{len(hypothetical_texts)}个假设性文档")
            for i, t in enumerate(hypothetical_texts):
                logger.debug(f"      HyDE{i+1}: {t[:50]}...")
            
            if not hypothetical_texts:
                return [], []
            
            # 使用假设性文档进行混合检索
            all_docs = []
            per_doc_k = max(5, 20 // len(hypothetical_texts)) if hypothetical_texts else 5
            retriever = HybridRetriever(k=per_doc_k, filter=metadata_filter)
            
            for i, hypo_text in enumerate(hypothetical_texts):
                try:
                    docs = retriever.retrieve(hypo_text)
                    for doc in docs:
                        doc.metadata['hyde_index'] = i
                        doc.metadata['hypothetical_text'] = hypo_text[:100]
                    all_docs.extend(docs)
                except Exception as e:
                    logger.warning(f"    HyDE文档{i+1}检索失败: {str(e)}")
            
            # 路C内部RRF融合
            if len(all_docs) > 1:
                fusion = RRFFusion(k=RRF_K_VALUE)
                # 按HyDE文档分组
                grouped = [[d for d in all_docs if d.metadata.get('hyde_index') == i] for i in range(len(hypothetical_texts))]
                grouped = [g for g in grouped if g]
                if len(grouped) > 1:
                    fused = fusion.fuse_documents_by_lists(grouped)
                    logger.debug(f"路C内部RRF融合完成，返回{len(fused)}个文档")
                    return fused, hypothetical_texts
            
            logger.debug(f"路C检索完成，返回{len(all_docs)}个文档")
            return all_docs, hypothetical_texts
            
        except Exception as e:
            logger.error(f"路C检索失败: {str(e)}")
            return [], []
    
    def close(self):
        """关闭线程池"""
        self.executor.shutdown(wait=True)


# 单例模式
_instance = None

def get_multi_retriever(
    initial_top_k: int = INITIAL_TOP_K,
    final_top_k: int = FINAL_TOP_K,
    use_reranker: bool = True
) -> MultiPathRetriever:
    """获取多路检索器单例"""
    global _instance
    if _instance is None:
        _instance = MultiPathRetriever(
            initial_top_k=initial_top_k,
            final_top_k=final_top_k,
            use_reranker=use_reranker
        )
    return _instance


# 测试
if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    
    retriever = get_multi_retriever()
    
    test_query = "商誉减值测试"
    results, info = retriever.retrieve(test_query)
    
    print(f"\n{'='*60}")
    print(f"查询: {test_query}")
    print(f"最终结果数量: {len(results)}")
    print(f"\n检索路径统计:")
    print(f"  路A (原始查询): {info['path_a']['doc_count']}个文档")
    print(f"  路B (查询重写): {info['path_b']['doc_count']}个文档, 重写查询数: {len(info['path_b']['rewritten_queries'])}")
    print(f"  路C (HyDE): {info['path_c']['doc_count']}个文档")
    print(f"\n流程统计:")
    print(f"  全局融合: {info['fusion']['fused_docs']}个文档")
    print(f"  粗排截取: top-{info['coarse_ranking']['top_k']}")
    print(f"  Reranker精排: {'启用' if info['reranker']['enabled'] else '禁用'}")
    print(f"  精排截取: top-{info['final_ranking']['top_k']}")
    
    print(f"\n最终结果:")
    for i, doc in enumerate(results[:3], 1):
        print(f"\n--- 结果{i} ---")
        print(f"来源: {doc.metadata.get('source', '未知')}")
        print(f"检索路径: {doc.metadata.get('retrieval_path', '?')} - {doc.metadata.get('path_label', '')}")
        print(f"内容: {doc.page_content[:150]}...")
