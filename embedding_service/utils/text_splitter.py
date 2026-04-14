"""
文本分割工具
使用bert-base-chinese进行中文分词
"""
import logging
from typing import List, Dict, Any, Optional
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_core.documents import Document

import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from config import CHUNK_SIZE, CHUNK_OVERLAP, BERT_CHINESE_MODEL_PATH

logger = logging.getLogger(__name__)

# 尝试导入transformers进行中文分词
try:
    from transformers import AutoTokenizer
    HAS_TRANSFORMERS = True
except ImportError:
    HAS_TRANSFORMERS = False
    logger.warning("transformers未安装，将使用简单的文本分割")


class TextSplitter:
    """
    文本分割器
    支持中文分词和智能文本分割
    """
    
    def __init__(
        self,
        chunk_size: int = CHUNK_SIZE,
        chunk_overlap: int = CHUNK_OVERLAP,
        model_path: str = BERT_CHINESE_MODEL_PATH
    ):
        """
        初始化文本分割器
        
        Args:
            chunk_size: 文本块大小
            chunk_overlap: 文本块重叠大小
            model_path: BERT中文模型路径
        """
        self.chunk_size = chunk_size
        self.chunk_overlap = chunk_overlap
        
        # 初始化tokenizer
        if HAS_TRANSFORMERS:
            try:
                logger.info(f"加载中文分词器: {model_path}")
                self.tokenizer = AutoTokenizer.from_pretrained(model_path)
                logger.info("中文分词器加载成功")
            except Exception as e:
                logger.warning(f"加载分词器失败: {str(e)}，使用默认tokenizer")
                self.tokenizer = None
        else:
            self.tokenizer = None
        
        # 初始化LangChain文本分割器
        self.text_splitter = RecursiveCharacterTextSplitter(
            chunk_size=chunk_size,
            chunk_overlap=chunk_overlap,
            length_function=self._get_length_function(),
            separators=["\n\n", "\n", "。", "，", " ", ""]
        )
        
        logger.info(f"文本分割器初始化完成: chunk_size={chunk_size}, overlap={chunk_overlap}")
    
    def _get_length_function(self):
        """获取长度计算函数"""
        if self.tokenizer:
            def token_length(text: str) -> int:
                return len(self.tokenizer.encode(text, add_special_tokens=False))
            return token_length
        else:
            return len
    
    def split_text(self, text: str) -> List[str]:
        """
        分割文本
        
        Args:
            text: 输入文本
            
        Returns:
            分割后的文本块列表
        """
        try:
            chunks = self.text_splitter.split_text(text)
            logger.debug(f"文本分割完成: {len(chunks)}个块")
            return chunks
        except Exception as e:
            logger.error(f"文本分割失败: {str(e)}")
            return [text]
    
    def split_documents(
        self,
        documents: List[Document],
        metadata_prefix: Optional[str] = None
    ) -> List[Document]:
        """
        分割文档列表
        
        Args:
            documents: Document对象列表
            metadata_prefix: 元数据前缀（用于追溯来源）
            
        Returns:
            分割后的Document列表
        """
        try:
            chunks = self.text_splitter.split_documents(documents)
            
            # 添加块索引到元数据
            for i, chunk in enumerate(chunks):
                chunk.metadata['chunk_index'] = i
                chunk.metadata['total_chunks'] = len(chunks)
                if metadata_prefix:
                    chunk.metadata['source_prefix'] = metadata_prefix
            
            logger.info(f"文档分割完成: {len(documents)}个文档 -> {len(chunks)}个块")
            return chunks
            
        except Exception as e:
            logger.error(f"文档分割失败: {str(e)}")
            return documents
    
    def split_by_sentence(self, text: str) -> List[str]:
        """
        按句子分割文本
        
        Args:
            text: 输入文本
            
        Returns:
            句子列表
        """
        # 句子结束标点
        sentence_endings = ['。', '！', '？', '.\n', '!\n', '?\n']
        
        sentences = []
        current = ""
        
        for char in text:
            current += char
            if char in '。！？':
                sentences.append(current.strip())
                current = ""
        
        if current.strip():
            sentences.append(current.strip())
        
        return sentences if sentences else [text]
    
    def merge_short_chunks(
        self,
        chunks: List[str],
        min_length: int = 50
    ) -> List[str]:
        """
        合并过短的文本块
        
        Args:
            chunks: 文本块列表
            min_length: 最小块长度
            
        Returns:
            合并后的块列表
        """
        merged = []
        current = ""
        
        for chunk in chunks:
            if len(current) + len(chunk) < self.chunk_size:
                current += "\n" + chunk
            else:
                if current:
                    merged.append(current.strip())
                current = chunk
        
        if current.strip():
            merged.append(current.strip())
        
        return merged


def simple_split(text: str, chunk_size: int = 500) -> List[str]:
    """
    简单的文本分割（无需额外依赖）
    
    Args:
        text: 输入文本
        chunk_size: 块大小
        
    Returns:
        文本块列表
    """
    chunks = []
    paragraphs = text.split('\n\n')
    current = ""
    
    for para in paragraphs:
        if len(current) + len(para) < chunk_size:
            current += "\n" + para if current else para
        else:
            if current:
                chunks.append(current.strip())
            current = para
    
    if current.strip():
        chunks.append(current.strip())
    
    return chunks


# 测试
if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    
    # 测试文本
    test_text = """
    商誉(Goodwill)是指企业在非同一控制下的企业合并中，购买方的合并成本大于合并中取得的被购买方可辨认净资产公允价值份额的差额。
    
    商誉的会计处理：
    1. 初始确认：商誉在合并日初始确认为一项资产
    2. 后续计量：企业合并形成的商誉，应当结合与其相关的资产组或者资产组组合进行减值测试
    3. 减值损失：商誉减值损失一经确认，不得转回
    
    减值测试方法：
    商誉减值测试通常采用折现现金流法或市场法。减值测试应当在每年年度终了进行，如果有迹象表明可能发生减值，应当及时进行减值测试。
    """
    
    # 简单分割测试
    chunks = simple_split(test_text)
    print(f"简单分割结果: {len(chunks)}个块")
    for i, chunk in enumerate(chunks, 1):
        print(f"\n--- 块{i} ---")
        print(chunk[:100] + "...")
