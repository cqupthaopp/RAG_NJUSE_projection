"""
RAG System for NJU SE Process Agent

Features:
- Hybrid indexing (dense + sparse)
- Multiple vector databases support
- Advanced retrieval with reranking
- Memory integration
- Tool plugins
"""

import logging
from typing import List, Dict, Any, Optional, Tuple
from dataclasses import dataclass
from abc import ABC, abstractmethod

import numpy as np
from langchain.text_splitter import RecursiveCharacterTextSplitter
from langchain.embeddings import OpenAIEmbeddings, CohereEmbeddings
from langchain.vectorstores import FAISS, Chroma, Milvus, Qdrant
from langchain.retrievers import BM25Retriever
from langchain.schema import Document
from langchain.chains import RetrievalQA
from langchain.llms import OpenAI, Anthropic, Cohere
from langchain.memory import ConversationBufferWindowMemory

from config import settings, RAG_CONFIG
from utils import setup_logging

logger = setup_logging()


@dataclass
class RetrievalResult:
    """检索结果数据类"""
    content: str
    score: float
    metadata: Dict[str, Any]
    source: str


class EmbeddingManager:
    """嵌入模型管理器"""

    def __init__(self):
        self.models = {}
        self._init_models()

    def _init_models(self):
        """初始化嵌入模型"""
        # OpenAI Embeddings
        if settings.openai_api_key:
            self.models['openai'] = OpenAIEmbeddings(
                model=RAG_CONFIG['indexing']['dense_model'],
                openai_api_key=settings.openai_api_key
            )

        # Cohere Embeddings
        if settings.cohere_api_key:
            self.models['cohere'] = CohereEmbeddings(
                model="embed-multilingual-v2.0",
                cohere_api_key=settings.cohere_api_key
            )

    def get_embeddings(self, model_name: str = 'openai'):
        """获取指定的嵌入模型"""
        return self.models.get(model_name, self.models.get('openai'))

    def embed_texts(self, texts: List[str], model_name: str = 'openai') -> List[List[float]]:
        """文本嵌入"""
        model = self.get_embeddings(model_name)
        return model.embed_documents(texts)

    def embed_query(self, query: str, model_name: str = 'openai') -> List[float]:
        """查询嵌入"""
        model = self.get_embeddings(model_name)
        return model.embed_query(query)


class VectorStoreManager:
    """向量数据库管理器"""

    def __init__(self):
        self.stores = {}
        self.embedding_manager = EmbeddingManager()

    def create_store(self, store_type: str, collection_name: str):
        """创建向量存储"""
        embeddings = self.embedding_manager.get_embeddings()

        if store_type == 'faiss':
            self.stores[collection_name] = FAISS.from_texts(
                texts=[], embedding=embeddings
            )
        elif store_type == 'chroma':
            self.stores[collection_name] = Chroma(
                collection_name=collection_name,
                embedding_function=embeddings
            )
        elif store_type == 'milvus':
            self.stores[collection_name] = Milvus(
                embedding_function=embeddings,
                collection_name=collection_name,
                connection_args={
                    "host": settings.milvus_host,
                    "port": settings.milvus_port
                }
            )
        elif store_type == 'qdrant':
            self.stores[collection_name] = Qdrant.from_texts(
                texts=[],
                embedding=embeddings,
                url=settings.qdrant_url,
                collection_name=collection_name
            )

    def get_store(self, collection_name: str):
        """获取向量存储"""
        return self.stores.get(collection_name)

    def add_documents(self, collection_name: str, documents: List[Document]):
        """添加文档到向量存储"""
        store = self.get_store(collection_name)
        if store:
            store.add_documents(documents)

    def similarity_search(self, collection_name: str, query: str, k: int = 5) -> List[Document]:
        """相似度搜索"""
        store = self.get_store(collection_name)
        if store:
            return store.similarity_search(query, k=k)
        return []


class HybridRetriever:
    """混合检索器"""

    def __init__(self, vector_store_manager: VectorStoreManager):
        self.vector_store_manager = vector_store_manager
        self.sparse_retriever = None
        self.dense_weight = 0.7
        self.sparse_weight = 0.3

    def setup_sparse_retriever(self, documents: List[Document]):
        """设置稀疏检索器 (BM25)"""
        self.sparse_retriever = BM25Retriever.from_documents(documents)

    def retrieve(self, query: str, k: int = 10) -> List[RetrievalResult]:
        """混合检索"""
        results = []

        # 稠密检索
        dense_docs = self.vector_store_manager.similarity_search(
            "se_knowledge", query, k=k
        )

        for doc in dense_docs:
            results.append(RetrievalResult(
                content=doc.page_content,
                score=0.8,  # 简化评分
                metadata=doc.metadata,
                source="dense"
            ))

        # 稀疏检索
        if self.sparse_retriever:
            sparse_docs = self.sparse_retriever.get_relevant_documents(query)
            for doc in sparse_docs[:k]:
                results.append(RetrievalResult(
                    content=doc.page_content,
                    score=0.6,  # 简化评分
                    metadata=doc.metadata,
                    source="sparse"
                ))

        # 合并和重排序
        return self._merge_and_rerank(results, query)

    def _merge_and_rerank(self, results: List[RetrievalResult], query: str) -> List[RetrievalResult]:
        """合并和重排序结果"""
        # 简单的去重和重排序逻辑
        seen_contents = set()
        unique_results = []

        for result in results:
            if result.content not in seen_contents:
                seen_contents.add(result.content)
                unique_results.append(result)

        # 按分数排序
        unique_results.sort(key=lambda x: x.score, reverse=True)
        return unique_results[:RAG_CONFIG['retrieval']['top_k']]


