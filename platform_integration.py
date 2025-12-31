"""
Platform Integration for NJU SE Agent

Supports deployment on Huawei Cloud, Alibaba Cloud, and other platforms
"""

import json
import logging
from typing import Dict, Any, Optional
import requests
from abc import ABC, abstractmethod

from config import settings
from utils import setup_logging

logger = setup_logging()


class PlatformAdapter(ABC):
    """平台适配器基类"""

    @abstractmethod
    def deploy_agent(self, agent_config: Dict[str, Any]) -> str:
        """部署智能体"""
        pass

    @abstractmethod
    def update_agent(self, agent_id: str, config: Dict[str, Any]) -> bool:
        """更新智能体"""
        pass

    @abstractmethod
    def get_agent_status(self, agent_id: str) -> Dict[str, Any]:
        """获取智能体状态"""
        pass

    @abstractmethod
    def delete_agent(self, agent_id: str) -> bool:
        """删除智能体"""
        pass


class HuaweiCloudAdapter(PlatformAdapter):
    """华为云平台适配器"""

    def __init__(self):
        self.base_url = "https://modelarts.cn-north-4.myhuaweicloud.com"
        self.headers = {
            "Content-Type": "application/json",
            "X-Auth-Token": self._get_token()
        }

    def _get_token(self) -> str:
        """获取华为云认证令牌"""
        try:
            auth_url = "https://iam.cn-north-4.myhuaweicloud.com/v3/auth/tokens"
            auth_data = {
                "auth": {
                    "identity": {
                        "methods": ["password"],
                        "password": {
                            "user": {
                                "name": settings.huawei_access_key,
                                "password": settings.huawei_secret_key,
                                "domain": {
                                    "name": settings.huawei_access_key
                                }
                            }
                        }
                    },
                    "scope": {
                        "project": {
                            "name": "cn-north-4"
                        }
                    }
                }
            }

            response = requests.post(auth_url, json=auth_data, headers={"Content-Type": "application/json"})
            if response.status_code == 201:
                return response.headers.get("X-Subject-Token", "")
            else:
                logger.error(f"Huawei auth failed: {response.text}")
                return ""
        except Exception as e:
            logger.error(f"Huawei authentication error: {e}")
            return ""

    def deploy_agent(self, agent_config: Dict[str, Any]) -> str:
        """在华为云部署智能体"""
        try:
            # 创建模型
            model_data = {
                "name": agent_config.get("name", "nju-se-agent"),
                "description": agent_config.get("description", "NJU Software Engineering Process Agent"),
                "model_type": "Custom",
                "model_version": "1.0.0",
                "runtime": "python3.8",
                "dependencies": agent_config.get("dependencies", [])
            }

            response = requests.post(
                f"{self.base_url}/v1/{settings.huawei_access_key}/models",
                json=model_data,
                headers=self.headers
            )

            if response.status_code == 200:
                model_info = response.json()
                model_id = model_info.get("model_id")

                # 创建服务
                service_data = {
                    "model_id": model_id,
                    "service_name": f"{model_info['name']}-service",
                    "config": agent_config.get("service_config", {})
                }

                service_response = requests.post(
                    f"{self.base_url}/v1/{settings.huawei_access_key}/services",
                    json=service_data,
                    headers=self.headers
                )

                if service_response.status_code == 200:
                    service_info = service_response.json()
                    logger.info(f"Agent deployed on Huawei Cloud: {service_info.get('service_id')}")
                    return service_info.get("service_id", "")

            logger.error(f"Huawei deployment failed: {response.text}")
            return ""

        except Exception as e:
            logger.error(f"Huawei deployment error: {e}")
            return ""

    def update_agent(self, agent_id: str, config: Dict[str, Any]) -> bool:
        """更新华为云智能体"""
        try:
            response = requests.put(
                f"{self.base_url}/v1/{settings.huawei_access_key}/services/{agent_id}",
                json=config,
                headers=self.headers
            )
            return response.status_code == 200
        except Exception as e:
            logger.error(f"Huawei update error: {e}")
            return False

    def get_agent_status(self, agent_id: str) -> Dict[str, Any]:
        """获取华为云智能体状态"""
        try:
            response = requests.get(
                f"{self.base_url}/v1/{settings.huawei_access_key}/services/{agent_id}",
                headers=self.headers
            )
            if response.status_code == 200:
                return response.json()
            return {"status": "unknown", "error": response.text}
        except Exception as e:
            return {"status": "error", "message": str(e)}

    def delete_agent(self, agent_id: str) -> bool:
        """删除华为云智能体"""
        try:
            response = requests.delete(
                f"{self.base_url}/v1/{settings.huawei_access_key}/services/{agent_id}",
                headers=self.headers
            )
            return response.status_code == 204
        except Exception as e:
            logger.error(f"Huawei delete error: {e}")
            return False


