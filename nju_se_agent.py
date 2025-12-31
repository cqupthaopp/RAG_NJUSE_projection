"""
NJU Software Engineering Process Agent

Main agent implementation with RAG, tools, and memory integration
"""

import logging
from typing import List, Dict, Any, Optional
from datetime import datetime
import json

from langchain.agents import AgentType, initialize_agent
from langchain.llms import OpenAI, Anthropic
from langchain.schema import HumanMessage, AIMessage, SystemMessage
from langchain.prompts import PromptTemplate

from config import settings
from rag_system import RAGSystem, RetrievalResult
from tools_plugins import ToolManager
from memory_system import MemoryManager
from utils import setup_logging

logger = setup_logging()


class NJUSEAgent:
    """南大软件学院SE流程智能体"""

    def __init__(self):
        self.rag_system = RAGSystem()
        self.tool_manager = ToolManager()
        self.memory_manager = MemoryManager()

        # 设置嵌入管理器
        self.memory_manager.set_embedding_manager(self.rag_system.embedding_manager)

        # 初始化LLM
        self.llm = self._init_llm()

        # 系统提示词
        self.system_prompt = self._get_system_prompt()

        # 对话历史
        self.conversation_history = []

        logger.info("NJU SE Agent initialized")

    def _init_llm(self):
        """初始化大语言模型"""
        if settings.anthropic_api_key:
            return Anthropic(
                model="claude-3-sonnet-20240229",
                anthropic_api_key=settings.anthropic_api_key,
                temperature=0.3,
                max_tokens_to_sample=2000
            )
        elif settings.openai_api_key:
            return OpenAI(
                model="gpt-4-turbo-preview",
                openai_api_key=settings.openai_api_key,
                temperature=0.3,
                max_tokens=2000
            )
        else:
            raise ValueError("No LLM API key configured")

    def _get_system_prompt(self) -> str:
        """获取系统提示词"""
        return """你是一个专业的南大软件学院软件工程(SE)流程智能体。

你的核心职能：
1. 回答软件工程流程相关问题
2. 提供SE最佳实践指导
3. 使用工具辅助解决问题
4. 学习和积累SE知识

知识领域：
- 需求工程 (Requirements Engineering)
- 软件设计 (Software Design)
- 软件测试 (Software Testing)
- 敏捷开发 (Agile Development)
- UML建模 (UML Modeling)
- 软件维护 (Software Maintenance)

工作方式：
- 使用RAG技术检索相关知识
- 调用适当的工具解决问题
- 维护对话历史和学习新知识
- 提供准确、有帮助的回答

回答要求：
- 基于检索到的知识回答
- 引用相关SE概念和标准
- 提供实践建议
- 保持专业性和准确性

工具使用：
- web_search: 搜索最新SE信息
- code_analysis: 分析代码质量
- document_reader: 读取文档
- calculator: 执行计算
- se_validator: 验证SE流程
"""

    def add_se_knowledge(self, documents: List[Dict[str, str]]):
        """添加SE流程知识文档"""
        from langchain.schema import Document

        doc_objects = []
        for doc in documents:
            doc_objects.append(Document(
                page_content=doc['content'],
                metadata={
                    'title': doc.get('title', 'SE Document'),
                    'topic': doc.get('topic', 'general'),
                    'source': doc.get('source', 'manual')
                }
            ))

        self.rag_system.add_se_documents(doc_objects)
        logger.info(f"Added {len(doc_objects)} SE knowledge documents")

    def process_query(self, user_query: str, user_id: str = "default") -> Dict[str, Any]:
        """处理用户查询"""
        start_time = datetime.now()

        try:
            # 1. 检索相关知识
            relevant_docs = self.rag_system.retrieve(user_query)

            # 2. 搜索相似对话历史
            similar_conversations = self.memory_manager.search_similar_conversations(
                user_query, limit=3
            )

            # 3. 搜索相关知识
            related_knowledge = self.memory_manager.search_knowledge(
                user_query, limit=3
            )

            # 4. 决定是否使用工具
            tools_to_use = self._decide_tools(user_query, relevant_docs)

            # 5. 执行工具（如果需要）
            tool_results = {}
            if tools_to_use:
                tool_results = self._execute_tools(tools_to_use, user_query)

            # 6. 生成回答
            response = self._generate_response(
                user_query=user_query,
                relevant_docs=relevant_docs,
                similar_conversations=similar_conversations,
                related_knowledge=related_knowledge,
                tool_results=tool_results
            )

            # 7. 存储到记忆系统
            conversation_id = self.memory_manager.store_conversation(
                user_query=user_query,
                agent_response=response,
                context={
                    'user_id': user_id,
                    'relevant_docs_count': len(relevant_docs),
                    'tools_used': list(tool_results.keys())
                },
                tools_used=list(tool_results.keys())
            )

            # 8. 从回答中学习新知识
            self._learn_from_interaction(user_query, response, tool_results)

            processing_time = (datetime.now() - start_time).total_seconds()

            result = {
                'response': response,
                'conversation_id': conversation_id,
                'processing_time': processing_time,
                'retrieved_docs': len(relevant_docs),
                'tools_used': list(tool_results.keys()),
                'tool_results': tool_results,
                'similar_conversations': len(similar_conversations),
                'related_knowledge': len(related_knowledge)
            }

            logger.info(f"Query processed in {processing_time:.2f}s")
            return result

        except Exception as e:
            logger.error(f"Query processing failed: {e}")
            return {
                'response': f"抱歉，处理查询时出现错误：{str(e)}",
                'error': str(e),
                'processing_time': (datetime.now() - start_time).total_seconds()
            }

    def _decide_tools(self, query: str, relevant_docs: List[RetrievalResult]) -> List[str]:
        """决定使用哪些工具"""
        tools = []

        query_lower = query.lower()

        # 基于查询内容决定工具
        if any(keyword in query_lower for keyword in ['搜索', '查找', '最新', '信息']):
            tools.append('web_search')

        if any(keyword in query_lower for keyword in ['代码', '编程', '实现', 'function']):
            tools.append('code_analysis')

        if any(keyword in query_lower for keyword in ['计算', '度量', '评估']):
            tools.append('calculator')

        if any(keyword in query_lower for keyword in ['验证', '检查', '评估', '流程']):
            tools.append('se_validator')

        # 如果检索到的文档很少，使用网络搜索补充
        if len(relevant_docs) < 3:
            if 'web_search' not in tools:
                tools.append('web_search')

        return tools[:2]  # 限制同时使用的工具数量

    def _execute_tools(self, tools: List[str], query: str) -> Dict[str, Any]:
        """执行工具"""
        results = {}

        for tool in tools:
            try:
                if tool == 'web_search':
                    result = self.tool_manager.execute_tool('web_search', query=query)
                elif tool == 'code_analysis':
                    # 提取代码片段（简化处理）
                    result = self.tool_manager.execute_tool('code_analysis', code=query)
                elif tool == 'calculator':
                    # 提取计算表达式（简化处理）
                    result = self.tool_manager.execute_tool('calculator', expression=query)
                elif tool == 'se_validator':
                    result = self.tool_manager.execute_tool('se_validator', process_description=query)
                else:
                    result = f"未知工具: {tool}"

                results[tool] = result

            except Exception as e:
                logger.error(f"Tool execution failed: {tool}, {e}")
                results[tool] = f"工具执行失败: {str(e)}"

        return results

    def _generate_response(self, user_query: str, relevant_docs: List[RetrievalResult],
                          similar_conversations: List[Dict], related_knowledge: List[Dict],
                          tool_results: Dict[str, Any]) -> str:
        """生成回答"""
        # 构建上下文
        context_parts = []

        # 添加检索到的知识
        if relevant_docs:
            context_parts.append("相关知识：")
            for i, doc in enumerate(relevant_docs[:3], 1):
                context_parts.append(f"{i}. {doc.content[:200]}...")
            context_parts.append("")

        # 添加工具结果
        if tool_results:
            context_parts.append("工具结果：")
            for tool, result in tool_results.items():
                context_parts.append(f"{tool}: {result[:300]}...")
            context_parts.append("")

        # 添加相似对话
        if similar_conversations:
            context_parts.append("相似对话历史：")
            for conv in similar_conversations[:2]:
                context_parts.append(f"历史: {conv['content'][:200]}...")
            context_parts.append("")

        context = "\n".join(context_parts)

        # 构建提示词
        prompt = f"""{self.system_prompt}

用户查询：{user_query}

{context}

请基于以上信息，提供准确、专业的回答。"""

        try:
            # 使用LLM生成回答
            messages = [SystemMessage(content=self.system_prompt), HumanMessage(content=prompt)]
            response = self.llm(messages)

            return response.content if hasattr(response, 'content') else str(response)

        except Exception as e:
            logger.error(f"Response generation failed: {e}")
            return "抱歉，我无法生成回答。请稍后重试。"

    def _learn_from_interaction(self, query: str, response: str, tool_results: Dict[str, Any]):
        """从交互中学习"""
        try:
            # 提取关键知识点
            if len(response) > 100 and len(query) > 10:
                # 简单的学习逻辑：如果回答足够长且详细，认为是高质量知识
                topic = self._extract_topic(query)

                self.memory_manager.store_knowledge(
                    topic=topic,
                    content=f"Q: {query}\nA: {response}",
                    source="conversation_learning",
                    confidence=0.8,
                    tags=["learned", "conversation", topic]
                )

        except Exception as e:
            logger.error(f"Learning failed: {e}")

    def _extract_topic(self, query: str) -> str:
        """提取查询主题"""
        topics = {
            '需求': 'requirements',
            '设计': 'design',
            '测试': 'testing',
            '敏捷': 'agile',
            'uml': 'uml',
            '维护': 'maintenance',
            '编码': 'implementation'
        }

        query_lower = query.lower()
        for keyword, topic in topics.items():
            if keyword in query_lower:
                return topic

        return 'general'

    def get_conversation_history(self, user_id: str, limit: int = 10) -> List[Dict[str, Any]]:
        """获取对话历史"""
        conversations = self.memory_manager.retrieve_conversation_history(user_id, limit)

        return [{
            'id': conv.id,
            'query': conv.user_query,
            'response': conv.agent_response,
            'timestamp': conv.timestamp.isoformat(),
            'tools_used': conv.tools_used
        } for conv in conversations]

    def get_memory_stats(self) -> Dict[str, Any]:
        """获取记忆统计"""
        return self.memory_manager.get_memory_stats()

    def validate_se_process(self, process_description: str) -> Dict[str, Any]:
        """验证SE流程"""
        result = self.tool_manager.execute_tool('se_validator', process_description=process_description)

        try:
            return json.loads(result)
        except:
            return {"error": "无法解析验证结果", "raw_result": result}

    def search_web(self, query: str) -> str:
        """网络搜索"""
        return self.tool_manager.execute_tool('web_search', query=query)

    def analyze_code(self, code: str, language: str = "python") -> str:
        """代码分析"""
        return self.tool_manager.execute_tool('code_analysis', code=code, language=language)
