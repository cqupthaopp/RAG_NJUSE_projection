"""
Tools and Plugins for NJU SE Process Agent

Includes:
- Web search tools
- Code analysis tools
- Document reading tools
- Calculator and utilities
- MCP server integration
"""

import logging
from typing import List, Dict, Any, Optional
from abc import ABC, abstractmethod
import json
import re

from langchain.tools import BaseTool
from langchain.utilities import GoogleSearchAPIWrapper
from langchain.agents import Tool
import requests
from bs4 import BeautifulSoup
import PyPDF2
from io import BytesIO

from config import settings, RAG_CONFIG
from utils import setup_logging

logger = setup_logging()


class BaseSEPlugin(ABC):
    """SE流程插件基类"""

    @abstractmethod
    def execute(self, **kwargs) -> str:
        """执行插件功能"""
        pass

    @property
    @abstractmethod
    def name(self) -> str:
        """插件名称"""
        pass

    @property
    @abstractmethod
    def description(self) -> str:
        """插件描述"""
        pass


class WebSearchPlugin(BaseSEPlugin):
    """网络搜索插件"""

    def __init__(self):
        self.search = GoogleSearchAPIWrapper()

    @property
    def name(self) -> str:
        return "web_search"

    @property
    def description(self) -> str:
        return "搜索最新的软件工程相关信息和最佳实践"

    def execute(self, query: str, num_results: int = 5) -> str:
        """执行网络搜索"""
        try:
            results = self.search.results(query, num_results)
            formatted_results = []

            for result in results:
                formatted_results.append(f"""
标题: {result.get('title', 'N/A')}
链接: {result.get('link', 'N/A')}
摘要: {result.get('snippet', 'N/A')}
---
""")

            return "\n".join(formatted_results)
        except Exception as e:
            logger.error(f"Web search failed: {e}")
            return f"搜索失败: {str(e)}"


class CodeAnalysisPlugin(BaseSEPlugin):
    """代码分析插件"""

    @property
    def name(self) -> str:
        return "code_analysis"

    @property
    def description(self) -> str:
        return "分析代码质量和软件工程最佳实践"

    def execute(self, code: str, language: str = "python") -> str:
        """分析代码"""
        analysis = {
            "language": language,
            "lines": len(code.split('\n')),
            "complexity": self._calculate_complexity(code),
            "issues": self._find_issues(code, language),
            "suggestions": self._get_suggestions(code, language)
        }

        return json.dumps(analysis, ensure_ascii=False, indent=2)

    def _calculate_complexity(self, code: str) -> str:
        """计算代码复杂度"""
        # 简化的复杂度计算
        indent_levels = []
        for line in code.split('\n'):
            stripped = line.strip()
            if stripped and not stripped.startswith('#'):
                indent = len(line) - len(line.lstrip())
                indent_levels.append(indent)

        max_indent = max(indent_levels) if indent_levels else 0
        if max_indent > 24:
            return "高复杂度"
        elif max_indent > 12:
            return "中等复杂度"
        else:
            return "低复杂度"

    def _find_issues(self, code: str, language: str) -> List[str]:
        """查找代码问题"""
        issues = []

        # 检查常见的代码问题
        if language == "python":
            if "print(" in code and "import logging" not in code:
                issues.append("建议使用logging而不是print进行日志记录")
            if len([line for line in code.split('\n') if line.strip()]) > 50:
                issues.append("函数过长，建议拆分成多个小函数")
            if "TODO" in code or "FIXME" in code:
                issues.append("发现未完成的TODO或FIXME注释")

        return issues

    def _get_suggestions(self, code: str, language: str) -> List[str]:
        """提供改进建议"""
        suggestions = []

        if language == "python":
            suggestions.extend([
                "遵循PEP 8编码规范",
                "添加适当的文档字符串",
                "使用类型注解提高代码可读性",
                "编写单元测试",
                "使用异常处理替代返回错误码"
            ])

        return suggestions


