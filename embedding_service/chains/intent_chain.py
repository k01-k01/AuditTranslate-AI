"""
意图识别链（Intent Detection Chain）
使用LangChain + LLM识别用户查询的意图
"""
import logging
import json
import re
from typing import Literal, Dict, Any
from langchain_core.prompts import ChatPromptTemplate
from langchain_openai import ChatOpenAI

import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from config import DEEPSEEK_API_KEY, DEEPSEEK_BASE_URL, DEEPSEEK_MODEL

logger = logging.getLogger(__name__)


class IntentResult:
    """意图识别结果"""
    def __init__(self, intent: str, source_lang: str, target_lang: str, confidence: float, reasoning: str):
        self.intent = intent
        self.source_lang = source_lang
        self.target_lang = target_lang
        self.confidence = confidence
        self.reasoning = reasoning


def create_intent_detection_chain():
    """
    创建意图识别链
    
    Returns:
        可调用的LangChain链
    """
    logger.info("创建意图识别链...")
    
    # 定义提示模板，要求输出JSON格式
    prompt = ChatPromptTemplate.from_messages([
        ("system", """你是一个专业的审计翻译助手，负责分析用户查询的意图。

可识别的意图类型：
1. translation - 翻译请求（如：请翻译这段文字、将中文翻译成英文等）
2. definition - 定义查询（如：什么是商誉、商誉的定义是什么）
3. explanation - 解释说明（如：解释一下审计流程、内部控制是什么）
4. comparison - 比较请求（如：商誉和无形资产的区別、比较IFRS和GAAP）
5. general - 一般性问题

请分析用户输入，判断其意图。只返回JSON格式的结果，不要添加其他内容。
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
    
    # 创建链，使用JSON解析
    chain = prompt | llm
    
    logger.info("意图识别链创建成功")
    return chain


def parse_intent_result(text: str) -> Dict[str, Any]:
    """解析意图识别结果"""
    # 尝试提取JSON
    try:
        # 尝试直接解析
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
    return {
        "intent": "general",
        "source_lang": "未知",
        "target_lang": "未知",
        "confidence": 0.0,
        "reasoning": "解析失败"
    }


def detect_intent(query: str) -> IntentResult:
    """
    识别用户查询的意图
    
    Args:
        query: 用户查询文本
        
    Returns:
        IntentResult对象
    """
    logger.info(f"开始意图识别: {query[:50]}...")
    
    try:
        chain = create_intent_detection_chain()
        response = chain.invoke({"query": query})
        result_text = response.content if hasattr(response, 'content') else str(response)
        
        parsed = parse_intent_result(result_text)
        
        result = IntentResult(
            intent=parsed.get("intent", "general"),
            source_lang=parsed.get("source_lang", "未知"),
            target_lang=parsed.get("target_lang", "未知"),
            confidence=parsed.get("confidence", 0.0),
            reasoning=parsed.get("reasoning", "")
        )
        
        logger.info(f"意图识别完成: {result.intent}, 置信度: {result.confidence}")
        return result
    except Exception as e:
        logger.error(f"意图识别失败: {str(e)}")
        # 返回默认值
        return IntentResult(
            intent="general",
            source_lang="未知",
            target_lang="未知",
            confidence=0.0,
            reasoning=f"识别失败: {str(e)}"
        )


# 测试
if __name__ == "__main__":
    logging.basicConfig(level=logging.DEBUG)
    
    test_queries = [
        "请翻译这句话：Goodwill impairment testing",
        "什么是商誉减值？",
        "比较IFRS和US GAAP在收入确认上的差异"
    ]
    
    for q in test_queries:
        result = detect_intent(q)
        print(f"\n查询: {q}")
        print(f"意图: {result.intent}")
        print(f"源语言: {result.source_lang} -> 目标语言: {result.target_lang}")
        print(f"置信度: {result.confidence}")
        print(f"理由: {result.reasoning}")
