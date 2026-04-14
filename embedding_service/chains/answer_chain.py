"""
回答生成链（Answer Generation Chain）
使用LangChain + LLM基于检索结果生成最终回答
"""
import logging
from typing import List, Optional
from langchain_core.prompts import ChatPromptTemplate
from langchain_openai import ChatOpenAI
from langchain_core.documents import Document

import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from config import DEEPSEEK_API_KEY, DEEPSEEK_BASE_URL, DEEPSEEK_MODEL

logger = logging.getLogger(__name__)


def create_answer_generation_chain():
    """
    创建回答生成链
    
    Returns:
        可调用的LangChain链
    """
    logger.info("创建回答生成链...")
    
    # 定义提示模板
    prompt = ChatPromptTemplate.from_messages([
        ("system", """你是一个专业的审计翻译助手，负责根据检索到的上下文信息回答用户问题。

回答要求：
1. 基于提供的上下文信息进行回答，不要编造信息
2. 使用专业的审计术语，保持翻译的准确性
3. 如果上下文不足以回答问题，请明确指出
4. 保持回答简洁、清晰、专业
5. 中英双语回答时，保持术语对照
6. 适当引用上下文中的内容作为支撑

上下文信息来源：
{context}
"""),
        ("human", "用户问题：{question}\n\n请根据以上上下文信息回答：")
    ])
    
    # 初始化LLM
    llm = ChatOpenAI(
        model=DEEPSEEK_MODEL,
        api_key=DEEPSEEK_API_KEY,
        base_url=DEEPSEEK_BASE_URL,
        temperature=0.3,  # 较低temperature以保持准确性
        streaming=False
    )
    
    # 创建链
    chain = prompt | llm
    
    logger.info("回答生成链创建成功")
    return chain


def format_context(documents: List[Document]) -> str:
    """
    将文档列表格式化为上下文字符串
    
    Args:
        documents: Document对象列表
        
    Returns:
        格式化的上下文字符串
    """
    if not documents:
        return "（未找到相关文档）"
    
    context_parts = []
    for i, doc in enumerate(documents, 1):
        content = doc.page_content if hasattr(doc, 'page_content') else str(doc)
        source = doc.metadata.get('source', '未知来源') if hasattr(doc, 'metadata') else '未知来源'
        context_parts.append(f"[文档{i}]\n来源：{source}\n内容：{content}")
    
    return "\n\n".join(context_parts)


def generate_answer(
    question: str,
    documents: List[Document],
    intent: Optional[str] = None
) -> str:
    """
    基于检索结果生成回答
    
    Args:
        question: 用户问题
        documents: 检索到的文档列表
        intent: 识别到的用户意图（可选）
        
    Returns:
        生成的答案
    """
    logger.info(f"开始生成回答: 问题长度={len(question)}, 文档数量={len(documents)}")
    
    try:
        # 格式化上下文
        context = format_context(documents)
        
        # 创建链并执行
        chain = create_answer_generation_chain()
        answer = chain.invoke({
            "context": context,
            "question": question
        })
        
        logger.info("回答生成完成")
        return answer.content
        
    except Exception as e:
        logger.error(f"回答生成失败: {str(e)}")
        return f"回答生成失败：{str(e)}"


def generate_translation(
    text: str,
    source_lang: str,
    target_lang: str,
    documents: List[Document]
) -> str:
    """
    生成翻译结果
    
    Args:
        text: 待翻译文本
        source_lang: 源语言
        target_lang: 目标语言
        documents: 检索到的术语参考文档
        
    Returns:
        翻译结果
    """
    logger.info(f"开始翻译: {source_lang} -> {target_lang}")
    
    # 构建翻译提示
    context = format_context(documents)
    
    prompt = f"""你是一个专业的审计翻译助手，负责将审计相关文本从{source_lang}翻译成{target_lang}。

术语参考：
{context}

请翻译以下文本，保持审计专业术语的准确性：
{text}

翻译要求：
1. 保持审计专业术语的一致性
2. 参考上述术语表中的标准译法
3. 翻译流畅、自然
"""
    
    try:
        llm = ChatOpenAI(
            model=DEEPSEEK_MODEL,
            api_key=DEEPSEEK_API_KEY,
            base_url=DEEPSEEK_BASE_URL,
            temperature=0.3,
            streaming=False
        )
        
        response = llm.invoke(prompt)
        logger.info("翻译完成")
        return response.content
        
    except Exception as e:
        logger.error(f"翻译失败: {str(e)}")
        return f"翻译失败：{str(e)}"


# 测试
if __name__ == "__main__":
    logging.basicConfig(level=logging.DEBUG)
    
    # 模拟检索结果
    test_docs = [
        Document(
            page_content="商誉(Goodwill)是指企业在合并中支付的购买成本超过被购买资产公允价值净值的部分。",
            metadata={"source": "国际审计准则"}
        ),
        Document(
            page_content="减值测试(Impairment Testing)：企业应在每个报告期末对商誉进行减值测试。",
            metadata={"source": "审计实操规范"}
        )
    ]
    
    # 测试问答
    question = "什么是商誉减值测试？"
    answer = generate_answer(question, test_docs)
    print(f"\n问题: {question}")
    print(f"回答: {answer}")
    
    # 测试翻译
    text = "Goodwill impairment testing"
    translation = generate_translation(text, "英文", "中文", test_docs)
    print(f"\n原文: {text}")
    print(f"翻译: {translation}")