"""
实体抽取链（Entity Extraction Chain）
使用LangChain + LLM从用户查询中提取关键审计实体
"""
import logging
import json
import re
from typing import List, Optional, Dict, Any
from langchain_core.prompts import ChatPromptTemplate
from langchain_openai import ChatOpenAI

import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from config import DEEPSEEK_API_KEY, DEEPSEEK_BASE_URL, DEEPSEEK_MODEL

logger = logging.getLogger(__name__)


class AuditEntity:
    """审计实体模型"""
    def __init__(self, name: str, entity_type: str, english: Optional[str] = None, chinese: Optional[str] = None):
        self.name = name
        self.type = entity_type
        self.english = english
        self.chinese = chinese


class EntityExtractionResult:
    """实体抽取结果"""
    def __init__(self, entities: List[AuditEntity], summary: str):
        self.entities = entities
        self.summary = summary


def create_entity_extraction_chain():
    """
    创建实体抽取链
    
    Returns:
        可调用的LangChain链
    """
    logger.info("创建实体抽取链...")
    
    # 定义提示模板，要求输出JSON格式
    prompt = ChatPromptTemplate.from_messages([
        ("system", """你是一个专业的审计翻译助手，擅长从用户查询中提取关键实体。

可识别的实体类型：
1. accounting_term - 会计术语（如：商誉、减值、资产重组）
2. standard - 审计准则（如：IFRS 3、US GAAP、ISA 315）
3. regulation - 法规（如：SOX法案、萨班斯法案）
4. company - 公司名称
5. person - 人名

请从用户输入中提取所有相关实体。只返回JSON格式的结果，不要添加其他内容。
"""),
        ("human", "用户输入：{query}")
    ])
    
    # 初始化LLM
    llm = ChatOpenAI(
        model=DEEPSEEK_MODEL,
        api_key=DEEPSEEK_API_KEY,
        base_url=DEEPSEEK_BASE_URL,
        temperature=0.1,
        streaming=False
    )
    
    # 创建链
    chain = prompt | llm
    
    logger.info("实体抽取链创建成功")
    return chain


def parse_entity_result(text: str) -> Dict[str, Any]:
    """解析实体抽取结果"""
    try:
        return json.loads(text)
    except:
        pass
    
    # 尝试从文本中提取JSON
    json_match = re.search(r'\{[^}]+\}', text, re.DOTALL)
    if json_match:
        try:
            return json.loads(json_match.group())
        except:
            pass
    
    # 返回默认结果
    return {"entities": [], "summary": "解析失败"}


def extract_entities(query: str) -> EntityExtractionResult:
    """
    从用户查询中抽取实体
    
    Args:
        query: 用户查询文本
        
    Returns:
        EntityExtractionResult对象
    """
    logger.info(f"开始实体抽取: {query[:50]}...")
    
    try:
        chain = create_entity_extraction_chain()
        response = chain.invoke({"query": query})
        result_text = response.content if hasattr(response, 'content') else str(response)
        
        parsed = parse_entity_result(result_text)
        
        # 解析实体列表
        entities = []
        for ent_data in parsed.get("entities", []):
            entities.append(AuditEntity(
                name=ent_data.get("name", ""),
                entity_type=ent_data.get("type", ""),
                english=ent_data.get("english"),
                chinese=ent_data.get("chinese")
            ))
        
        result = EntityExtractionResult(
            entities=entities,
            summary=parsed.get("summary", "")
        )
        
        logger.info(f"实体抽取完成，提取到{len(result.entities)}个实体")
        return result
    except Exception as e:
        logger.error(f"实体抽取失败: {str(e)}")
        # 返回空结果
        return EntityExtractionResult(entities=[], summary=f"抽取失败: {str(e)}")


# 测试
if __name__ == "__main__":
    logging.basicConfig(level=logging.DEBUG)
    
    test_queries = [
        "请翻译商誉(Goodwill)的减值测试方法",
        "根据IFRS 3解释一下资产重组的会计处理",
        "比较商誉和无形资产的摊销方式"
    ]
    
    for q in test_queries:
        result = extract_entities(q)
        print(f"\n查询: {q}")
        print(f"实体数量: {len(result.entities)}")
        for entity in result.entities:
            print(f"  - {entity.name} ({entity.type}): 中={entity.chinese}, 英={entity.english}")
        print(f"摘要: {result.summary}")
