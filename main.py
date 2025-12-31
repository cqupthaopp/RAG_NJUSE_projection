"""
Main entry point for NJU SE Agent
"""

import argparse
import json
import sys
from typing import Dict, Any

from nju_se_agent import NJUSEAgent
from utils import load_se_documents, create_sample_se_documents, validate_environment
from platform_integration import PlatformManager
from config import settings


def initialize_agent() -> NJUSEAgent:
    """初始化智能体"""
    print("正在初始化南大软件学院SE流程智能体...")

    # 验证环境
    issues = validate_environment()
    if issues:
        print("环境配置问题：")
        for issue in issues:
            print(f"- {issue}")
        print("请解决以上问题后重试。")
        sys.exit(1)

    # 创建智能体实例
    agent = NJUSEAgent()

    # 加载SE知识文档
    print("正在加载SE流程知识...")
    se_documents = load_se_documents()
    agent.add_se_knowledge(se_documents)

    print("智能体初始化完成！")
    return agent


def interactive_mode(agent: NJUSEAgent):
    """交互模式"""
    print("\n=== 南大软件学院SE流程智能体 ===")
    print("输入 'quit' 退出，输入 'help' 查看帮助")
    print("-" * 50)

    user_id = "interactive_user"

    while True:
        try:
            user_input = input("\n用户: ").strip()

            if user_input.lower() in ['quit', 'exit', 'q']:
                print("再见！")
                break

            if user_input.lower() in ['help', 'h']:
                print_help()
                continue

            if not user_input:
                continue

            # 处理查询
            print("智能体思考中...")
            result = agent.process_query(user_input, user_id)

            print(f"\n智能体: {result['response']}")
            print(".2f"            print(f"检索文档: {result['retrieved_docs']} | 使用工具: {len(result['tools_used'])}")

            # 显示工具结果
            if result['tool_results']:
                print("\n工具结果:")
                for tool, tool_result in result['tool_results'].items():
                    print(f"- {tool}: {tool_result[:100]}...")

        except KeyboardInterrupt:
            print("\n再见！")
            break
        except Exception as e:
            print(f"错误: {e}")


def print_help():
    """显示帮助信息"""
    help_text = """
=== 智能体使用帮助 ===

可用命令：
- help/h: 显示此帮助
- quit/exit/q: 退出程序

智能体功能：
1. SE流程咨询：需求工程、软件设计、测试策略等
2. 代码分析：代码质量评估和改进建议
3. 工具使用：网络搜索、计算器、文档阅读等
4. 流程验证：验证软件工程流程的完整性

示例问题：
- "什么是软件需求工程？"
- "如何进行单元测试？"
- "敏捷开发的优势是什么？"
- "给我一个软件设计的最佳实践"

特殊功能：
- 分析代码：输入代码片段
- 验证流程：描述软件开发流程
- 搜索信息：包含"搜索"关键词
"""
    print(help_text)


def api_mode(agent: NJUSEAgent, query: str, user_id: str = "api_user"):
    """API模式 - 处理单个查询"""
    result = agent.process_query(query, user_id)

    # 输出JSON格式结果
    output = {
        "query": query,
        "response": result["response"],
        "processing_time": result["processing_time"],
        "conversation_id": result["conversation_id"],
        "retrieved_docs": result["retrieved_docs"],
        "tools_used": result["tools_used"],
        "memory_stats": agent.get_memory_stats()
    }

    print(json.dumps(output, ensure_ascii=False, indent=2))


def deployment_mode(platform: str):
    """部署模式"""
    print(f"正在部署到 {platform} 平台...")

    manager = PlatformManager()
    config = manager.get_deployment_config()

    result = manager.deploy_to_platform(platform, config)

    if result["success"]:
        print("✅ 部署成功！"        print(f"智能体ID: {result['agent_id']}")

        # 生成DSL文件
        dsl_content = manager.create_deployment_dsl(platform, config)
        dsl_filename = f"deployment/{platform}_dsl.yaml"

        with open(dsl_filename, 'w', encoding='utf-8') as f:
            f.write(dsl_content)

        print(f"DSL文件已生成: {dsl_filename}")

    else:
        print("❌ 部署失败！"        print(f"错误: {result.get('error', '未知错误')}")


def test_mode(agent: NJUSEAgent):
    """测试模式"""
    print("运行智能体测试...")

    test_queries = [
        "什么是软件需求工程？",
        "如何进行软件测试？",
        "解释敏捷开发",
        "UML有哪些图表？",
        "软件维护的类型有哪些？"
    ]

    for query in test_queries:
        print(f"\n测试查询: {query}")
        result = agent.process_query(query, "test_user")
        print(f"回答: {result['response'][:200]}...")
        print(f"处理时间: {result['processing_time']:.2f}秒")

    print("\n测试完成！")


def main():
    parser = argparse.ArgumentParser(description="南大软件学院SE流程智能体")
    parser.add_argument("--mode", choices=["interactive", "api", "deploy", "test"],
                       default="interactive", help="运行模式")
    parser.add_argument("--query", help="API模式的查询内容")
    parser.add_argument("--platform", choices=["huawei", "alibaba"], help="部署平台")
    parser.add_argument("--user-id", default="default", help="用户ID")

    args = parser.parse_args()

    # 创建示例文档（如果不存在）
    try:
        create_sample_se_documents()
    except:
        pass

    # 初始化智能体
    agent = initialize_agent()

    # 根据模式运行
    if args.mode == "interactive":
        interactive_mode(agent)
    elif args.mode == "api":
        if not args.query:
            print("API模式需要提供--query参数")
            sys.exit(1)
        api_mode(agent, args.query, args.user_id)
    elif args.mode == "deploy":
        if not args.platform:
            print("部署模式需要提供--platform参数")
            sys.exit(1)
        deployment_mode(args.platform)
    elif args.mode == "test":
        test_mode(agent)


if __name__ == "__main__":
    main()
