"""
Long-term Memory System for NJU SE Process Agent

Features:
- Redis-based persistent memory
- Conversation history management
- Knowledge accumulation
- Context-aware memory retrieval
"""

import json
import logging
from typing import List, Dict, Any, Optional
from datetime import datetime, timedelta
from dataclasses import dataclass, asdict
import redis
import chromadb
from chromadb.config import Settings

from config import settings, RAG_CONFIG
from utils import setup_logging

logger = setup_logging()


@dataclass
class ConversationEntry:
    """对话条目"""
    id: str
    user_query: str
    agent_response: str
    timestamp: datetime
    context: Dict[str, Any]
    tools_used: List[str]
    feedback_score: Optional[float] = None


@dataclass
class KnowledgeEntry:
    """知识条目"""
    id: str
    topic: str
    content: str
    source: str
    confidence: float
    timestamp: datetime
    tags: List[str]


class RedisMemory:
    """基于Redis的记忆系统"""

    def __init__(self):
        self.client = redis.Redis(
            host=settings.redis_host,
            port=settings.redis_port,
            password=settings.redis_password,
            decode_responses=True
        )
        self.memory_config = RAG_CONFIG['memory']

    def store_conversation(self, entry: ConversationEntry):
        """存储对话"""
        try:
            key = f"conversation:{entry.id}"
            data = asdict(entry)
            data['timestamp'] = entry.timestamp.isoformat()

            self.client.setex(
                key,
                timedelta(days=self.memory_config['ttl_days']),
                json.dumps(data)
            )

            # 维护对话索引
            self._update_conversation_index(entry)

        except Exception as e:
            logger.error(f"Failed to store conversation: {e}")

    def retrieve_conversations(self, user_id: str, limit: int = 10) -> List[ConversationEntry]:
        """检索用户对话历史"""
        try:
            index_key = f"user_conversations:{user_id}"
            conversation_ids = self.client.lrange(index_key, 0, limit - 1)

            conversations = []
            for conv_id in conversation_ids:
                key = f"conversation:{conv_id}"
                data = self.client.get(key)
                if data:
                    conv_data = json.loads(data)
                    conv_data['timestamp'] = datetime.fromisoformat(conv_data['timestamp'])
                    conversations.append(ConversationEntry(**conv_data))

            return conversations

        except Exception as e:
            logger.error(f"Failed to retrieve conversations: {e}")
            return []

    def _update_conversation_index(self, entry: ConversationEntry):
        """更新对话索引"""
        user_id = entry.context.get('user_id', 'default')
        index_key = f"user_conversations:{user_id}"

        # 添加到用户对话列表开头
        self.client.lpush(index_key, entry.id)

        # 限制列表长度
        self.client.ltrim(index_key, 0, self.memory_config['max_conversations'] - 1)

    def store_knowledge(self, entry: KnowledgeEntry):
        """存储知识"""
        try:
            key = f"knowledge:{entry.id}"
            data = asdict(entry)
            data['timestamp'] = entry.timestamp.isoformat()

            self.client.setex(
                key,
                timedelta(days=self.memory_config['ttl_days']),
                json.dumps(data)
            )

            # 按主题索引
            self._update_knowledge_index(entry)

        except Exception as e:
            logger.error(f"Failed to store knowledge: {e}")

    def retrieve_knowledge(self, topic: str, limit: int = 5) -> List[KnowledgeEntry]:
        """检索知识"""
        try:
            index_key = f"topic_knowledge:{topic}"
            knowledge_ids = self.client.lrange(index_key, 0, limit - 1)

            knowledge = []
            for know_id in knowledge_ids:
                key = f"knowledge:{know_id}"
                data = self.client.get(key)
                if data:
                    know_data = json.loads(data)
                    know_data['timestamp'] = datetime.fromisoformat(know_data['timestamp'])
                    knowledge.append(KnowledgeEntry(**know_data))

            return knowledge

        except Exception as e:
            logger.error(f"Failed to retrieve knowledge: {e}")
            return []

    def _update_knowledge_index(self, entry: KnowledgeEntry):
        """更新知识索引"""
        topic_key = f"topic_knowledge:{entry.topic}"
        self.client.lpush(topic_key, entry.id)
        self.client.ltrim(topic_key, 0, 49)  # 限制每个主题50条知识

    def search_similar_conversations(self, query: str, limit: int = 5) -> List[ConversationEntry]:
        """搜索相似对话"""
        # 简单的关键词搜索，实际可以使用向量搜索
        try:
            # 获取所有对话ID（简化实现）
            all_keys = self.client.keys("conversation:*")
            similar_convs = []

            for key in all_keys[:50]:  # 限制搜索范围
                data = self.client.get(key)
                if data:
                    conv_data = json.loads(data)
                    if query.lower() in conv_data['user_query'].lower():
                        conv_data['timestamp'] = datetime.fromisoformat(conv_data['timestamp'])
                        similar_convs.append(ConversationEntry(**conv_data))

                        if len(similar_convs) >= limit:
                            break

            return similar_convs

        except Exception as e:
            logger.error(f"Failed to search conversations: {e}")
            return []


