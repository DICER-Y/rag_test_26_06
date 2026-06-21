"""
混合检索器：BM25关键词 + 向量相似度
"""
from rank_bm25 import BM25Okapi
import jieba
import numpy as np


class HybridRetriever:
    def __init__(self, vector_store, documents):
        """
        :param vector_store: Chroma向量库实例
        :param documents: 所有文档列表 [(content, metadata), ...]
        """
        self.vector_store = vector_store
        self.documents = documents if documents else []
        
        # 构建BM25索引（使用jieba分词）
        if self.documents:
            tokenized_docs = [list(jieba.cut(doc[0])) for doc in documents]
            self.bm25 = BM25Okapi(tokenized_docs)
        else:
            self.bm25 = None
    
    def search(self, query: str, top_k: int = 5, alpha: float = 0.5):
        """
        混合检索
        :param query: 查询文本
        :param top_k: 返回结果数量
        :param alpha: 权重系数，0.5表示向量和关键词各占50%
        :return: 排序后的文档列表
        """
        # 如果没有文档，直接返回空列表
        if not self.documents:
            return []

        # 1. 向量相似度检索（召回更多候选）
        vector_results = self.vector_store.similarity_search_with_score(
            query, k=top_k * 3
        )
        
        # 如果向量检索也没结果，返回空
        if not vector_results:
            return []
        
        # 2. BM25关键词检索
        query_tokens = list(jieba.cut(query))
        bm25_scores = self.bm25.get_scores(query_tokens) if self.bm25 else [0] * len(self.documents)
        
        # 3. 融合排序
        scored_docs = []
        for doc, vector_dist in vector_results:
            # 找到对应的BM25分数
            doc_idx = next(
                (i for i, d in enumerate(self.documents) if d[0] == doc.page_content),
                None
            )
            bm25_score = bm25_scores[doc_idx] if doc_idx is not None else 0
            
            # 归一化并融合分数
            # 向量距离越小越好，转为相似度：1 - dist
            vec_sim = 1 - vector_dist
            combined_score = alpha * vec_sim + (1 - alpha) * bm25_score
            scored_docs.append((doc, combined_score))
        
        # 按综合分数排序
        scored_docs.sort(key=lambda x: x[1], reverse=True)
        
        return [doc for doc, _ in scored_docs[:top_k]]
