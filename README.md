# 南大软件学院SE流程智能体

基于RAG技术的软件工程流程智能体，支持工具插件、长期记忆和多平台部署。

## 🚀 功能特性

### 核心功能
- **SE流程咨询**: 需求工程、软件设计、测试策略、敏捷开发等
- **智能问答**: 基于RAG技术的精准回答
- **代码分析**: 代码质量评估和改进建议
- **流程验证**: 验证软件工程流程的完整性

### 技术特性
- **混合检索**: 稠密检索 + 稀疏检索 + 重排过滤
- **多向量数据库**: 支持Milvus、Qdrant、Chroma、FAISS
- **嵌入模型**: OpenAI、Cohere等多模型支持
- **工具插件**: Web搜索、代码分析、文档阅读、计算器
- **长期记忆**: Redis + 向量存储的混合记忆系统
- **MCP集成**: Model Context Protocol支持

## 📋 系统架构

```
┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐
│   User Query    │───▶│  NJU SE Agent   │───▶│   Response      │
└─────────────────┘    └─────────────────┘    └─────────────────┘
                              │
                              ▼
                       ┌─────────────────┐
                       │   RAG System    │
                       │                 │
                       │ • Embedding     │
                       │ • Vector DB     │
                       │ • Hybrid Search │
                       │ • Re-ranking    │
                       └─────────────────┘
                              │
                              ▼
                       ┌─────────────────┐
                       │  Tool Plugins   │
                       │                 │
                       │ • Web Search    │
                       │ • Code Analysis │
                       │ • Calculator    │
                       │ • SE Validator  │
                       └─────────────────┘
                              │
                              ▼
                       ┌─────────────────┐
                       │  Memory System  │
                       │                 │
                       │ • Redis         │
                       │ • Vector Memory │
                       │ • Knowledge     │
                       └─────────────────┘
```

## 🛠️ 技术栈

### 核心依赖
- **LangChain**: LLM应用框架
- **FAISS/Chroma/Milvus**: 向量数据库
- **Redis**: 缓存和记忆存储
- **OpenAI/Cohere**: 嵌入和生成模型
- **Sentence Transformers**: 本地嵌入模型

### 平台支持
- **华为云 ModelArts**: 模型部署和服务
- **阿里云 DashScope**: AI应用托管
- **自定义部署**: Docker容器化

## 🚀 快速开始

### 环境准备

1. 克隆项目
```bash
git clone <repository-url>
cd nju-se-agent
```

2. 安装依赖
```bash
pip install -r requirements.txt
```

3. 配置环境变量
```bash
cp env_example.txt .env
# 编辑.env文件，配置API密钥
```

### 运行智能体

1. **交互模式** (推荐)
```bash
python main.py --mode interactive
```

2. **API模式**
```bash
python main.py --mode api --query "什么是软件需求工程？"
```

3. **测试模式**
```bash
python main.py --mode test
```

## 📚 RAG技术选型与实现

### 索引模式
- **稠密索引**: 使用OpenAI text-embedding-3-large进行语义嵌入
- **稀疏索引**: BM25算法进行关键词匹配
- **混合索引**: 结合稠密和稀疏检索，提高检索准确性

### 嵌入模型选择
| 模型 | 优势 | 适用场景 |
|------|------|----------|
| text-embedding-3-large | 高质量嵌入，语义理解强 | 复杂SE概念检索 |
| Cohere embed-multilingual-v2.0 | 多语言支持，重排效果好 | 跨语言SE文档 |
| 本地模型 | 无API依赖，成本低 | 离线环境 |

### 检索策略
1. **多路召回**: 稠密检索 + 稀疏检索并行执行
2. **重排优化**: 使用Cohere进行结果重排序
3. **过滤机制**: 相似度阈值过滤，低质量结果剔除
4. **多样性保证**: 避免结果过度集中

### 重排与过滤策略
- **重排模型**: Cohere rerank-multilingual-v2.0
- **过滤规则**:
  - 相似度阈值: 0.7
  - 多样性过滤: 去除重复内容
  - 时空过滤: 考虑内容时效性

## 🔧 工具插件系统

### 内置工具
- **web_search**: Google搜索最新SE信息
- **code_analysis**: 代码质量分析和建议
- **document_reader**: PDF/文本文档解析
- **calculator**: 数学计算和度量计算
- **se_validator**: SE流程完整性验证

### MCP服务器集成
- **filesystem**: 文件系统操作
- **github**: 代码仓库管理
- **database**: 数据库查询

## 🧠 长期记忆系统

### 记忆架构
- **Redis**: 结构化对话历史存储
- **Vector Memory**: 语义相似性搜索
- **Knowledge Base**: 领域知识积累

### 记忆管理
- **对话历史**: 保留30天，会话级记忆
- **知识学习**: 从交互中自动学习新知识
- **上下文感知**: 基于用户历史调整回答

## 🌐 平台部署

### 华为云部署
```bash
python main.py --mode deploy --platform huawei
```

### 阿里云部署
```bash
python main.py --mode deploy --platform alibaba
```

### DSL文件
部署时自动生成平台特定的DSL配置文件：
- `deployment/huawei_dsl.yaml`
- `deployment/alibaba_dsl.yaml`

## 📊 应用发布信息

### 智能体信息
- **名称**: NJU SE Process Agent
- **版本**: 1.0.0
- **描述**: 南大软件学院软件工程流程智能体
- **能力**: SE咨询、代码分析、流程验证、工具集成

### 平台部署状态
- **华为云 ModelArts**: ✅ 已支持
- **阿里云 DashScope**: ✅ 已支持
- **自定义服务**: ✅ Docker支持

### API接口
```python
from nju_se_agent import NJUSEAgent

agent = NJUSEAgent()
result = agent.process_query("查询内容", "用户ID")
```

## 📈 性能优化

### RAG优化策略
1. **索引优化**: 分层索引，预过滤机制
2. **缓存策略**: 查询结果缓存，嵌入缓存
3. **异步处理**: 工具调用异步化
4. **资源管理**: 连接池，内存优化

### 监控指标
- 查询响应时间
- 检索准确率
- 工具调用成功率
- 记忆系统健康度

## 🔍 测试与验证

### 单元测试
```bash
pytest tests/
```

### 集成测试
```bash
python main.py --mode test
```

### 性能测试
- 并发查询测试
- 内存使用监控
- 响应时间统计

## 🤝 贡献指南

1. Fork 项目
2. 创建特性分支 (`git checkout -b feature/AmazingFeature`)
3. 提交更改 (`git commit -m 'Add some AmazingFeature'`)
4. 推送到分支 (`git push origin feature/AmazingFeature`)
5. 创建 Pull Request

## 📝 许可证

本项目采用 MIT 许可证 - 查看 [LICENSE](LICENSE) 文件了解详情。

## 📞 联系方式

- 项目维护者: NJU SE Team
- 邮箱: se-agent@nju.edu.cn

---

**南京大学软件学院 - 软件工程流程智能体项目**
