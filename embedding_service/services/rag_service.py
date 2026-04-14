"""
RAG主服务
整合所有RAG组件，提供完整的检索增强生成能力
"""
import logging
from typing import List, Optional, Dict, Any
from langchain_core.documents import Document

import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from config import INITIAL_TOP_K, FINAL_TOP_K
from chains.intent_chain import detect_intent, IntentResult
from chains.entity_chain import extract_entities, EntityExtractionResult
from chains.query_rewrite_chain import rewrite_query, RewriteQueries
from chains.hyde_chain import generate_hypothetical_documents, get_hypothetical_texts, HyDEResult
from chains.answer_chain import generate_answer, generate_translation, format_context
from retrieval.hybrid_retriever import HybridRetriever
from retrieval.rrf_fusion import RRFFusion
from models.reranker_model import BGERerankerModel

logger = logging.getLogger(__name__)


class RAGService:
    """
    RAG主服务类
    实现完整的RAG检索流程
    """
    
    def __init__(self):
        """初始化RAG服务"""
        logger.info("=" * 60)
        logger.info("初始化RAG服务...")
        logger.info("=" * 60)
        
        # 初始化组件
        self._init_components()
        
        logger.info("=" * 60)
        logger.info("RAG服务初始化完成")
        logger.info("=" * 60)
    
    def _init_components(self):
        """初始化各组件"""
        try:
            # 初始化混合检索器
            logger.info("初始化混合检索器...")
            self.hybrid_retriever = HybridRetriever(k=INITIAL_TOP_K)
            logger.info("混合检索器初始化成功")
            
            # 初始化RRF融合器
            logger.info("初始化RRF融合器...")
            self.rrf_fusion = RRFFusion()
            logger.info("RRF融合器初始化成功")
            
            # 初始化Reranker
            logger.info("初始化Reranker模型...")
            self.reranker = BGERerankerModel()
            logger.info("Reranker模型初始化成功")
            
        except Exception as e:
            logger.error(f"组件初始化失败: {str(e)}")
            raise
    
    def process_query(self, query: str) -> Dict[str, Any]:
        """
        处理用户查询，执行完整的RAG流程
        
        Args:
            query: 用户查询文本
            
        Returns:
            包含各阶段结果的字典
        """
        logger.info("=" * 60)
        logger.info(f"开始处理查询: {query[:50]}...")
        logger.info("=" * 60)
        
        result = {
            "query": query,
            "intent": None,
            "entities": None,
            "rewritten_queries": None,
            "hyde_docs": None,
            "retrieved_documents": [],
            "reranked_documents": [],
            "final_answer": None,
            "metadata": {}
        }
        
        try:
            # 步骤1: 意图识别
            logger.info("\n[步骤1/10] 意图识别...")
            intent_result = detect_intent(query)
            result["intent"] = {
                "intent": intent_result.intent,
                "source_lang": intent_result.source_lang,
                "target_lang": intent_result.target_lang,
                "confidence": intent_result.confidence,
                "reasoning": intent_result.reasoning
            }
            logger.info(f"意图识别完成: {intent_result.intent}")
            
            # 步骤2: 实体抽取
            logger.info("\n[步骤2/10] 实体抽取...")
            entity_result = extract_entities(query)
            result["entities"] = {
                "entities": [
                    {"name": e.name, "type": e.type, "english": e.english, "chinese": e.chinese}
                    for e in entity_result.entities
                ],
                "summary": entity_result.summary
            }
            logger.info(f"实体抽取完成: 提取{len(entity_result.entities)}个实体")
            
            # 步骤3: 元数据过滤（基于实体构建过滤条件）
            logger.info("\n[步骤3/10] 元数据过滤...")
            filter_metadata = self._build_metadata_filter(entity_result)
            result["metadata"]["filter"] = filter_metadata
            logger.info(f"元数据过滤条件: {filter_metadata}")
            
            # 步骤4: 三路检索构建
            logger.info("\n[步骤4/10] 三路检索构建...")
            retrieval_results = self._three_way_retrieval(query, filter_metadata)
            result["rewritten_queries"] = retrieval_results["rewritten_queries"]
            result["hyde_docs"] = retrieval_results["hyde_docs"]
            
            # 步骤5: 单路内部RRF融合
            logger.info("\n[步骤5/10] 单路内部RRF融合...")
            fused_results = self._intra_list_rrf_fusion(retrieval_results)
            result["metadata"]["fused_per_path"] = {
                "path_a": len(fused_results["path_a"]),
                "path_b": len(fused_results["path_b"]),
                "path_c": len(fused_results["path_c"])
            }
            
            # 步骤6: 三路全局RRF融合
            logger.info("\n[步骤6/10] 三路全局RRF融合...")
            global_fused = self.rrf_fusion.fuse_documents_by_lists([
                fused_results["path_a"],
                fused_results["path_b"],
                fused_results["path_c"]
            ])
            result["retrieved_documents"] = global_fused
            logger.info(f"全局融合完成: {len(global_fused)}个文档")
            
            # 步骤7: 粗排截取Top-50
            logger.info(f"\n[步骤7/10] 粗排截取Top-{INITIAL_TOP_K}...")
            coarse_ranked = global_fused[:INITIAL_TOP_K]
            logger.info(f"粗排截取完成: {len(coarse_ranked)}个文档")
            
            # 步骤8: Reranker精排
            logger.info("\n[步骤8/10] Reranker精排...")
            reranked = self.reranker.rerank(query, [doc.page_content for doc in coarse_ranked], top_k=INITIAL_TOP_K)
            reranked_docs = [coarse_ranked[idx] for idx, _, _ in reranked]
            result["metadata"]["reranker_scores"] = {i: score for i, score, _ in reranked}
            
            # 步骤9: 精排截取Top-5
            logger.info(f"\n[步骤9/10] 精排截取Top-{FINAL_TOP_K}...")
            final_docs = reranked_docs[:FINAL_TOP_K]
            result["reranked_documents"] = final_docs
            logger.info(f"精排截取完成: {len(final_docs)}个文档")
            
            # 步骤10: LLM生成回答
            logger.info("\n[步骤10/10] LLM生成回答...")
            if intent_result.intent == "translation":
                answer = generate_translation(
                    query,
                    intent_result.source_lang,
                    intent_result.target_lang,
                    final_docs
                )
            else:
                answer = generate_answer(query, final_docs, intent_result.intent)
            
            result["final_answer"] = answer
            logger.info("回答生成完成")
            
            logger.info("=" * 60)
            logger.info("查询处理完成")
            logger.info("=" * 60)
            
            return result
            
        except Exception as e:
            logger.error(f"查询处理失败: {str(e)}")
            import traceback
            traceback.print_exc()
            result["error"] = str(e)
            result["final_answer"] = f"处理失败: {str(e)}"
            return result
    
    def _build_metadata_filter(self, entity_result: EntityExtractionResult) -> Optional[Dict]:
        """基于实体构建元数据过滤条件"""
        try:
            if not entity_result.entities:
                return None
            
            # 从实体中提取关键词用于过滤
            keywords = []
            for entity in entity_result.entities:
                if entity.chinese:
                    keywords.append(entity.chinese)
                if entity.english:
                    keywords.append(entity.english)
                keywords.append(entity.name)
            
            # 返回过滤条件（这里简化处理，实际可以基于文档元数据）
            return {"keywords": keywords[:5]} if keywords else None
            
        except Exception as e:
            logger.warning(f"构建元数据过滤条件失败: {str(e)}")
            return None
    
    def _three_way_retrieval(self, query: str, filter_metadata: Optional[Dict]) -> Dict[str, Any]:
        """
        三路检索构建
        
        路A: 原始查询 + 混合检索
        路B: 查询重写 + 混合检索
        路C: HyDE + 混合检索
        """
        logger.info("开始三路检索...")
        
        results = {
            "rewritten_queries": None,
            "hyde_docs": None,
            "path_a": [],
            "path_b": [],
            "path_c": []
        }
        
        try:
            # 路A: 原始查询 + 混合检索
            logger.info("\n  路A: 原始查询 + 混合检索")
            path_a_results = self.hybrid_retriever.retrieve(query)
            results["path_a"] = path_a_results
            logger.info(f"  路A完成: {len(path_a_results)}个结果")
            
            # 路B: 查询重写 + 混合检索
            logger.info("\n  路B: 查询重写 + 混合检索")
            rewrite_result = rewrite_query(query)
            results["rewritten_queries"] = rewrite_result.rewritten_queries
            
            # 对每个重写查询进行检索，然后RRF融合
            path_b_lists = []
            for rewritten_query in rewrite_result.rewritten_queries[:3]:
                path_b_lists.append(self.hybrid_retriever.retrieve(rewritten_query))
            
            if path_b_lists:
                results["path_b"] = self.rrf_fusion.fuse_documents_by_lists(path_b_lists)
            logger.info(f"  路B完成: {len(results['path_b'])}个结果")
            
            # 路C: HyDE + 混合检索
            logger.info("\n  路C: HyDE + 混合检索")
            hyde_result = generate_hypothetical_documents(query)
            results["hyde_docs"] = {
                "query": hyde_result.query,
                "hypothetical_docs": [
                    {"content": d.content, "key_points": d.key_points}
                    for d in hyde_result.hypothetical_docs
                ],
                "summary": hyde_result.summary
            }
            hyde_texts = get_hypothetical_texts(hyde_result)
            
            # 对每个假设性文档进行检索，然后RRF融合
            path_c_lists = []
            for hyde_text in hyde_texts:
                path_c_lists.append(self.hybrid_retriever.retrieve(hyde_text))
            
            if path_c_lists:
                results["path_c"] = self.rrf_fusion.fuse_documents_by_lists(path_c_lists)
            logger.info(f"  路C完成: {len(results['path_c'])}个结果")
            
        except Exception as e:
            logger.error(f"三路检索失败: {str(e)}")
            import traceback
            traceback.print_exc()
        
        return results
    
    def _intra_list_rrf_fusion(self, retrieval_results: Dict) -> Dict[str, List[Document]]:
        """单路内部RRF融合（用于路B和路C的多次检索融合）"""
        # 这里已经在_three_way_retrieval中处理了
        # 路A是单次检索，无需融合
        # 路B和路C在检索时已经进行过RRF融合
        return {
            "path_a": retrieval_results["path_a"],
            "path_b": retrieval_results["path_b"],
            "path_c": retrieval_results["path_c"]
        }
    
    def query(self, question: str) -> str:
        """
        简洁的查询接口
        
        Args:
            question: 用户问题
            
        Returns:
            生成的答案
        """
        result = self.process_query(question)
        return result.get("final_answer", "处理失败")


# 全局单例
_rag_service_instance = None


def get_rag_service() -> RAGService:
    """获取RAG服务单例"""
    global _rag_service_instance
    if _rag_service_instance is None:
        _rag_service_instance = RAGService()
    return _rag_service_instance


# 测试
if __name__ == "__main__":
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s [%(levelname)s] %(message)s'
    )
    
    # 创建RAG服务
    rag_service = RAGService()
    
    # 测试查询
    test_queries = [
        "请解释商誉减值测试的流程",
        "什么是内部控制？",
        "翻译：Goodwill impairment testing"
    ]
    
    for query in test_queries:
        print("\n" + "=" * 80)
        print(f"测试查询: {query}")
        print("=" * 80)
        
        result = rag_service.process_query(query)
        
        print(f"\n意图: {result['intent']['intent']}")
        print(f"实体数量: {len(result['entities']['entities'])}")
        print(f"检索文档数: {len(result['retrieved_documents'])}")
        print(f"最终文档数: {len(result['reranked_documents'])}")
        print(f"\n回答:\n{result['final_answer']}")