class DocumentReaderPlugin(BaseSEPlugin):
    """文档阅读插件"""

    @property
    def name(self) -> str:
        return "document_reader"

    @property
    def description(self) -> str:
        return "读取和解析PDF、文本等文档"

    def execute(self, file_path: str, file_type: str = "auto") -> str:
        """读取文档"""
        try:
            if file_path.endswith('.pdf') or file_type == "pdf":
                return self._read_pdf(file_path)
            elif file_path.endswith('.txt') or file_type == "txt":
                return self._read_text(file_path)
            else:
                return f"不支持的文件类型: {file_type}"
        except Exception as e:
            logger.error(f"Document reading failed: {e}")
            return f"文档读取失败: {str(e)}"

    def _read_pdf(self, file_path: str) -> str:
        """读取PDF文件"""
        with open(file_path, 'rb') as file:
            pdf_reader = PyPDF2.PdfReader(file)
            text = ""
            for page in pdf_reader.pages:
                text += page.extract_text() + "\n"
            return text[:5000]  # 限制长度

    def _read_text(self, file_path: str) -> str:
        """读取文本文件"""
        with open(file_path, 'r', encoding='utf-8') as file:
            return file.read()[:5000]  # 限制长度


class CalculatorPlugin(BaseSEPlugin):
    """计算器插件"""

    @property
    def name(self) -> str:
        return "calculator"

    @property
    def description(self) -> str:
        return "执行数学计算和软件工程度量计算"

    def execute(self, expression: str) -> str:
        """执行计算"""
        try:
            # 安全计算，只允许基本的数学运算
            allowed_chars = set("0123456789+-*/(). ")
            if not all(c in allowed_chars for c in expression):
                return "只允许基本的数学运算"

            result = eval(expression, {"__builtins__": {}})
            return str(result)
        except Exception as e:
            return f"计算错误: {str(e)}"


class SEProcessValidatorPlugin(BaseSEPlugin):
    """SE流程验证插件"""

    @property
    def name(self) -> str:
        return "se_validator"

    @property
    def description(self) -> str:
        return "验证软件工程流程的完整性和正确性"

    def execute(self, process_description: str) -> str:
        """验证SE流程"""
        validation_results = {
            "requirements": self._check_requirements(process_description),
            "design": self._check_design(process_description),
            "implementation": self._check_implementation(process_description),
            "testing": self._check_testing(process_description),
            "maintenance": self._check_maintenance(process_description),
            "overall_score": 0,
            "recommendations": []
        }

        # 计算总分
        scores = [
            validation_results["requirements"]["score"],
            validation_results["design"]["score"],
            validation_results["implementation"]["score"],
            validation_results["testing"]["score"],
            validation_results["maintenance"]["score"]
        ]
        validation_results["overall_score"] = sum(scores) / len(scores)

        # 生成建议
        validation_results["recommendations"] = self._generate_recommendations(validation_results)

        return json.dumps(validation_results, ensure_ascii=False, indent=2)

    def _check_requirements(self, desc: str) -> Dict[str, Any]:
        """检查需求工程"""
        keywords = ["需求", "需求分析", "用户需求", "功能需求", "非功能需求"]
        found_keywords = [kw for kw in keywords if kw in desc]

        score = min(len(found_keywords) / len(keywords), 1.0)

        return {
            "score": score,
            "found_keywords": found_keywords,
            "missing": [kw for kw in keywords if kw not in desc]
        }

    def _check_design(self, desc: str) -> Dict[str, Any]:
        """检查设计阶段"""
        keywords = ["设计", "架构设计", "详细设计", "UML", "类图", "时序图"]
        found_keywords = [kw for kw in keywords if kw in desc]

        score = min(len(found_keywords) / len(keywords), 1.0)

        return {
            "score": score,
            "found_keywords": found_keywords,
            "missing": [kw for kw in keywords if kw not in desc]
        }

    def _check_implementation(self, desc: str) -> Dict[str, Any]:
        """检查实现阶段"""
        keywords = ["编码", "实现", "开发", "编程", "代码审查"]
        found_keywords = [kw for kw in keywords if kw in desc]

        score = min(len(found_keywords) / len(keywords), 1.0)

        return {
            "score": score,
            "found_keywords": found_keywords,
            "missing": [kw for kw in keywords if kw not in desc]
        }

    def _check_testing(self, desc: str) -> Dict[str, Any]:
        """检查测试阶段"""
        keywords = ["测试", "单元测试", "集成测试", "系统测试", "验收测试"]
        found_keywords = [kw for kw in keywords if kw in desc]

        score = min(len(found_keywords) / len(keywords), 1.0)

        return {
            "score": score,
            "found_keywords": found_keywords,
            "missing": [kw for kw in keywords if kw not in desc]
        }

    def _check_maintenance(self, desc: str) -> Dict[str, Any]:
        """检查维护阶段"""
        keywords = ["维护", "部署", "运维", "更新", "bug修复"]
        found_keywords = [kw for kw in keywords if kw in desc]

        score = min(len(found_keywords) / len(keywords), 1.0)

        return {
            "score": score,
            "found_keywords": found_keywords,
            "missing": [kw for kw in keywords if kw not in desc]
        }

    def _generate_recommendations(self, results: Dict[str, Any]) -> List[str]:
        """生成改进建议"""
        recommendations = []

        if results["requirements"]["score"] < 0.5:
            recommendations.append("加强需求工程阶段，包括详细的需求分析和规格说明")
        if results["design"]["score"] < 0.5:
            recommendations.append("完善设计阶段，使用UML图表进行架构设计")
        if results["implementation"]["score"] < 0.5:
            recommendations.append("建立代码规范和代码审查流程")
        if results["testing"]["score"] < 0.5:
            recommendations.append("实施完整的测试策略，包括自动化测试")
        if results["maintenance"]["score"] < 0.5:
            recommendations.append("建立运维和持续改进机制")

        return recommendations


