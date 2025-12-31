"""
Utility functions for NJU SE Agent
"""

import logging
import os
from typing import List, Dict, Any


def setup_logging(level: str = "INFO"):
    """设置日志"""
    logging.basicConfig(
        level=getattr(logging, level.upper()),
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        handlers=[
            logging.FileHandler('logs/se_agent.log'),
            logging.StreamHandler()
        ]
    )

    # 创建logs目录
    os.makedirs('logs', exist_ok=True)

    return logging.getLogger(__name__)


def load_se_documents() -> List[Dict[str, str]]:
    """加载SE流程文档"""
    documents = []

    # 需求工程
    documents.append({
        'title': '软件需求工程',
        'topic': 'requirements',
        'source': 'nju_se_course',
        'content': """
        软件需求工程是软件开发的基础阶段，包括以下主要活动：

        1. 需求获取 (Requirements Elicitation)
           - 访谈用户和利益相关者
           - 观察用户工作流程
           - 分析现有系统
           - 市场调研

        2. 需求分析 (Requirements Analysis)
           - 需求分类：功能需求、非功能需求、约束条件
           - 需求建模：用例图、活动图、状态图
           - 需求优先级排序 (MoSCoW方法)
           - 需求冲突解决

        3. 需求规格说明 (Requirements Specification)
           - 编写SRS (Software Requirements Specification)
           - 使用结构化语言描述需求
           - 需求可追溯性

        4. 需求验证 (Requirements Validation)
           - 需求评审
           - 原型验证
           - 用户接受测试

        最佳实践：
        - 及早涉及用户
        - 使用迭代开发
        - 保持需求可管理性
        - 建立需求基线
        """
    })

    # 软件设计
    documents.append({
        'title': '软件设计原则',
        'topic': 'design',
        'source': 'nju_se_course',
        'content': """
        软件设计是连接需求和实现的桥梁，包括架构设计和详细设计。

        1. 架构设计 (Architectural Design)
           - 分层架构：表现层、业务逻辑层、数据访问层
           - MVC模式：Model-View-Controller
           - 微服务架构
           - 设计模式应用

        2. 详细设计 (Detailed Design)
           - 类图设计
           - 序列图设计
           - 数据库设计
           - 接口设计

        3. 设计原则 (SOLID)
           - 单一职责原则 (Single Responsibility)
           - 开闭原则 (Open-Closed)
           - 里氏替换原则 (Liskov Substitution)
           - 接口隔离原则 (Interface Segregation)
           - 依赖倒置原则 (Dependency Inversion)

        4. 设计质量属性
           - 可维护性
           - 可扩展性
           - 可重用性
           - 性能效率

        UML图表应用：
        - 用例图：描述系统功能
        - 类图：描述系统结构
        - 序列图：描述交互过程
        - 状态图：描述对象状态变化
        """
    })

    # 软件测试
    documents.append({
        'title': '软件测试策略',
        'topic': 'testing',
        'source': 'nju_se_course',
        'content': """
        软件测试是保证软件质量的关键过程。

        1. 测试级别 (Testing Levels)
           - 单元测试 (Unit Testing)
           - 集成测试 (Integration Testing)
           - 系统测试 (System Testing)
           - 验收测试 (Acceptance Testing)

        2. 测试类型 (Testing Types)
           - 功能测试：验证功能正确性
           - 性能测试：验证性能指标
           - 安全测试：验证安全漏洞
           - 兼容性测试：验证跨平台兼容
           - 可用性测试：验证用户体验

        3. 测试技术 (Testing Techniques)
           - 黑盒测试：等价类划分、边界值分析、决策表
           - 白盒测试：语句覆盖、分支覆盖、路径覆盖
           - 灰盒测试：结合黑白盒特点

        4. 测试驱动开发 (TDD)
           - 先写测试，再写代码
           - 重构保证代码质量
           - 持续集成保证构建质量

        5. 自动化测试
           - 单元测试框架：JUnit、pytest
           - UI自动化：Selenium、Appium
           - API测试：Postman、RestAssured
           - 性能测试：JMeter、LoadRunner

        最佳实践：
        - 测试先行
        - 持续测试
        - 缺陷管理
        - 测试度量和报告
        """
    })

    # 敏捷开发
    documents.append({
        'title': '敏捷软件开发',
        'topic': 'agile',
        'source': 'nju_se_course',
        'content': """
        敏捷开发强调适应性和客户合作，代表方法包括Scrum、XP、Kanban等。

        1. Scrum框架
           - 角色：Product Owner、Scrum Master、Development Team
           - 工件：Product Backlog、Sprint Backlog、Increment
           - 仪式：Sprint Planning、Daily Scrum、Sprint Review、Sprint Retrospective

        2. 用户故事 (User Stories)
           - 格式：As a [user], I want [goal] so that [benefit]
           - INVEST原则：Independent、Negotiable、Valuable、Estimable、Small、Testable
           - 故事点估算 (Planning Poker)

        3. 持续集成/持续部署 (CI/CD)
           - 自动化构建
           - 自动化测试
           - 自动化部署
           - 工具：Jenkins、GitLab CI、GitHub Actions

        4. 敏捷实践
           - 结对编程
           - 代码审查
           - 重构
           - 站立会议

        5. 敏捷度量
           - 速度 (Velocity)
           - 燃尽图 (Burndown Chart)
           - 累积流图 (Cumulative Flow Diagram)
           - 团队满意度

        挑战与解决方案：
        - 需求变化：拥抱变化，频繁交付
        - 团队协作：面对面沟通，自组织团队
        - 质量保证：测试驱动开发，持续集成
        """
    })

    # UML建模
    documents.append({
        'title': 'UML统一建模语言',
        'topic': 'uml',
        'source': 'nju_se_course',
        'content': """
        UML (Unified Modeling Language) 是软件工程的标准建模语言。

        1. 结构图 (Structure Diagrams)
           - 类图 (Class Diagram)：描述系统静态结构
           - 对象图 (Object Diagram)：描述对象实例
           - 组件图 (Component Diagram)：描述组件关系
           - 部署图 (Deployment Diagram)：描述系统部署

        2. 行为图 (Behavior Diagrams)
           - 用例图 (Use Case Diagram)：描述系统功能
           - 序列图 (Sequence Diagram)：描述交互时序
           - 通信图 (Communication Diagram)：描述对象交互
           - 状态图 (State Diagram)：描述状态变化
           - 活动图 (Activity Diagram)：描述工作流程

        3. UML建模过程
           - 需求建模：用例图、活动图
           - 分析建模：类图、序列图
           - 设计建模：详细类图、组件图
           - 实现建模：组件图、部署图

        4. UML工具
           - Enterprise Architect
           - Rational Rose
           - Visual Paradigm
           - StarUML

        最佳实践：
        - 选择合适的图表
        - 保持模型简洁
        - 与代码同步更新
        - 用于沟通而非文档
        """
    })

    # 软件维护
    documents.append({
        'title': '软件维护与演化',
        'topic': 'maintenance',
        'source': 'nju_se_course',
        'content': """
        软件维护是软件生命周期的重要阶段，包括修改和更新软件系统。

        1. 维护类型 (Types of Maintenance)
           - 更正性维护 (Corrective)：修复缺陷
           - 适应性维护 (Adaptive)：适应环境变化
           - 完善性维护 (Perfective)：改进性能和功能
           - 预防性维护 (Preventive)：改进可维护性

        2. 维护过程
           - 问题报告和分类
           - 影响分析
           - 维护设计
           - 实现和测试
           - 文档更新

        3. 遗留系统现代化 (Legacy System Modernization)
           - 系统重新工程
           - 系统迁移
           - 架构重建
           - 技术栈升级

        4. 软件演化 (Software Evolution)
           - Lehman定律
           - 软件熵增加
           - 重构技术
           - 架构演化

        5. 维护度量
           - 维护成本
           - 维护效率
           - 缺陷修复时间
           - 用户满意度

        挑战：
        - 文档不完整
        - 技术债务积累
        - 团队知识流失
        - 依赖关系复杂

        最佳实践：
        - 编写可维护代码
        - 保持文档更新
        - 实施配置管理
        - 自动化回归测试
        """
    })

    return documents


