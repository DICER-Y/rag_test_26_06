from langchain_chroma import Chroma
import config_data as config
from hybrid_retriever import HybridRetriever


class VectorStoreService(object):
    def __init__(self, embedding):
        """
        :param embedding: 嵌入模型的传入
        """
        self.embedding = embedding

        self.vector_store = Chroma(
            collection_name=config.collection_name,
            embedding_function=self.embedding,
            persist_directory=config.persist_directory,
        )
        # 缓存文档列表用于BM25索引
        self._documents_cache = None

    def get_retriever(self):
        """返回混合检索器，方便加入chain"""
        if self._documents_cache is None:
            # 加载所有文档构建BM25索引
            collection = self.vector_store.get()
            self._documents_cache = [
                (text, meta) 
                for text, meta in zip(collection['documents'], collection['metadatas'])
            ]
        
        return HybridRetriever(
            vector_store=self.vector_store,
            documents=self._documents_cache
        )


if __name__ == '__main__':
    from langchain_community.embeddings import DashScopeEmbeddings
    retriever = VectorStoreService(DashScopeEmbeddings(model="text-embedding-v4")).get_retriever()

    res = retriever.invoke("我的体重180斤，尺码推荐")
    print(res)

