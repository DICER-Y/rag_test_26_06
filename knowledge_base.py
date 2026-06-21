"""
知识库
"""
import os
import config_data as config
import hashlib
from langchain_chroma import Chroma
from langchain_community.embeddings import DashScopeEmbeddings
from langchain_text_splitters import RecursiveCharacterTextSplitter
from datetime import datetime
import io

# 设置 API Key
os.environ["DASHSCOPE_API_KEY"] = config.dashscope_api_key


def check_md5(md5_str: str):
    """检查传入的md5字符串是否已经被处理过了
        return False(md5未处理过)  True(已经处理过，已有记录）
    """
    if not os.path.exists(config.md5_path):
        # if进入表示文件不存在，那肯定没有处理过这个md5了
        open(config.md5_path, 'w', encoding='utf-8').close()
        return False
    else:
        for line in open(config.md5_path, 'r', encoding='utf-8').readlines():
            line = line.strip()     # 处理字符串前后的空格和回车
            # 兼容旧格式（只有md5）和新格式（md5|filename）
            md5_part = line.split('|')[0] if '|' in line else line
            if md5_part == md5_str:
                return True         # 已处理过

        return False


def save_md5(md5_str: str, filename: str = ""):
    """将传入的md5字符串和文件名，记录到文件内保存"""
    with open(config.md5_path, 'a', encoding="utf-8") as f:
        if filename:
            f.write(f"{md5_str}|{filename}\n")
        else:
            f.write(md5_str + '\n')


def get_string_md5(input_str: str, encoding='utf-8'):
    """将传入的字符串转换为md5字符串"""

    # 将字符串转换为bytes字节数组
    str_bytes = input_str.encode(encoding=encoding)

    # 创建md5对象
    md5_obj = hashlib.md5()     # 得到md5对象
    md5_obj.update(str_bytes)   # 更新内容（传入即将要转换的字节数组）
    md5_hex = md5_obj.hexdigest()       # 得到md5的十六进制字符串

    return md5_hex


