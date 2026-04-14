"""
查询重写链（Query Rewrite Chain）
使用LangChain + LLM对用户查询进行改写，生成多个检索查询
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


class RewriteQueries:
    """重写查询结果"""
    def __init__(self, original_query: str, rewritten_queries: List[str], reasoning: str):
        self.original_query = original_query
        self.rewritten_queries = rewritten_queries
        self.reasoning = reasoning


def create_query_rewrite_chain():
    """
    创建查询重写链
    
    Returns:
        可调用的LangChain链
    """
    logger.info("创建查询重写链...")
    
    # 定义提示模板，要求输出JSON格式
    prompt = ChatPromptTemplate.from_messages([
        ("system", """你是一个专业的审计翻译助手，负责改写用户查询以优化检索效果。

你的任务是对原始查询进行多种形式的改写，生成3-5个不同的检索查询：
1. 同义词改写 - 使用不同的词汇表达相同含义
2. 展开缩写 - 将缩写展开为完整形式
3. 口语化改写 - 将正式表达转为口语化
4. 专业术语化 - 使用更专业的审计术语
5. 中英互换 - 在中文和英文之间切换表达

确保生成的查询：
- 与原查询语义相近
- 覆盖不同的检索角度
- 使用审计领域的专业术语

只返回JSON格式的结果，不要添加其他内容。
"""),
        ("human", "原始查询：{query}")
    ])
    
    # 初始化LLM
    llm = ChatOpenAI(
        model=DEEPSEEK_MODEL,
        api_key=DEEPSEEK_API_KEY,
        base_url=DEEPSEEK_BASE_URL,
        temperature=0.7,  # 较高temperature以生成多样性
        streaming=False
    )
    
    # 创建链
    chain = prompt | llm
    
    logger.info("查询重写链创建成功")
    return chain


def parse_rewrite_result(text: str) -> dict:
    """解析查询重写结果"""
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
    return {"original_query": "", "rewritten_queries": [], "reasoning": "解析失败"}


def rewrite_query(query: str) -> RewriteQueries:
    """
    重写用户查询
    
    Args:
        query: 原始查询文本
        
    Returns:
        RewriteQueries对象
    """
    logger.info(f"开始查询重写: {query[:50]}...")
    
    try:
        chain = create_query_rewrite_chain()
        response = chain.invoke({"query": query})
        result_text = response.content if hasattr(response, 'content') else str(response)
        
        parsed = parse_rewrite_result(result_text)
        
        result = RewriteQueries(
            original_query=parsed.get("original_query", query),
            rewritten_queries=parsed.get("rewritten_queries", [query]),
            reasoning=parsed.get("reasoning", "")
        )
        
        logger.info(f"查询重写完成，生成{len(result.rewritten_queries)}个重写查询")
        return result
    except Exception as e:
        logger.error(f"查询重写失败: {str(e)}")
        # 返回默认值（只包含原查询）
        return RewriteQueries(
            original_query=query,
            rewritten_queries=[query],
            reasoning=f"重写失败，返回原始查询: {str(e)}"
        )


# 测试
if __name__ == "__main__":
    logging.basicConfig(level=logging.DEBUG)
    
    test_queries = [
        "商誉减值测试怎么做",
        "审计报告的标准格式是什么",
        "内部控制的要素包括哪些"
    ]
    
    for q in test_queries:
        result = rewrite_query(q)
        print(f"\n原始查询: {q}")
        print(f"重写理由: {result.reasoning}")
        print("重写查询:")
        for i, q_rewrite in enumerate(result.rewritten_queries, 1):
            print(f"  {i}. {q_rewrite}")