class AlibabaCloudAdapter(PlatformAdapter):
    """阿里云平台适配器"""

    def __init__(self):
        self.base_url = "https://dashscope.aliyuncs.com"
        self.headers = {
            "Authorization": f"Bearer {settings.alibaba_access_key_secret}",
            "Content-Type": "application/json"
        }

    def deploy_agent(self, agent_config: Dict[str, Any]) -> str:
        """在阿里云部署智能体"""
        try:
            # 使用DashScope创建应用
            app_data = {
                "name": agent_config.get("name", "nju-se-agent"),
                "description": agent_config.get("description", "NJU Software Engineering Process Agent"),
                "model": "qwen-turbo",  # 或其他支持的模型
                "parameters": {
                    "temperature": 0.3,
                    "max_tokens": 2000
                },
                "prompt_template": agent_config.get("prompt_template", ""),
                "tools": agent_config.get("tools", [])
            }

            response = requests.post(
                f"{self.base_url}/api/v1/apps",
                json=app_data,
                headers=self.headers
            )

            if response.status_code == 200:
                app_info = response.json()
                app_id = app_info.get("app_id")
                logger.info(f"Agent deployed on Alibaba Cloud: {app_id}")
                return app_id

            logger.error(f"Alibaba deployment failed: {response.text}")
            return ""

        except Exception as e:
            logger.error(f"Alibaba deployment error: {e}")
            return ""

    def update_agent(self, agent_id: str, config: Dict[str, Any]) -> bool:
        """更新阿里云智能体"""
        try:
            response = requests.put(
                f"{self.base_url}/api/v1/apps/{agent_id}",
                json=config,
                headers=self.headers
            )
            return response.status_code == 200
        except Exception as e:
            logger.error(f"Alibaba update error: {e}")
            return False

    def get_agent_status(self, agent_id: str) -> Dict[str, Any]:
        """获取阿里云智能体状态"""
        try:
            response = requests.get(
                f"{self.base_url}/api/v1/apps/{agent_id}",
                headers=self.headers
            )
            if response.status_code == 200:
                return response.json()
            return {"status": "unknown", "error": response.text}
        except Exception as e:
            return {"status": "error", "message": str(e)}

    def delete_agent(self, agent_id: str) -> bool:
        """删除阿里云智能体"""
        try:
            response = requests.delete(
                f"{self.base_url}/api/v1/apps/{agent_id}",
                headers=self.headers
            )
            return response.status_code == 204
        except Exception as e:
            logger.error(f"Alibaba delete error: {e}")
            return False


