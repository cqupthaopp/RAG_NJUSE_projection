"""
Unit tests for NJU SE Agent
"""

import unittest
from unittest.mock import Mock, patch
import sys
import os

# Add project root to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from nju_se_agent import NJUSEAgent
from rag_system import RAGSystem
from tools_plugins import ToolManager
from memory_system import MemoryManager


class TestNJUSEAgent(unittest.TestCase):
    """Test cases for NJU SE Agent"""

    def setUp(self):
        """Set up test fixtures"""
        self.agent = NJUSEAgent()

    def test_agent_initialization(self):
        """Test agent initialization"""
        self.assertIsInstance(self.agent.rag_system, RAGSystem)
        self.assertIsInstance(self.agent.tool_manager, ToolManager)
        self.assertIsInstance(self.agent.memory_manager, MemoryManager)
        self.assertIsNotNone(self.agent.llm)

    def test_process_query_basic(self):
        """Test basic query processing"""
        query = "什么是软件需求工程？"
        user_id = "test_user"

        # Mock the LLM to avoid API calls
        with patch.object(self.agent, 'llm') as mock_llm:
            mock_llm.return_value.content = "软件需求工程是...的回答"

            result = self.agent.process_query(query, user_id)

            self.assertIn('response', result)
            self.assertIn('conversation_id', result)
            self.assertIn('processing_time', result)
            self.assertGreater(result['processing_time'], 0)

    def test_memory_stats(self):
        """Test memory statistics"""
        stats = self.agent.get_memory_stats()
        self.assertIn('memory_type', stats)

    def test_tool_execution(self):
        """Test tool execution"""
        # Test calculator tool
        result = self.agent.tool_manager.execute_tool('calculator', expression='2+3')
        self.assertEqual(result, '5')

        # Test invalid tool
        result = self.agent.tool_manager.execute_tool('invalid_tool')
        self.assertIn('未知工具', result)

    def test_conversation_history(self):
        """Test conversation history retrieval"""
        user_id = "test_user"
        history = self.agent.get_conversation_history(user_id)
        self.assertIsInstance(history, list)

    def test_se_validation(self):
        """Test SE process validation"""
        process_desc = "我们先收集需求，然后设计，最后编码测试"
        result = self.agent.validate_se_process(process_desc)
        # Result should be parseable JSON
        self.assertIsInstance(result, dict) or isinstance(result, str)


class TestRAGSystem(unittest.TestCase):
    """Test cases for RAG System"""

    def setUp(self):
        self.rag = RAGSystem()

    def test_rag_initialization(self):
        """Test RAG system initialization"""
        self.assertIsNotNone(self.rag.embedding_manager)
        self.assertIsNotNone(self.rag.vector_store_manager)
        self.assertIsNotNone(self.rag.hybrid_retriever)
        self.assertIsNotNone(self.rag.reranker)
        self.assertIsNotNone(self.rag.filter_manager)

    def test_retrieve_empty(self):
        """Test retrieval with empty knowledge base"""
        results = self.rag.retrieve("test query")
        self.assertIsInstance(results, list)


class TestToolManager(unittest.TestCase):
    """Test cases for Tool Manager"""

    def setUp(self):
        self.tool_manager = ToolManager()

    def test_available_tools(self):
        """Test getting available tools"""
        tools = self.tool_manager.get_available_tools()
        self.assertIsInstance(tools, list)
        self.assertIn('calculator', tools)
        self.assertIn('se_validator', tools)

    def test_calculator_tool(self):
        """Test calculator tool"""
        result = self.tool_manager.execute_tool('calculator', expression='10*5')
        self.assertEqual(result, '50')

    def test_se_validator_tool(self):
        """Test SE validator tool"""
        process_desc = "需求分析 -> 设计 -> 实现 -> 测试"
        result = self.tool_manager.execute_tool('se_validator', process_description=process_desc)
        self.assertIsInstance(result, str)
        # Should contain validation results
        self.assertIn('score', result.lower() or '验证' in result)


if __name__ == '__main__':
    # Create test suite
    unittest.main(verbosity=2)