class MCPIntegration:
    """MCP (Model Context Protocol) 集成"""

    def __init__(self):
        self.servers = {}
        self._init_servers()

    def _init_servers(self):
        """初始化MCP服务器"""
        # 这里可以集成各种MCP服务器
        # 例如：GitHub、文件系统、数据库等
        self.servers = {
            "filesystem": {
                "url": "http://localhost:3001",
                "tools": ["read_file", "list_dir", "search_files"]
            },
            "github": {
                "url": "http://localhost:3002",
                "tools": ["search_repos", "get_issues", "create_pr"]
            },
            "database": {
                "url": "http://localhost:3003",
                "tools": ["query_db", "execute_sql", "get_schema"]
            }
        }

    def call_tool(self, server_name: str, tool_name: str, **kwargs) -> Any:
        """调用MCP服务器工具"""
        if server_name not in self.servers:
            return f"未知的MCP服务器: {server_name}"

        server_config = self.servers[server_name]
        server_url = server_config["url"]

        if tool_name not in server_config["tools"]:
            return f"服务器 {server_name} 不支持工具: {tool_name}"

        try:
            # 这里应该实现实际的HTTP调用
            # 暂时返回模拟结果
            return f"MCP调用: {server_name}.{tool_name}({kwargs})"
        except Exception as e:
            logger.error(f"MCP call failed: {e}")
            return f"MCP调用失败: {str(e)}"


class ToolManager:
    """工具管理器"""

    def __init__(self):
        self.plugins = {}
        self.mcp = MCPIntegration()
        self._init_plugins()

    def _init_plugins(self):
        """初始化插件"""
        enabled_tools = RAG_CONFIG['tools']['enabled']

        if "web_search" in enabled_tools:
            self.plugins["web_search"] = WebSearchPlugin()
        if "code_analysis" in enabled_tools:
            self.plugins["code_analysis"] = CodeAnalysisPlugin()
        if "document_reader" in enabled_tools:
            self.plugins["document_reader"] = DocumentReaderPlugin()
        if "calculator" in enabled_tools:
            self.plugins["calculator"] = CalculatorPlugin()

        # SE专用插件
        self.plugins["se_validator"] = SEProcessValidatorPlugin()

    def get_available_tools(self) -> List[str]:
        """获取可用工具列表"""
        return list(self.plugins.keys()) + ["mcp_tools"]

    def execute_tool(self, tool_name: str, **kwargs) -> str:
        """执行工具"""
        if tool_name in self.plugins:
            return self.plugins[tool_name].execute(**kwargs)
        elif tool_name.startswith("mcp_"):
            # MCP工具调用
            parts = tool_name.split("_", 1)
            if len(parts) == 2:
                server_name, tool = parts
                return self.mcp.call_tool(server_name, tool, **kwargs)
        else:
            return f"未知工具: {tool_name}"

    def get_tool_description(self, tool_name: str) -> str:
        """获取工具描述"""
        if tool_name in self.plugins:
            return self.plugins[tool_name].description
        elif tool_name.startswith("mcp_"):
            return f"MCP工具: {tool_name}"
        else:
            return f"未知工具: {tool_name}"