class Reranker:
    """重排器"""

    def __init__(self):
        self.model = None
        self._init_reranker()

    def _init_reranker(self):
        """初始化重排模型"""
        if settings.cohere_api_key:
            from cohere import Client
            self.model = Client(api_key=settings.cohere_api_key)

    def rerank(self, query: str, documents: List[RetrievalResult]) -> List[RetrievalResult]:
        """重排文档"""
        if not self.model or not RAG_CONFIG['retrieval']['reranking']:
            return documents

        try:
            # 使用Cohere进行重排
            docs_text = [doc.content for doc in documents]
            response = self.model.rerank(
                model='rerank-multilingual-v2.0',
                query=query,
                documents=docs_text,
                top_n=len(documents)
            )

            # 重新排序结果
            reranked_results = []
            for result in response.results:
                original_doc = documents[result.index]
                reranked_results.append(RetrievalResult(
                    content=original_doc.content,
                    score=result.relevance_score,
                    metadata=original_doc.metadata,
                    source=original_doc.source
                ))

            return reranked_results

        except Exception as e:
            logger.error(f"Reranking failed: {e}")
            return documents


class FilterManager:
    """过滤管理器"""

    def __init__(self):
        self.filters = RAG_CONFIG['retrieval']['filtering']

    def apply_filters(self, results: List[RetrievalResult]) -> List[RetrievalResult]:
        """应用过滤策略"""
        filtered_results = []

        for result in results:
            # 分数阈值过滤
            if result.score < self.filters['score_threshold']:
                continue

            # 其他过滤逻辑可以在这里添加
            filtered_results.append(result)

        return filtered_results


class RAGSystem:
    """完整的RAG系统"""

    def __init__(self):
        self.embedding_manager = EmbeddingManager()
        self.vector_store_manager = VectorStoreManager()
        self.hybrid_retriever = HybridRetriever(self.vector_store_manager)
        self.reranker = Reranker()
        self.filter_manager = FilterManager()
        self.memory = ConversationBufferWindowMemory(k=10)

        # 初始化向量存储
        self._init_vector_stores()

    def _init_vector_stores(self):
        """初始化向量存储"""
        self.vector_store_manager.create_store(
            settings.vector_db, "se_knowledge"
        )

    def add_se_documents(self, documents: List[Document]):
        """添加SE流程文档"""
        # 分割文档
        text_splitter = RecursiveCharacterTextSplitter(
            chunk_size=RAG_CONFIG['indexing']['chunk_size'],
            chunk_overlap=RAG_CONFIG['indexing']['chunk_overlap']
        )

        split_docs = text_splitter.split_documents(documents)

        # 添加到向量存储
        self.vector_store_manager.add_documents("se_knowledge", split_docs)

        # 设置稀疏检索器
        self.hybrid_retriever.setup_sparse_retriever(split_docs)

        logger.info(f"Added {len(split_docs)} document chunks to RAG system")

    def retrieve(self, query: str) -> List[RetrievalResult]:
        """检索相关信息"""
        # 混合检索
        initial_results = self.hybrid_retriever.retrieve(query)

        # 重排
        reranked_results = self.reranker.rerank(query, initial_results)

        # 过滤
        final_results = self.filter_manager.apply_filters(reranked_results)

        logger.info(f"Retrieved {len(final_results)} results for query: {query}")
        return final_results

    def generate_answer(self, query: str, context: List[RetrievalResult]) -> str:
        """基于检索结果生成答案"""
        # 构建上下文
        context_text = "\n\n".join([doc.content for doc in context])

        # 使用LLM生成答案
        llm = OpenAI(temperature=0.3, openai_api_key=settings.openai_api_key)

        prompt = f"""
        基于以下南大软件学院SE流程的相关知识，请回答用户的问题：

        上下文知识：
        {context_text}

        用户问题：{query}

        请提供准确、详细的回答，并引用相关的SE流程概念。
        """

        try:
            response = llm(prompt)
            return response.strip()
        except Exception as e:
            logger.error(f"Answer generation failed: {e}")
            return "抱歉，我无法生成答案。请检查API配置。"

    def update_memory(self, query: str, response: str):
        """更新对话记忆"""
        self.memory.save_context({"input": query}, {"output": response})