class VectorMemory:
    """基于向量的记忆系统"""

    def __init__(self):
        self.client = chromadb.PersistentClient(
            path="./data/vector_memory",
            settings=Settings(anonymized_telemetry=False)
        )
        self.conversation_collection = None
        self.knowledge_collection = None
        self.embedding_manager = None  # 将由RAG系统提供

    def set_embedding_manager(self, embedding_manager):
        """设置嵌入管理器"""
        self.embedding_manager = embedding_manager
        self._init_collections()

    def _init_collections(self):
        """初始化集合"""
        try:
            self.conversation_collection = self.client.get_or_create_collection(
                name="conversations",
                metadata={"description": "User conversation history"}
            )
            self.knowledge_collection = self.client.get_or_create_collection(
                name="knowledge",
                metadata={"description": "Accumulated knowledge"}
            )
        except Exception as e:
            logger.error(f"Failed to init vector memory collections: {e}")

    def store_conversation_vector(self, entry: ConversationEntry):
        """存储对话向量"""
        if not self.conversation_collection or not self.embedding_manager:
            return

        try:
            # 创建对话的文本表示
            text = f"用户: {entry.user_query}\n助手: {entry.agent_response}"

            # 生成嵌入
            embedding = self.embedding_manager.embed_query(text)

            # 存储
            self.conversation_collection.add(
                embeddings=[embedding],
                documents=[text],
                metadatas=[{
                    "id": entry.id,
                    "timestamp": entry.timestamp.isoformat(),
                    "user_query": entry.user_query,
                    "tools_used": json.dumps(entry.tools_used)
                }],
                ids=[entry.id]
            )

        except Exception as e:
            logger.error(f"Failed to store conversation vector: {e}")

    def search_similar_conversations_vector(self, query: str, limit: int = 5) -> List[Dict[str, Any]]:
        """向量搜索相似对话"""
        if not self.conversation_collection or not self.embedding_manager:
            return []

        try:
            query_embedding = self.embedding_manager.embed_query(query)

            results = self.conversation_collection.query(
                query_embeddings=[query_embedding],
                n_results=limit,
                include=['documents', 'metadatas', 'distances']
            )

            similar_convs = []
            for i, doc in enumerate(results['documents'][0]):
                metadata = results['metadatas'][0][i]
                similar_convs.append({
                    "content": doc,
                    "metadata": metadata,
                    "similarity": 1 - results['distances'][0][i]  # 转换为相似度
                })

            return similar_convs

        except Exception as e:
            logger.error(f"Failed to search conversation vectors: {e}")
            return []

    def store_knowledge_vector(self, entry: KnowledgeEntry):
        """存储知识向量"""
        if not self.knowledge_collection or not self.embedding_manager:
            return

        try:
            embedding = self.embedding_manager.embed_query(entry.content)

            self.knowledge_collection.add(
                embeddings=[embedding],
                documents=[entry.content],
                metadatas=[{
                    "id": entry.id,
                    "topic": entry.topic,
                    "source": entry.source,
                    "confidence": entry.confidence,
                    "timestamp": entry.timestamp.isoformat(),
                    "tags": json.dumps(entry.tags)
                }],
                ids=[entry.id]
            )

        except Exception as e:
            logger.error(f"Failed to store knowledge vector: {e}")

    def search_knowledge_vector(self, query: str, limit: int = 5) -> List[Dict[str, Any]]:
        """向量搜索知识"""
        if not self.knowledge_collection or not self.embedding_manager:
            return []

        try:
            query_embedding = self.embedding_manager.embed_query(query)

            results = self.knowledge_collection.query(
                query_embeddings=[query_embedding],
                n_results=limit,
                include=['documents', 'metadatas', 'distances']
            )

            knowledge_results = []
            for i, doc in enumerate(results['documents'][0]):
                metadata = results['metadatas'][0][i]
                knowledge_results.append({
                    "content": doc,
                    "metadata": metadata,
                    "similarity": 1 - results['distances'][0][i]
                })

            return knowledge_results

        except Exception as e:
            logger.error(f"Failed to search knowledge vectors: {e}")
            return []


