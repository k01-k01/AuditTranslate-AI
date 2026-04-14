"""
提示词模板
用于LangChain链的提示词管理
"""
import logging
from typing import Dict, Any
from langchain_core.prompts import PromptTemplate, ChatPromptTemplate

logger = logging.getLogger(__name__)


class PromptTemplates:
    """
    提示词模板集合
    统一管理所有提示词模板
    """
    
    # 意图识别模板
    INTENT_TEMPLATE = """
你是一个专业的审计翻译助手，负责分析用户查询的意图。

可识别的意图类型：
1. translation - 翻译请求（如：请翻译这句话、将中文翻译成英文等）
2. definition - 定义查询（如：什么是商誉、商誉的定义是什么）
3. explanation - 解释说明（如：解释一下审计流程、内部控制是什么）
4. comparison - 比较请求（如：商誉和无形资产的区別、比较IFRS和GAAP）
5. general - 一般性问题

请分析用户输入，判断其意图。

用户输入：{query}

请以JSON格式返回结果：
{
    "intent": "意图类型",
    "source_lang": "源语言",
    "target_lang": "目标语言",
    "confidence": 置信度(0-1),
    "reasoning": "识别理由"
}
"""
    
    # 实体抽取模板
    ENTITY_TEMPLATE = """
你是一个专业的审计翻译助手，擅长从用户查询中提取关键实体。

可识别的实体类型：
1. accounting_term - 会计术语（如：商誉、减值、资产重组）
2. standard - 审计准则（如：IFRS 3、US GAAP、ISA 315）
3. regulation - 法规（如：SOX法案、萨班斯法案）
4. company - 公司名称
5. person - 人名

请从用户输入中提取所有相关实体。

用户输入：{query}

请以JSON格式返回结果：
{
    "entities": [
        {
            "name": "实体名称",
            "type": "实体类型",
            "english": "英文名称(如果有)",
            "chinese": "中文名称(如果有)"
        }
    ],
    "summary": "实体摘要说明"
}
"""
    
    # 查询重写模板
    QUERY_REWRITE_TEMPLATE = """
你是一个专业的审计翻译助手，负责改写用户查询以优化检索效果。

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

原始查询：{query}

请以JSON格式返回结果：
{
    "original_query": "原始查询",
    "rewritten_queries": ["重写查询1", "重写查询2", "重写查询3"],
    "reasoning": "重写理由说明"
}
"""
    
    # HyDE模板
    HIDE_TEMPLATE = """
你是一个专业的审计翻译助手，基于用户查询生成"假设性答案文档"。

HyDE（假设性文档嵌入）技术的核心思想：
1. 根据用户问题，生成一个"理想答案"的假设性文档
2. 这个假设性文档模拟了文档库中最相关文档可能的样子
3. 用这个假设性文档去检索，比直接用问题检索效果更好

生成要求：
- 文档长度适中（100-300字）
- 包含专业的审计术语和解释
- 格式类似真实的审计文档
- 可以生成2-3个不同角度的假设性答案

用户查询：{query}

请以JSON格式返回结果：
{
    "query": "原始查询",
    "hypothetical_docs": [
        {
            "content": "假设性文档内容",
            "key_points": ["关键点1", "关键点2"]
        }
    ],
    "summary": "总结说明"
}
"""
    
    # 回答生成模板
    ANSWER_TEMPLATE = """
你是一个专业的审计翻译助手，负责根据检索到的上下文信息回答用户问题。

回答要求：
1. 基于提供的上下文信息进行回答，不要编造信息
2. 使用专业的审计术语，保持翻译的准确性
3. 如果上下文不足以回答问题，请明确指出
4. 保持回答简洁、清晰、专业
5. 中英双语回答时，保持术语对照
6. 适当引用上下文中的内容作为支撑

上下文信息来源：
{context}

用户问题：{question}

请根据以上上下文信息回答：
"""
    
    # 翻译模板
    TRANSLATION_TEMPLATE = """
你是一个专业的审计翻译助手，负责将审计相关文本从{source_lang}翻译成{target_lang}。

术语参考：
{context}

请翻译以下文本，保持审计专业术语的准确性：
{text}

翻译要求：
1. 保持审计专业术语的一致性
2. 参考上述术语表中的标准译法
3. 翻译流畅、自然
4. 对于专业术语，保留中英对照
"""
    
    # 获取意图识别提示模板
    @staticmethod
    def get_intent_prompt() -> PromptTemplate:
        return PromptTemplate.from_template(PromptTemplates.INTENT_TEMPLATE)
    
    # 获取实体抽取提示模板
    @staticmethod
    def get_entity_prompt() -> PromptTemplate:
        return PromptTemplate.from_template(PromptTemplates.ENTITY_TEMPLATE)
    
    # 获取查询重写提示模板
    @staticmethod
    def get_query_rewrite_prompt() -> PromptTemplate:
        return PromptTemplate.from_template(PromptTemplates.QUERY_REWRITE_TEMPLATE)
    
    # 获取HyDE提示模板
    @staticmethod
    def get_hyde_prompt() -> PromptTemplate:
        return PromptTemplate.from_template(PromptTemplates.HIDE_TEMPLATE)
    
    # 获取回答生成提示模板
    @staticmethod
    def get_answer_prompt() -> ChatPromptTemplate:
        return ChatPromptTemplate.from_messages([
            ("system", PromptTemplates.ANSWER_TEMPLATE.split("上下文信息来源：\n{context}")[0]),
            ("human", "上下文信息来源：\n{context}\n\n用户问题：{question}")
        ])
    
    # 获取翻译提示模板
    @staticmethod
    def get_translation_prompt(source_lang: str, target_lang: str) -> PromptTemplate:
        template = PromptTemplates.TRANSLATION_TEMPLATE.format(
            source_lang=source_lang,
            target_lang=target_lang
        )
        return PromptTemplate.from_template(template)


# 测试
if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    
    # 测试获取模板
    intent_prompt = PromptTemplates.get_intent_prompt()
    print("意图识别提示模板:")
    print(intent_prompt.template[:200] + "...")
    
    print("\n" + "=" * 60)
    
    translation_prompt = PromptTemplates.get_translation_prompt("英文", "中文")
    print("\n翻译提示模板:")
    print(translation_prompt.template[:200] + "...")
