"""
HyDE链（Hypothetical Document Embeddings）
使用LangChain + LLM生成假设性文档，用于增强检索
"""
import logging
import json
import re
from typing import List
from langchain_core.prompts import ChatPromptTemplate
from langchain_openai import ChatOpenAI

import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from config import DEEPSEEK_API_KEY, DEEPSEEK_BASE_URL, DEEPSEEK_MODEL

logger = logging.getLogger(__name__)


class HypotheticalDocument:
    """假设性文档"""
    def __init__(self, content: str, key_points: List[str]):
        self.content = content
        self.key_points = key_points


class HyDEResult:
    """HyDE结果"""
    def __init__(self, query: str, hypothetical_docs: List[HypotheticalDocument], summary: str):
        self.query = query
        self.hypothetical_docs = hypothetical_docs
        self.summary = summary


def create_hyde_chain():
    """
    创建HyDE链
    
    Returns:
        可调用的LangChain链
    """
    logger.info("创建HyDE链...")
    
    # 定义提示模板，要求输出JSON格式
    prompt = ChatPromptTemplate.from_messages([
        ("system", """你是一个专业的审计翻译助手，基于用户查询生成"假设性答案文档"。

HyDE（假设性文档嵌入）技术的核心思想：
1. 根据用户问题，生成一个"理想答案"的假设性文档
2. 这个假设性文档模拟了文档库中最相关文档可能的样子
3. 用这个假设性文档去检索，比直接用问题检索效果更好

生成要求：
- 文档长度适中（100-300字）
- 包含专业的审计术语和解释
- 格式类似真实的审计文档
- 可以生成2-3个不同角度的假设性答案

只返回JSON格式的结果，不要添加其他内容。
"""),
        ("human", "用户查询：{query}")
    ])
    
    # 初始化LLM
    llm = ChatOpenAI(
        model=DEEPSEEK_MODEL,
        api_key=DEEPSEEK_API_KEY,
        base_url=DEEPSEEK_BASE_URL,
        temperature=0.8,  # 高temperature以生成创意性内容
        streaming=False
    )
    
    # 创建链
    chain = prompt | llm
    
    logger.info("HyDE链创建成功")
    return chain


def parse_hyde_result(text: str, query: str) -> dict:
    """解析HyDE结果"""
    # 移除 markdown 代码块标记
    text = text.strip()
    if text.startswith('```'):
        # 移除 ```json 或 ``` 并移除结尾的 ```
        lines = text.split('\n')
        if lines[0].startswith('```'):
            lines = lines[1:]
        if lines and lines[-1].strip() == '```':
            lines = lines[:-1]
        text = '\n'.join(lines)
    
    try:
        return json.loads(text)
    except:
        pass
    
    # 尝试从文本中提取JSON
    json_match = re.search(r'\{[\s\S]*\}', text)
    if json_match:
        try:
            return json.loads(json_match.group())
        except:
            pass
    
    # 返回默认结果
    return {"query": query, "hypothetical_docs": [], "summary": "解析失败"}


def generate_hypothetical_documents(query: str, num_docs: int = 2) -> HyDEResult:
    """
    生成假设性文档
    
    Args:
        query: 用户查询
        num_docs: 生成文档数量
        
    Returns:
        HyDEResult对象
    """
    logger.info(f"开始生成假设性文档: {query[:50]}...")
    
    try:
        chain = create_hyde_chain()
        response = chain.invoke({"query": query})
        result_text = response.content if hasattr(response, 'content') else str(response)
        
        parsed = parse_hyde_result(result_text, query)
        
        # 解析假设性文档
        hypothetical_docs = []
        for doc_data in parsed.get("hypothetical_docs", []):
            hypothetical_docs.append(HypotheticalDocument(
                content=doc_data.get("content", ""),
                key_points=doc_data.get("key_points", [])
            ))
        
        result = HyDEResult(
            query=query,
            hypothetical_docs=hypothetical_docs,
            summary=parsed.get("summary", "")
        )
        
        logger.info(f"假设性文档生成完成，生成{len(result.hypothetical_docs)}个文档")
        return result
    except Exception as e:
        logger.error(f"假设性文档生成失败: {str(e)}")
        # 返回空结果
        return HyDEResult(
            query=query,
            hypothetical_docs=[],
            summary=f"生成失败: {str(e)}"
        )


def get_hypothetical_texts(hyde_result: HyDEResult) -> List[str]:
    """
    从HyDE结果中提取文本列表
    
    Args:
        hyde_result: HyDEResult对象
        
    Returns:
        假设性文档的文本列表
    """
    return [doc.content for doc in hyde_result.hypothetical_docs]


# 测试
if __name__ == "__main__":
    logging.basicConfig(level=logging.DEBUG)
    
    test_queries = [
        "商誉减值测试的步骤是什么",
        "如何评估内部控制的有效性"
    ]
    
    for q in test_queries:
        result = generate_hypothetical_documents(q)
        print(f"\n查询: {q}")
        print(f"生成{len(result.hypothetical_docs)}个假设性文档:")
        for i, doc in enumerate(result.hypothetical_docs, 1):
            print(f"\n  文档{i}:")
            print(f"  {doc.content[:100]}...")
            print(f"  关键点: {', '.join(doc.key_points[:2])}")
