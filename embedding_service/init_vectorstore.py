"""
向量存储初始化脚本
用于读取Word文档、分割文本并存储到ChromaDB
"""
import logging
import os
import sys
from pathlib import Path
from typing import List, Dict, Any
from docx import Document as DocxDocument
from langchain_core.documents import Document

# 添加项目路径
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from config import DATA_DIR, CHROMA_PERSIST_DIRECTORY, CHROMA_COLLECTION_NAME
from retrieval.chroma_client import ChromaDBClient
from utils.text_splitter import TextSplitter

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s [%(levelname)s] %(message)s'
)
logger = logging.getLogger(__name__)


def read_doc_file(file_path: str) -> List[str]:
    """
    读取Word文档(.doc)文件
    注意：.doc格式需要使用不同的库，这里主要处理.docx
    
    Args:
        file_path: 文件路径
        
    Returns:
        段落文本列表
    """
    logger.info(f"读取文档: {file_path}")
    
    paragraphs = []
    
    try:
        # 使用python-docx读取.docx文件
        doc = DocxDocument(file_path)
        
        for para in doc.paragraphs:
            text = para.text.strip()
            if text:
                paragraphs.append(text)
        
        logger.info(f"成功读取 {len(paragraphs)} 个段落")
        
    except Exception as e:
        logger.error(f"读取文档失败: {str(e)}")
    
    return paragraphs


def read_all_documents(data_dir: str) -> List[Dict[str, Any]]:
    """
    读取data目录下的所有Word文档
    
    Args:
        data_dir: 数据目录路径
        
    Returns:
        文档列表，每项包含文本和元数据
    """
    logger.info(f"扫描数据目录: {data_dir}")
    
    all_docs = []
    data_path = Path(data_dir)
    
    # 支持的文件扩展名
    extensions = ['.docx', '.doc', '.txt']
    
    for ext in extensions:
        for file_path in data_path.glob(f'*{ext}'):
            # 跳过临时文件
            if file_path.name.startswith('~$'):
                continue
            
            logger.info(f"处理文件: {file_path.name}")
            
            if ext == '.docx':
                paragraphs = read_doc_file(str(file_path))
            elif ext == '.txt':
                paragraphs = read_txt_file(str(file_path))
            else:
                # .doc格式暂不支持详细处理
                logger.warning(f".doc格式暂不支持，请转换为.docx格式: {file_path.name}")
                continue
            
            # 为每个段落添加元数据
            for para in paragraphs:
                all_docs.append({
                    'text': para,
                    'metadata': {
                        'source': file_path.name,
                        'file_type': ext.replace('.', ''),
                        'path': str(file_path)
                    }
                })
    
    logger.info(f"总共读取 {len(all_docs)} 个文本块")
    return all_docs


def read_txt_file(file_path: str) -> List[str]:
    """
    读取纯文本文件
    
    Args:
        file_path: 文件路径
        
    Returns:
        段落列表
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
    
    return paragraphs


def clean_text(text: str) -> str:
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
    text = re.sub(r'[^\u4e00-\u9fa5a-zA-Z0-9\s.,;:!?()（）【】《》""'']', '', text)
    
    return text.strip()


def initialize_vectorstore(
    data_dir: str = str(DATA_DIR),
    force_recreate: bool = False
) -> int:
    """
    初始化向量存储
    
    Args:
        data_dir: 数据目录
        force_recreate: 是否强制重建
        
    Returns:
        导入的文档数量
    """
    logger.info("=" * 60)
    logger.info("开始初始化向量存储...")
    logger.info("=" * 60)
    
    try:
        # 1. 读取文档
        logger.info("\n[步骤1/5] 读取文档...")
        raw_docs = read_all_documents(data_dir)
        
        if not raw_docs:
            logger.warning("未找到任何文档，请检查数据目录")
            return 0
        
        # 2. 清洗文本
        logger.info("\n[步骤2/5] 清洗文本...")
        cleaned_docs = []
        for doc in raw_docs:
            cleaned_text = clean_text(doc['text'])
            if cleaned_text and len(cleaned_text) > 10:  # 过滤过短的文本
                doc['text'] = cleaned_text
                cleaned_docs.append(doc)
        
        logger.info(f"清洗后: {len(cleaned_docs)} 个文档")
        
        # 3. 文本分割
        logger.info("\n[步骤3/5] 分割文本...")
        text_splitter = TextSplitter()
        
        split_docs = []
        for doc in cleaned_docs:
            # 使用简单的段落分割
            chunks = text_splitter.split_text(doc['text'])
            
            for chunk in chunks:
                if len(chunk) > 20:  # 过滤过短的块
                    split_docs.append({
                        'text': chunk,
                        'metadata': doc['metadata'].copy()
                    })
        
        logger.info(f"分割后: {len(split_docs)} 个文本块")
        
        # 4. 转换为Document对象
        logger.info("\n[步骤4/5] 转换文档格式...")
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
        
        # 5. 存储到向量数据库
        logger.info("\n[步骤5/5] 存储到向量数据库...")
        
        # 初始化ChromaDB客户端
        chroma_client = ChromaDBClient()
        
        # 如果强制重建，先删除旧集合
        if force_recreate:
            logger.info("强制重建，清除旧数据...")
            try:
                chroma_client.reset()
                logger.info("旧数据清除成功")
            except Exception as e:
                logger.warning(f"清除旧数据失败（可能为空）: {str(e)}")
        
        # 添加文档
        texts = [doc.page_content for doc in langchain_docs]
        metadatas = [doc.metadata for doc in langchain_docs]
        ids = [f"doc_{i}" for i in range(len(langchain_docs))]
        
        chroma_client.add_documents(texts, metadatas, ids)
        
        final_count = chroma_client.get_collection_count()
        
        logger.info("=" * 60)
        logger.info(f"向量存储初始化完成！")
        logger.info(f"导入文档数: {len(langchain_docs)}")
        logger.info(f"向量库总数: {final_count}")
        logger.info("=" * 60)
        
        return len(langchain_docs)
        
    except Exception as e:
        logger.error(f"向量存储初始化失败: {str(e)}")
        import traceback
        traceback.print_exc()
        raise


def check_vectorstore_status() -> Dict[str, Any]:
    """
    检查向量存储状态
    
    Returns:
        状态信息字典
    """
    logger.info("检查向量存储状态...")
    
    try:
        chroma_client = ChromaDBClient()
        count = chroma_client.get_collection_count()
        
        status = {
            "initialized": count > 0,
            "document_count": count,
            "persist_directory": CHROMA_PERSIST_DIRECTORY,
            "collection_name": CHROMA_COLLECTION_NAME
        }
        
        logger.info(f"向量存储状态: {status}")
        return status
        
    except Exception as e:
        logger.error(f"检查状态失败: {str(e)}")
        return {
            "initialized": False,
            "document_count": 0,
            "error": str(e)
        }


def main():
    """主函数"""
    import argparse
    
    parser = argparse.ArgumentParser(description="向量存储初始化脚本")
    parser.add_argument('--recreate', action='store_true', help='强制重建向量存储')
    parser.add_argument('--status', action='store_true', help='检查向量存储状态')
    args = parser.parse_args()
    
    if args.status:
        check_vectorstore_status()
    else:
        initialize_vectorstore(force_recreate=args.recreate)


if __name__ == "__main__":
    main()