class KnowledgeBaseService(object):
    def __init__(self):
        # 如果文件夹不存在则创建，如果存在则跳过
        os.makedirs(config.persist_directory, exist_ok=True)

        self.chroma = Chroma(
            collection_name=config.collection_name,     # 数据库的表名
            embedding_function=DashScopeEmbeddings(model="text-embedding-v4"),
            persist_directory=config.persist_directory,     # 数据库本地存储文件夹
        )     # 向量存储的实例 Chroma向量库对象

        self.spliter = RecursiveCharacterTextSplitter(
            chunk_size=config.chunk_size,       # 分割后的文本段最大长度
            chunk_overlap=config.chunk_overlap,     # 连续文本段之间的字符重叠数量
            separators=config.separators,       # 自然段落划分的符号
            length_function=len,                # 使用Python自带的len函数做长度统计的依据
        )     # 文本分割器的对象

    def extract_text_from_file(self, file_obj, filename: str) -> str:
        """从不同格式的文件中提取文本内容"""
        file_extension = filename.lower().split('.')[-1]
        
        print(f"[调试] 文件名: {filename}, 扩展名: {file_extension}")
        
        if file_extension == 'txt':
            return file_obj.getvalue().decode('utf-8')
        
        elif file_extension == 'pdf':
            try:
                from PyPDF2 import PdfReader
                pdf_bytes = io.BytesIO(file_obj.getvalue())
                pdf_reader = PdfReader(pdf_bytes)
                text = ""
                for page in pdf_reader.pages:
                    text += page.extract_text() or ""
                return text
            except ImportError:
                raise ImportError("请安装PyPDF2: pip install PyPDF2")
        
        elif file_extension == 'docx':
            try:
                from docx import Document
                docx_bytes = io.BytesIO(file_obj.getvalue())
                
                # 尝试直接解析
                try:
                    doc = Document(docx_bytes)
                    text = "\n".join([paragraph.text for paragraph in doc.paragraphs])
                except Exception as parse_error:
                    # 如果解析失败，尝试提取纯文本内容
                    print(f"Word文件解析警告: {parse_error}")
                    # 使用备用方案：尝试读取为ZIP并提取文本
                    import zipfile
                    docx_bytes.seek(0)  # 重置指针
                    try:
                        with zipfile.ZipFile(docx_bytes, 'r') as zip_ref:
                            # 读取document.xml
                            if 'word/document.xml' in zip_ref.namelist():
                                xml_content = zip_ref.read('word/document.xml').decode('utf-8')
                                # 简单去除XML标签
                                import re
                                text = re.sub(r'<[^>]+>', ' ', xml_content)
                                text = re.sub(r'\s+', ' ', text).strip()
                            else:
                                raise ValueError("无法找到文档内容")
                    except Exception as zip_error:
                        raise ValueError(f"Word文件解析失败: {str(parse_error)}")
                
                return text
            except ImportError:
                raise ImportError("请安装python-docx: pip install python-docx")
        
        elif file_extension in ['xlsx', 'xls']:
            try:
                import openpyxl
                import pandas as pd
                excel_bytes = io.BytesIO(file_obj.getvalue())
                
                if file_extension == 'xlsx':
                    df = pd.read_excel(excel_bytes, engine='openpyxl')
                else:  # xls
                    df = pd.read_excel(excel_bytes, engine='xlrd')
                
                # 将DataFrame转换为文本格式
                text = df.to_string(index=False)
                return text
            except ImportError:
                raise ImportError("请安装openpyxl和pandas: pip install openpyxl pandas xlrd")
        
        else:
            raise ValueError(f"不支持的文件格式: {file_extension}")

    def upload_file(self, file_obj, filename: str):
        """上传文件并提取文本存入向量数据库"""
        try:
            text = self.extract_text_from_file(file_obj, filename)
            return self.upload_by_str(text, filename)
        except Exception as e:
            return f"[错误] 文件处理失败: {str(e)}"

    def upload_by_str(self, data: str, filename):
        """将传入的字符串，进行向量化，存入向量数据库中"""
        # 先得到传入字符串的md5值
        md5_hex = get_string_md5(data)

        if check_md5(md5_hex):
            return "[跳过]内容已经存在知识库中"

        if len(data) > config.max_split_char_number:
            knowledge_chunks: list[str] = self.spliter.split_text(data)
        else:
            knowledge_chunks = [data]

        metadata = {
            "source": filename,
            # 2025-01-01 10:00:00
            "create_time": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "operator": "小曹",
        }

        self.chroma.add_texts(      # 内容就加载到向量库中了
            # iterable -> list \ tuple
            knowledge_chunks,
            metadatas=[metadata for _ in knowledge_chunks],
        )

        # 保存MD5和文件名的映射关系
        save_md5(md5_hex, filename)

        return "[成功]内容已经成功载入向量库"

    def get_all_documents(self):
        """获取向量库中所有文档的信息"""
        try:
            # 获取集合中的所有数据
            collection = self.chroma.get()
            
            if not collection['ids']:
                return []
            
            documents_info = []
            seen_sources = set()  # 用于去重
            
            # 遍历所有文档，提取元数据信息
            for i, metadata in enumerate(collection['metadatas']):
                source = metadata.get('source', '未知文件')
                create_time = metadata.get('create_time', '未知时间')
                
                # 去重：同一个文件可能有多个片段
                if source not in seen_sources:
                    seen_sources.add(source)
                    documents_info.append({
                        'filename': source,
                        'upload_time': create_time,
                        'chunks_count': sum(1 for m in collection['metadatas'] if m.get('source') == source)
                    })
            
            return documents_info
            
        except Exception as e:
            print(f"获取文档列表失败: {str(e)}")
            return []

    def delete_document(self, filename: str):
        """删除指定文件的所有向量数据和MD5记录"""
        try:
            # 1. 从向量库中删除该文件的所有片段
            collection = self.chroma.get()
            
            if not collection['ids']:
                return "[错误] 向量库为空"
            
            # 找到该文件对应的所有文档ID
            ids_to_delete = [
                collection['ids'][i] 
                for i, metadata in enumerate(collection['metadatas']) 
                if metadata.get('source') == filename
            ]
            
            if not ids_to_delete:
                return f"[错误] 未找到文件 '{filename}' 的记录"
            
            # 执行删除
            self.chroma.delete(ids=ids_to_delete)
            
            # 2. 从MD5文件中删除对应的记录
            self._remove_md5_by_filename(filename)
            
            return f"[成功] 已删除文件 '{filename}' 及其向量数据"
            
        except Exception as e:
            return f"[错误] 删除失败: {str(e)}"
    
    def _remove_md5_by_filename(self, filename: str):
        """根据文件名删除对应的MD5记录"""
        if not os.path.exists(config.md5_path):
            print(f"MD5文件不存在: {config.md5_path}")
            return
        
        # 读取所有MD5记录
        with open(config.md5_path, 'r', encoding='utf-8') as f:
            lines = f.readlines()
        
        print(f"开始删除MD5记录，目标文件: {filename}")
        print(f"MD5文件共有 {len(lines)} 行记录")
        
        # 过滤掉包含该文件名的记录
        remaining_lines = []
        deleted_count = 0
        
        for line_num, line in enumerate(lines, 1):
            line_stripped = line.strip()
            # 跳过空行
            if not line_stripped:
                remaining_lines.append(line)
                continue
            
            # 如果是新格式（md5|filename），检查文件名部分
            if '|' in line_stripped:
                parts = line_stripped.split('|')
                if len(parts) == 2:
                    md5_value = parts[0].strip()
                    file_name_in_record = parts[1].strip()
                    
                    # 精确匹配文件名
                    if file_name_in_record == filename:
                        deleted_count += 1
                        print(f"第{line_num}行: 删除记录 - MD5: {md5_value[:8]}... | 文件: {file_name_in_record}")
                        continue
                    else:
                        print(f"第{line_num}行: 保留记录 - 文件名不匹配: {file_name_in_record} != {filename}")
                else:
                    # 格式异常，保留
                    remaining_lines.append(line)
            else:
                # 旧格式（只有md5，没有文件名），无法判断归属，保留
                print(f"第{line_num}行: 保留记录 - 旧格式（无文件名）")
                remaining_lines.append(line)
        
        # 写回文件
        with open(config.md5_path, 'w', encoding='utf-8') as f:
            f.writelines(remaining_lines)
        
        print(f"✓ 已删除 {deleted_count} 条MD5记录（文件：{filename}）")
        print(f"✓ 剩余 {len(remaining_lines)} 条记录")


if __name__ == '__main__':
    service = KnowledgeBaseService()
    r = service.upload_by_str("周杰轮222", "testfile")
    print(r)
