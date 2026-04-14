"""
文档处理服务
用于文档读取、清洗、分割和向量化存储
"""
import logging
import os
from typing import List, Dict, Any, Optional
from pathlib import Path
from docx import Document as DocxDocument
from langchain_core.documents import Document

import sys
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from retrieval.chroma_client import ChromaDBClient
from utils.text_splitter import TextSplitter

logger = logging.getLogger(__name__)


class DocumentService:
    """
    文档处理服务
    提供文档读取、清洗、分割和向量化功能
    """
    
    _instance = None
    _chroma_client = None
    _text_splitter = None
    
    def __new__(cls):
        """单例模式"""
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance
    
    def __init__(self):
        """初始化文档服务"""
        if self._chroma_client is None:
            self._chroma_client = ChromaDBClient()
        if self._text_splitter is None:
            self._text_splitter = TextSplitter()
    
    def read_docx_file(self, file_path: str, original_filename: str) -> List[Dict[str, Any]]:
        """
        读取Word文档(.docx)
        
        Args:
            file_path: 文件保存路径
            original_filename: 原始文件名
            
        Returns:
            文档段落列表，每项包含文本和元数据
        """
        logger.info(f"读取文档: {file_path}")
        
        paragraphs = []
        
        try:
            doc = DocxDocument(file_path)
            
            for para in doc.paragraphs:
                text = para.text.strip()
                if text:
                    paragraphs.append(text)
            
            logger.info(f"成功读取 {len(paragraphs)} 个段落")
            
        except Exception as e:
            logger.error(f"读取文档失败: {str(e)}")
            raise
        
        return self._create_documents(paragraphs, original_filename, 'docx')
    
    def read_txt_file(self, file_path: str, original_filename: str) -> List[Dict[str, Any]]:
        """
        读取纯文本文件
        
        Args:
            file_path: 文件保存路径
            original_filename: 原始文件名
            
        Returns:
            文档段落列表
        """
        logger.info(f"读取文本文件: {file_path}")
        
        paragraphs = []
        
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                content = f.read()
            
            # 按换行分割
            lines = content.split('\n')
            for line in lines:
                line = line.strip()
                if line:
                    paragraphs.append(line)
            
            logger.info(f"成功读取 {len(paragraphs)} 个段落")
            
        except Exception as e:
            logger.error(f"读取文本文件失败: {str(e)}")
            raise
        
        return self._create_documents(paragraphs, original_filename, 'txt')
    
    def _create_documents(self, paragraphs: List[str], filename: str, file_type: str) -> List[Dict[str, Any]]:
        """
        创建文档列表
        
        Args:
            paragraphs: 段落列表
            filename: 文件名
            file_type: 文件类型
            
        Returns:
            文档字典列表
        """
        documents = []
        
        for para in paragraphs:
            documents.append({
                'text': para,
                'metadata': {
                    'source': filename,
                    'file_type': file_type
                }
            })
        
        return documents
    
    def clean_text(self, text: str) -> str:
        """
        清洗文本
        
        Args:
            text: 原始文本
            
        Returns:
            清洗后的文本
        """
        # 移除多余空白
        text = ' '.join(text.split())
        
        # 移除特殊字符（保留中文、英文、数字和常用标点）
        import re
        text = re.sub(r'[^\u4e00-\u9fa5a-zA-Z0-9\s.,;:!?()（）【】《》""\'\']', '', text)
        
        return text.strip()
    
    def process_documents(self, raw_docs: List[Dict[str, Any]]) -> List[Document]:
        """
        处理文档：清洗、分割、转换
        
        Args:
            raw_docs: 原始文档列表
            
        Returns:
            LangChain Document对象列表
        """
        # 1. 清洗文本
        logger.info("清洗文本...")
        cleaned_docs = []
        for doc in raw_docs:
            cleaned_text = self.clean_text(doc['text'])
            if cleaned_text and len(cleaned_text) > 10:  # 过滤过短的文本
                doc['text'] = cleaned_text
                cleaned_docs.append(doc)
        
        logger.info(f"清洗后: {len(cleaned_docs)} 个文档")
        
        # 2. 文本分割
        logger.info("分割文本...")
        split_docs = []
        for doc in cleaned_docs:
            chunks = self._text_splitter.split_text(doc['text'])
            
            for chunk in chunks:
                if len(chunk) > 20:  # 过滤过短的块
                    split_docs.append({
                        'text': chunk,
                        'metadata': doc['metadata'].copy()
                    })
        
        logger.info(f"分割后: {len(split_docs)} 个文本块")
        
        # 3. 转换为Document对象
        logger.info("转换文档格式...")
        langchain_docs = []
        for i, doc in enumerate(split_docs):
            langchain_docs.append(Document(
                page_content=doc['text'],
                metadata={
                    **doc['metadata'],
                    'chunk_id': i
                }
            ))
        
        logger.info(f"转换完成: {len(langchain_docs)} 个Document对象")
        
        return langchain_docs
    
    def add_documents_to_vectorstore(self, documents: List[Document]) -> int:
        """
        将文档添加到向量存储
        
        Args:
            documents: Document对象列表
            
        Returns:
            添加的文档数量
        """
        if not documents:
            return 0
        
        logger.info(f"添加 {len(documents)} 个文档到向量存储...")
        
        try:
            texts = [doc.page_content for doc in documents]
            metadatas = [doc.metadata for doc in documents]
            
            # 生成唯一ID
            import hashlib
            import time
            ids = [f"doc_{hashlib.md5((doc.page_content + str(time.time())).encode()).hexdigest()[:12]}"
                   for doc in documents]
            
            self._chroma_client.add_documents(texts, metadatas, ids)
            
            logger.info(f"文档添加成功，数量: {len(documents)}")
            return len(documents)
            
        except Exception as e:
            logger.error(f"文档添加失败: {str(e)}")
            raise
    
    def process_and_add_file(self, file_content: bytes, filename: str) -> Dict[str, Any]:
        """
        处理并添加单个文件
        
        Args:
            file_content: 文件内容(字节)
            filename: 文件名
            
        Returns:
            处理结果字典
        """
        import tempfile
        
        # 获取文件扩展名
        ext = Path(filename).suffix.lower()
        
        # 创建临时文件
        with tempfile.NamedTemporaryFile(delete=False, suffix=ext) as tmp_file:
            tmp_file.write(file_content)
            tmp_path = tmp_file.name
        
        try:
            # 根据扩展名读取文档
            if ext == '.docx':
                raw_docs = self.read_docx_file(tmp_path, filename)
            elif ext == '.txt':
                raw_docs = self.read_txt_file(tmp_path, filename)
            else:
                raise ValueError(f"不支持的文件格式: {ext}，仅支持 .docx 和 .txt")
            
            # 处理文档
            documents = self.process_documents(raw_docs)
            
            # 添加到向量存储
            chunk_count = self.add_documents_to_vectorstore(documents)
            
            return {
                'success': True,
                'filename': filename,
                'paragraphs': len(raw_docs),
                'chunks': chunk_count
            }
            
        finally:
            # 删除临时文件
            if os.path.exists(tmp_path):
                os.remove(tmp_path)
    
    def get_document_list(self) -> List[Dict[str, Any]]:
        """
        获取向量库中所有文档来源列表
        
        Returns:
            文档来源列表，包含文档名、块数等信息
        """
        try:
            # 获取所有文档
            collection = self._chroma_client.vectorstore._collection
            
            # 获取所有数据
            data = collection.get()
            
            # 统计每个来源的文档数量
            source_stats = {}
            for metadata in data.get('metadatas', []):
                source = metadata.get('source', '未知')
                if source not in source_stats:
                    source_stats[source] = {
                        'source': source,
                        'file_type': metadata.get('file_type', '未知'),
                        'chunk_count': 0
                    }
                source_stats[source]['chunk_count'] += 1
            
            # 转换为列表
            result = list(source_stats.values())
            result.sort(key=lambda x: x['source'])
            
            return result
            
        except Exception as e:
            logger.error(f"获取文档列表失败: {str(e)}")
            return []
    
    def delete_documents_by_source(self, source: str) -> Dict[str, Any]:
        """
        删除指定来源的所有文档
        
        Args:
            source: 文档来源（文件名）
            
        Returns:
            删除结果
        """
        try:
            collection = self._chroma_client.vectorstore._collection
            
            # 获取所有文档
            data = collection.get()
            
            # 找出要删除的ID
            ids_to_delete = []
            for i, metadata in enumerate(data.get('metadatas', [])):
                if metadata.get('source') == source:
                    ids_to_delete.append(data['ids'][i])
            
            if not ids_to_delete:
                return {
                    'success': True,
                    'source': source,
                    'deleted': 0,
                    'message': '未找到匹配的文档'
                }
            
            # 删除文档
            collection.delete(ids=ids_to_delete)
            
            return {
                'success': True,
                'source': source,
                'deleted': len(ids_to_delete)
            }
            
        except Exception as e:
            logger.error(f"删除文档失败: {str(e)}")
            return {
                'success': False,
                'source': source,
                'error': str(e)
            }


# 获取单例实例
_document_service = None

def get_document_service() -> DocumentService:
    """获取文档服务单例"""
    global _document_service
    if _document_service is None:
        _document_service = DocumentService()
    return _document_service