def create_sample_se_documents():
    """创建示例SE文档"""
    import os

    # 创建数据目录
    os.makedirs('data/se_docs', exist_ok=True)

    # 创建示例文档
    docs = load_se_documents()

    for i, doc in enumerate(docs):
        filename = f"data/se_docs/{doc['topic']}_{i}.txt"
        with open(filename, 'w', encoding='utf-8') as f:
            f.write(f"# {doc['title']}\n\n")
            f.write(doc['content'])

    print(f"Created {len(docs)} sample SE documents")


def validate_environment():
    """验证环境配置"""
    issues = []

    # 检查必要的环境变量
    required_vars = ['OPENAI_API_KEY', 'ANTHROPIC_API_KEY', 'COHERE_API_KEY']
    has_api_key = False

    for var in required_vars:
        if os.getenv(var):
            has_api_key = True
            break

    if not has_api_key:
        issues.append("缺少API密钥：请设置OPENAI_API_KEY、ANTHROPIC_API_KEY或COHERE_API_KEY之一")

    # 检查数据目录
    if not os.path.exists('data'):
        issues.append("缺少data目录，请创建数据目录")

    # 检查日志目录
    if not os.path.exists('logs'):
        os.makedirs('logs', exist_ok=True)

    return issues


if __name__ == "__main__":
    # 创建示例文档
    create_sample_se_documents()

    # 验证环境
    issues = validate_environment()
    if issues:
        print("环境问题：")
        for issue in issues:
            print(f"- {issue}")
    else:
        print("环境配置正常")