class MemoryManager:
    """记忆管理器"""

    def __init__(self):
        self.redis_memory = RedisMemory()
        self.vector_memory = VectorMemory()
        self.memory_type = RAG_CONFIG['memory']['type']

    def set_embedding_manager(self, embedding_manager):
        """设置嵌入管理器"""
        self.vector_memory.set_embedding_manager(embedding_manager)

    def store_conversation(self, user_query: str, agent_response: str,
                          context: Dict[str, Any], tools_used: List[str]) -> str:
        """存储对话"""
        entry_id = f"conv_{datetime.now().strftime('%Y%m%d_%H%M%S')}_{hash(user_query) % 10000}"

        entry = ConversationEntry(
            id=entry_id,
            user_query=user_query,
            agent_response=agent_response,
            timestamp=datetime.now(),
            context=context,
            tools_used=tools_used
        )

        # 存储到Redis
        if self.memory_type in ['redis', 'hybrid']:
            self.redis_memory.store_conversation(entry)

        # 存储向量（如果启用）
        if self.memory_type in ['chroma', 'hybrid']:
            self.vector_memory.store_conversation_vector(entry)

        logger.info(f"Stored conversation: {entry_id}")
        return entry_id

    def retrieve_conversation_history(self, user_id: str, limit: int = 10) -> List[ConversationEntry]:
        """检索对话历史"""
        if self.memory_type in ['redis', 'hybrid']:
            return self.redis_memory.retrieve_conversations(user_id, limit)
        return []

    def search_similar_conversations(self, query: str, limit: int = 5) -> List[Dict[str, Any]]:
        """搜索相似对话"""
        if self.memory_type == 'chroma':
            return self.vector_memory.search_similar_conversations_vector(query, limit)
        elif self.memory_type == 'redis':
            conversations = self.redis_memory.search_similar_conversations(query, limit)
            return [{"content": f"用户: {c.user_query}\n助手: {c.agent_response}",
                    "metadata": {"id": c.id, "timestamp": c.timestamp.isoformat()},
                    "similarity": 0.8} for c in conversations]
        elif self.memory_type == 'hybrid':
            # 合并结果
            redis_results = self.redis_memory.search_similar_conversations(query, limit//2)
            vector_results = self.vector_memory.search_similar_conversations_vector(query, limit//2)

            combined = []
            for conv in redis_results:
                combined.append({
                    "content": f"用户: {conv.user_query}\n助手: {conv.agent_response}",
                    "metadata": {"id": conv.id, "timestamp": conv.timestamp.isoformat()},
                    "similarity": 0.8
                })

            combined.extend(vector_results)
            return combined[:limit]

        return []

    def store_knowledge(self, topic: str, content: str, source: str,
                        confidence: float, tags: List[str]) -> str:
        """存储知识"""
        entry_id = f"know_{datetime.now().strftime('%Y%m%d_%H%M%S')}_{hash(content) % 10000}"

        entry = KnowledgeEntry(
            id=entry_id,
            topic=topic,
            content=content,
            source=source,
            confidence=confidence,
            timestamp=datetime.now(),
            tags=tags
        )

        # 存储到Redis
        if self.memory_type in ['redis', 'hybrid']:
            self.redis_memory.store_knowledge(entry)

        # 存储向量
        if self.memory_type in ['chroma', 'hybrid']:
            self.vector_memory.store_knowledge_vector(entry)

        logger.info(f"Stored knowledge: {entry_id}")
        return entry_id

    def retrieve_knowledge(self, topic: str, limit: int = 5) -> List[KnowledgeEntry]:
        """检索知识"""
        if self.memory_type in ['redis', 'hybrid']:
            return self.redis_memory.retrieve_knowledge(topic, limit)
        return []

    def search_knowledge(self, query: str, limit: int = 5) -> List[Dict[str, Any]]:
        """搜索知识"""
        if self.memory_type == 'chroma':
            return self.vector_memory.search_knowledge_vector(query, limit)
        elif self.memory_type == 'redis':
            # 简单的关键词匹配
            all_topics = ["requirements", "design", "testing", "agile", "uml"]
            results = []
            for topic in all_topics:
                knowledge = self.redis_memory.retrieve_knowledge(topic, limit//len(all_topics))
                for k in knowledge:
                    if query.lower() in k.content.lower():
                        results.append({
                            "content": k.content,
                            "metadata": {"topic": k.topic, "source": k.source},
                            "similarity": 0.7
                        })
            return results[:limit]
        elif self.memory_type == 'hybrid':
            # 合并搜索结果
            vector_results = self.vector_memory.search_knowledge_vector(query, limit//2)
            redis_results = self.search_knowledge(query, limit//2)  # 递归调用简化版本
            return (vector_results + redis_results)[:limit]

        return []

    def get_memory_stats(self) -> Dict[str, Any]:
        """获取记忆统计信息"""
        stats = {
            "memory_type": self.memory_type,
            "redis_connected": False,
            "vector_memory_initialized": self.vector_memory.conversation_collection is not None
        }

        # 检查Redis连接
        try:
            self.redis_memory.client.ping()
            stats["redis_connected"] = True
        except:
            pass

        # 获取对话数量
        try:
            if stats["redis_connected"]:
                conv_keys = self.redis_memory.client.keys("conversation:*")
                stats["conversation_count"] = len(conv_keys)
        except:
            stats["conversation_count"] = 0

        return stats
