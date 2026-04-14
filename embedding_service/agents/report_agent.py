"""
审计报告生成 Agent
使用 LangChain 0.3.x 新 API (LangGraph) 实现
"""
import logging
from typing import Literal
from langchain_openai import ChatOpenAI
from langchain_core.messages import HumanMessage, AIMessage, SystemMessage
from langchain_core.prompts import ChatPromptTemplate
from langgraph.prebuilt import create_react_agent

import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from config import DEEPSEEK_API_KEY, DEEPSEEK_BASE_URL, DEEPSEEK_MODEL
from tools.rag_tools import get_all_tools

logger = logging.getLogger(__name__)


class ReportGenerationAgent:
    """
    审计报告生成 Agent
    
    使用 LangGraph ReAct 模式的 Agent，自动决策何时调用 RAG 检索工具，
    并根据检索结果生成审计翻译实操报告。
    """
    
    def __init__(self):
        """初始化 Agent"""
        logger.info("=" * 60)
        logger.info("初始化审计报告生成 Agent...")
        logger.info("=" * 60)
        
        # 初始化 LLM
        self.llm = ChatOpenAI(
            model=DEEPSEEK_MODEL,
            api_key=DEEPSEEK_API_KEY,
            base_url=DEEPSEEK_BASE_URL,
            temperature=0.3,
            streaming=False
        )
        
        # 获取工具
        self.tools = get_all_tools()
        logger.info(f"Agent 工具数量: {len(self.tools)}")
        for tool in self.tools:
            logger.info(f"  - {tool.name}: {tool.description[:50]}...")
        
        # 创建系统提示 - 优化为更简洁的指令
        system_prompt = """你是一个专业的审计翻译助手。

【重要规则】
1. 用户提问时，先调用 rag_search 工具检索相关文档
2. 获得检索结果后，直接基于文档内容生成完整报告
3. 只调用一次 rag_search 工具，不要重复调用
4. 直接生成报告，不要继续思考或提问

【报告要求】
- 基于检索到的文档内容
- 包含：背景介绍、具体步骤、注意事项、术语对照（中英文）
- 使用专业的审计翻译术语"""
        
        # 创建提示模板
        prompt = ChatPromptTemplate.from_messages([
            ("system", system_prompt),
            ("human", "{messages}")
        ])
        
        # 创建 Agent (使用 LangGraph)
        self.agent = create_react_agent(
            model=self.llm,
            tools=self.tools,
            prompt=prompt
        )
        
        logger.info("=" * 60)
        logger.info("审计报告生成 Agent 初始化完成")
        logger.info("=" * 60)
    
    def run(self, query: str) -> dict:
        """
        运行 Agent 生成报告
        
        Args:
            query: 用户的问题
            
        Returns:
            包含执行结果的字典
        """
        logger.info("=" * 60)
        logger.info(f"Agent 收到问题: {query[:50]}...")
        logger.info("=" * 60)
        
        try:
            # 执行 Agent
            result = self.agent.invoke({"messages": [HumanMessage(content=query)]})
            
            logger.info("=" * 60)
            logger.info("Agent 执行完成")
            logger.info("=" * 60)
            
            # 提取最终响应
            messages = result.get("messages", [])
            final_output = ""
            intermediate_steps = []
            rag_call_count = 0
            
            for msg in messages:
                if isinstance(msg, AIMessage):
                    # 检查是否调用了工具
                    if hasattr(msg, 'tool_calls') and msg.tool_calls:
                        for tc in msg.tool_calls:
                            tool_name = tc.get('name', 'unknown')
                            if tool_name == 'rag_search':
                                rag_call_count += 1
                            intermediate_steps.append({
                                "action": f"调用工具: {tool_name}",
                                "observation": "工具执行完成"
                            })
                    else:
                        # 最终回答
                        if msg.content:
                            final_output = msg.content
            
            logger.info(f"RAG 工具调用次数: {rag_call_count}")
            
            return {
                "success": True,
                "query": query,
                "output": final_output,
                "intermediate_steps": intermediate_steps
            }
            
        except Exception as e:
            logger.error(f"Agent 执行失败: {str(e)}")
            import traceback
            traceback.print_exc()
            return {
                "success": False,
                "query": query,
                "error": str(e),
                "output": ""
            }


# 全局单例
_agent_instance = None


def get_report_agent() -> ReportGenerationAgent:
    """获取报告生成 Agent 单例"""
    global _agent_instance
    if _agent_instance is None:
        _agent_instance = ReportGenerationAgent()
    return _agent_instance


# 测试
if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    
    agent = ReportGenerationAgent()
    
    # 测试
    query = "请生成一份商誉减值测试的审计翻译实操报告"
    result = agent.run(query)
    
    print(f"\n查询: {query}")
    print(f"\n成功: {result['success']}")
    print(f"\n输出:\n{result['output']}")