class PlatformManager:
    """平台管理器"""

    def __init__(self):
        self.adapters = {
            "huawei": HuaweiCloudAdapter(),
            "alibaba": AlibabaCloudAdapter()
        }

    def deploy_to_platform(self, platform: str, agent_config: Dict[str, Any]) -> Dict[str, Any]:
        """部署到指定平台"""
        if platform not in self.adapters:
            return {
                "success": False,
                "error": f"不支持的平台: {platform}",
                "supported_platforms": list(self.adapters.keys())
            }

        try:
            adapter = self.adapters[platform]
            agent_id = adapter.deploy_agent(agent_config)

            if agent_id:
                return {
                    "success": True,
                    "platform": platform,
                    "agent_id": agent_id,
                    "status": "deployed"
                }
            else:
                return {
                    "success": False,
                    "platform": platform,
                    "error": "部署失败"
                }

        except Exception as e:
            logger.error(f"Platform deployment error: {e}")
            return {
                "success": False,
                "platform": platform,
                "error": str(e)
            }

    def get_deployment_config(self, agent_name: str = "nju-se-agent") -> Dict[str, Any]:
        """获取部署配置"""
        return {
            "name": agent_name,
            "description": "南大软件学院软件工程流程智能体，集成RAG、工具插件和长期记忆",
            "version": "1.0.0",
            "capabilities": [
                "软件工程流程咨询",
                "代码质量分析",
                "需求工程指导",
                "测试策略建议",
                "敏捷开发实践",
                "UML建模帮助"
            ],
            "tools": [
                "web_search",
                "code_analysis",
                "document_reader",
                "calculator",
                "se_validator"
            ],
            "memory": {
                "type": "hybrid",
                "ttl_days": 30
            },
            "rag_config": {
                "embedding_model": "text-embedding-3-large",
                "vector_db": "milvus",
                "reranking": True,
                "top_k": 10
            },
            "dependencies": [
                "langchain",
                "faiss-cpu",
                "chromadb",
                "pymilvus",
                "sentence-transformers",
                "redis"
            ],
            "prompt_template": """
            你是一个专业的软件工程智能体。
            请基于提供的上下文和工具回答用户的问题。
            保持回答的专业性和准确性。
            """,
            "service_config": {
                "replicas": 1,
                "cpu": "500m",
                "memory": "1Gi",
                "auto_scaling": {
                    "min_replicas": 1,
                    "max_replicas": 3,
                    "target_cpu_utilization": 70
                }
            }
        }

    def create_deployment_dsl(self, platform: str, agent_config: Dict[str, Any]) -> str:
        """创建部署DSL文件"""
        if platform == "huawei":
            return self._create_huawei_dsl(agent_config)
        elif platform == "alibaba":
            return self._create_alibaba_dsl(agent_config)
        else:
            return f"# 不支持的平台: {platform}"

    def _create_huawei_dsl(self, config: Dict[str, Any]) -> str:
        """创建华为云DSL"""
        dsl = f"""
# Huawei Cloud ModelArts Deployment DSL
apiVersion: modelarts/v1
kind: AIModel
metadata:
  name: {config['name']}
  description: {config['description']}
spec:
  model:
    framework: Python
    version: {config['version']}
    runtime: python3.8
  service:
    replicas: {config['service_config']['replicas']}
    resources:
      requests:
        cpu: {config['service_config']['cpu']}
        memory: {config['service_config']['memory']}
    autoscaling:
      minReplicas: {config['service_config']['auto_scaling']['min_replicas']}
      maxReplicas: {config['service_config']['auto_scaling']['max_replicas']}
      targetCPUUtilizationPercentage: {config['service_config']['auto_scaling']['target_cpu_utilization']}
  config:
    prompt_template: |
{config['prompt_template']}
    tools: {json.dumps(config['tools'], indent=2)}
    rag_config: {json.dumps(config['rag_config'], indent=2)}
"""
        return dsl

    def _create_alibaba_dsl(self, config: Dict[str, Any]) -> str:
        """创建阿里云DSL"""
        dsl = f"""
# Alibaba Cloud DashScope Deployment DSL
apiVersion: dashscope/v1
kind: AIApplication
metadata:
  name: {config['name']}
  description: {config['description']}
  version: {config['version']}
spec:
  model: qwen-turbo
  parameters:
    temperature: 0.3
    max_tokens: 2000
  prompt_template: |
{config['prompt_template']}
  tools: {json.dumps(config['tools'], indent=2)}
  capabilities: {json.dumps(config['capabilities'], indent=2)}
  config:
    memory:
      type: hybrid
      ttl_days: 30
    rag_config: {json.dumps(config['rag_config'], indent=2)}
"""
        return dsl


def create_deployment_package():
    """创建部署包"""
    import zipfile
    import os

    # 创建部署目录
    os.makedirs('deployment', exist_ok=True)

    # 要包含的文件
    files_to_include = [
        'nju_se_agent.py',
        'rag_system.py',
        'tools_plugins.py',
        'memory_system.py',
        'config.py',
        'utils.py',
        'requirements.txt'
    ]

    # 创建ZIP包
    with zipfile.ZipFile('deployment/nju-se-agent-package.zip', 'w') as zipf:
        for file in files_to_include:
            if os.path.exists(file):
                zipf.write(file)

        # 添加README
        readme_content = """
# NJU SE Agent Deployment Package

## 部署说明

1. 解压此包到目标目录
2. 安装依赖：pip install -r requirements.txt
3. 配置环境变量（见env_example.txt）
4. 运行智能体：python nju_se_agent.py

## 平台部署

- 华为云：使用 platform_integration.py 中的 HuaweiCloudAdapter
- 阿里云：使用 platform_integration.py 中的 AlibabaCloudAdapter

## 功能特性

- RAG技术集成
- 混合检索和重排
- 工具插件系统
- 长期记忆管理
- MCP协议支持
"""
        zipf.writestr('README.md', readme_content)

    print("Deployment package created: deployment/nju-se-agent-package.zip")
    return 'deployment/nju-se-agent-package.zip'


if __name__ == "__main__":
    # 创建部署包
    create_deployment_package()

    # 测试平台管理器
    manager = PlatformManager()
    config = manager.get_deployment_config()

    print("华为云DSL:")
    print(manager.create_deployment_dsl("huawei", config))

    print("\n阿里云DSL:")
    print(manager.create_deployment_dsl("alibaba", config))
