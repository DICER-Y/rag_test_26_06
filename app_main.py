"""
RAG智能客服系统 - 主界面
整合文件上传和对话功能，支持页面切换
"""
import time
import os
import streamlit as st
from knowledge_base import KnowledgeBaseService
from rag import RagService
import config_data as config

# 设置 API Key
os.environ["DASHSCOPE_API_KEY"] = config.dashscope_api_key

# ==================== 页面配置 ====================
st.set_page_config(
    page_title="RAG智能客服",
    page_icon="🤖",
    layout="wide",
    initial_sidebar_state="expanded"
)

# ==================== 初始化会话状态 ====================
# 初始化知识库服务
if "kb_service" not in st.session_state:
    st.session_state["kb_service"] = KnowledgeBaseService()

# 初始化RAG服务
if "rag" not in st.session_state:
    with st.spinner("正在加载RAG服务..."):
        st.session_state["rag"] = RagService()

# 初始化当前页面（默认主页）
if "current_page" not in st.session_state:
    st.session_state["current_page"] = "home"

# 初始化删除确认状态（用于二次确认机制）
if "delete_confirm" not in st.session_state:
    st.session_state["delete_confirm"] = None

# 初始化删除确认状态
if "delete_confirm" not in st.session_state:
    st.session_state["delete_confirm"] = None

# 初始化对话历史
if "messages" not in st.session_state:
    st.session_state["messages"] = [{"role": "assistant", "content": "你好！我是智能客服助手，有什么可以帮助你的吗？"}]

# ==================== 侧边栏 - 导航菜单 ====================
with st.sidebar:
    st.title("🤖 RAG系统")
    st.markdown("---")
    
    # 导航按钮
    if st.button("🏠 主页", key="btn_home", use_container_width=True, type="primary" if st.session_state["current_page"] == "home" else "secondary"):
        st.session_state["current_page"] = "home"
        st.rerun()
    
    if st.button("📁 文件上传", key="btn_upload", use_container_width=True, type="primary" if st.session_state["current_page"] == "upload" else "secondary"):
        st.session_state["current_page"] = "upload"
        st.rerun()
    
    if st.button("💬 智能对话", key="btn_chat", use_container_width=True, type="primary" if st.session_state["current_page"] == "chat" else "secondary"):
        st.session_state["current_page"] = "chat"
        st.rerun()
    
    # 文件管理菜单按钮
    if st.button("🗂️ 文件管理", key="btn_manage", use_container_width=True, type="primary" if st.session_state["current_page"] == "manage" else "secondary"):
        st.session_state["current_page"] = "manage"
        st.rerun()
    
    st.markdown("---")
    
    # 系统信息
    st.subheader("ℹ️ 系统信息")
    st.caption(f"嵌入模型：{config.embedding_model_name}")
    st.caption(f"对话模型：{config.chat_model_name}")
    st.caption(f"向量库：{config.persist_directory}")

# ==================== 页面渲染逻辑 ====================

# ---------- 主页 ----------
if st.session_state["current_page"] == "home":
    st.title("🏠 欢迎使用RAG智能客服系统")
    st.markdown("---")
    
    # 系统介绍
    st.subheader("📖 系统介绍")
    st.markdown("""
    本系统是一个基于RAG（检索增强生成）技术的智能客服平台，主要功能包括：
    
    - **📁 文件上传**：支持TXT、PDF、Word、Excel等多种格式文档
    - **💬 智能对话**：基于知识库的智能问答，支持多轮对话
    - **🔄 实时更新**：上传文件后自动更新向量索引，即时可用
    """)
    
    st.markdown("---")
    
    # 快速开始
    col1, col2 = st.columns(2)
    
    with col1:
        st.subheader("🚀 快速开始")
        st.markdown("""
        1. 点击左侧 **📁 文件上传** 上传您的文档
        2. 等待系统解析并构建向量索引
        3. 点击 **💬 智能对话** 开始提问
        """)
        
        if st.button("📁 去上传文件", type="primary"):
            st.session_state["current_page"] = "upload"
            st.rerun()
    
    with col2:
        st.subheader("📊 支持的文件格式")
        st.markdown("""
        - ✅ TXT 文本文件
        - ✅ PDF 文档
        - ✅ Word (.docx)
        - ✅ Excel (.xlsx, .xls)
        """)

# ---------- 文件上传页面 ----------
elif st.session_state["current_page"] == "upload":
    st.title("📁 文件上传管理")
    st.markdown("---")
    
    # 文件上传区域
    uploaded_file = st.file_uploader(
        "请选择要上传的文件",
        type=['txt', 'pdf', 'docx', 'xlsx', 'xls'],
        accept_multiple_files=False,
        help="支持格式：TXT、PDF、Word、Excel"
    )
    
    # 处理文件上传
    if uploaded_file is not None:
        file_name = uploaded_file.name
        file_type = uploaded_file.type
        file_size = uploaded_file.size / 1024
        
        # 显示文件信息卡片
        st.info(f"**📄 文件名：** {file_name}\n\n**📋 格式：** {file_type}\n\n**📦 大小：** {file_size:.2f} KB")
        
        # 确认上传按钮
        if st.button("✅ 确认上传到知识库", key="btn_confirm_upload", type="primary", use_container_width=True):
            with st.spinner("正在解析文件并构建向量索引..."):
                try:
                    result = st.session_state["kb_service"].upload_file(uploaded_file, file_name)
                    
                    # 根据结果显示不同的提示
                    if "[成功]" in result:
                        st.success(result)
                        st.balloons()  # 成功时显示庆祝动画
                        
                        # 标记需要刷新RAG服务
                        st.session_state["need_refresh_rag"] = True
                        
                        # 提供跳转按钮
                        if st.button("💬 去对话", key="btn_upload_to_chat", type="primary"):
                            st.session_state["current_page"] = "chat"
                            st.rerun()
                            
                    elif "[跳过]" in result:
                        st.warning(result)
                    else:
                        st.error(result)
                        
                except Exception as e:
                    st.error(f"❌ 上传失败：{str(e)}")
    
    else:
        # 未选择文件时的提示
        st.info("👆 请在上方选择文件进行上传")

# ---------- 智能对话页面 ----------
elif st.session_state["current_page"] == "chat":
    st.title("💬 智能对话")
    st.divider()
    
    # 如果需要刷新RAG服务，则重新初始化
    if st.session_state.get("need_refresh_rag", False):
        with st.spinner("正在更新知识库索引..."):
            st.session_state["rag"] = RagService()
            st.session_state["need_refresh_rag"] = False
            st.success("✅ 知识库已更新！")
    
    # 清除历史消息按钮
    if st.button("🗑️ 清除对话历史", key="btn_clear_history", type="secondary"):
        session_id = config.session_config["configurable"]["session_id"]
        history_file = os.path.join("./chat_history", session_id)
        if os.path.exists(history_file):
            os.remove(history_file)
        st.session_state["messages"] = [{"role": "assistant", "content": "你好！我是智能客服助手，有什么可以帮助你的吗？"}]
        st.rerun()
    
    # 显示历史对话消息
    for message in st.session_state["messages"]:
        with st.chat_message(message["role"]):
            st.write(message["content"])
    
    # 用户输入框
    prompt = st.chat_input("请输入你的问题...")
    
    if prompt:
        # 显示用户提问
        with st.chat_message("user"):
            st.write(prompt)
        st.session_state["messages"].append({"role": "user", "content": prompt})
        
        # AI流式回复
        with st.chat_message("assistant"):
            ai_response = st.empty()  # 创建空容器用于流式输出
            ai_res_list = []
            
            with st.spinner("AI思考中..."):
                # 获取流式响应
                res_stream = st.session_state["rag"].chain.stream(
                    {"input": prompt}, 
                    config.session_config
                )
                
                # 捕获流式输出并实时显示（实现打字机效果）
                def capture_and_display(generator, cache_list):
                    for chunk in generator:
                        cache_list.append(chunk)
                        yield chunk
                
                # 流式显示AI回复
                ai_response.write_stream(capture_and_display(res_stream, ai_res_list))
            
            # 保存完整的AI回复到历史记录
            full_response = "".join(ai_res_list)
            st.session_state["messages"].append({"role": "assistant", "content": full_response})

# ---------- 文件管理页面 ----------
elif st.session_state["current_page"] == "manage":
    """
    文件管理页面：显示已上传的文件列表，支持删除操作
    包含二次确认机制，防止误删
    """
    st.title("🗂️ 文件管理")
    st.markdown("---")
    
    # 从知识库服务中获取所有已上传的文档列表
    documents = st.session_state["kb_service"].get_all_documents()
    
    # 如果知识库为空，显示提示信息
    if not documents:
        st.info("📭 知识库中暂无文件，请先上传文档")
        
        # 提供快捷跳转按钮
        if st.button("📁 去上传文件", type="primary"):
            st.session_state["current_page"] = "upload"
            st.rerun()
    else:
        # 显示文件统计信息
        st.subheader(f"📊 已上传文件：{len(documents)} 个")
        st.markdown("---")
        
        # 遍历显示每个文件的详细信息
        for idx, doc in enumerate(documents):
            # 使用可折叠面板展示文件信息
            with st.expander(f"📄 {doc['filename']} (上传时间: {doc['upload_time']})", expanded=False):
                # 创建两列布局：左侧显示信息，右侧放删除按钮
                col1, col2 = st.columns([3, 1])
                
                with col1:
                    # 显示向量片段数量（一个文件可能被分割成多个片段）
                    st.caption(f"📦 向量片段数：{doc['chunks_count']}")
                    # 显示上传时间
                    st.caption(f"⏰ 上传时间：{doc['upload_time']}")
                
                with col2:
                    # 为每个删除按钮生成唯一的key，避免冲突
                    delete_key = f"delete_btn_{idx}"
                    # 删除按钮，点击后设置待删除文件名并刷新页面
                    if st.button("🗑️ 删除", key=delete_key, type="secondary"):
                        st.session_state["delete_confirm"] = doc['filename']
                        st.rerun()
        
        st.markdown("---")
        # 显示警告提示
        st.warning("⚠️ 删除操作不可恢复，请谨慎操作！")
    
    # ==================== 二次确认对话框 ====================
    # 当用户点击删除按钮后，显示确认界面
    if st.session_state["delete_confirm"]:
        filename_to_delete = st.session_state["delete_confirm"]
        
        # 显示确认标题
        st.markdown("### ⚠️ 确认删除")
        # 使用带边框的容器突出显示确认信息
        with st.container(border=True):
            # 显示即将删除的文件名
            st.warning(f"**即将删除文件：** `{filename_to_delete}`")
            # 详细说明删除的影响范围
            st.info("此操作将同时删除：\n- 向量数据库中的相关数据\n- MD5记录\n\n**删除后无法恢复！**")
            
            # 创建两列布局放置确认和取消按钮
            col1, col2 = st.columns(2)
            
            with col1:
                # 确认删除按钮
                if st.button("✅ 确认删除", type="primary", use_container_width=True):
                    with st.spinner("正在删除..."):
                        # 调用知识库服务的删除方法
                        result = st.session_state["kb_service"].delete_document(filename_to_delete)
                        
                        # 根据删除结果显示不同的提示
                        if "[成功]" in result:
                            st.success(result)
                            # 标记需要刷新RAG服务（重新加载向量索引）
                            st.session_state["need_refresh_rag"] = True
                            # 清除确认状态
                            st.session_state["delete_confirm"] = None
                            # 延迟1秒后刷新页面，让用户看到成功提示
                            time.sleep(1)
                            st.rerun()
                        else:
                            # 显示错误信息
                            st.error(result)
            
            with col2:
                # 取消删除按钮
                if st.button("❌ 取消", use_container_width=True):
                    # 清除确认状态，返回文件列表
                    st.session_state["delete_confirm"] = None
                    st.rerun()

# ---------- 文件管理页面 ----------
elif st.session_state["current_page"] == "manage":
    st.title("🗂️ 文件管理")
    st.markdown("---")
    
    # 获取所有已上传的文档列表
    documents = st.session_state["kb_service"].get_all_documents()
    
    if not documents:
        st.info("📭 知识库中暂无文件，请先上传文档")
        
        if st.button("📁 去上传文件", type="primary"):
            st.session_state["current_page"] = "upload"
            st.rerun()
    else:
        # 显示统计信息
        st.subheader(f"📊 已上传文件：{len(documents)} 个")
        st.markdown("---")
        
        # 遍历显示每个文件
        for idx, doc in enumerate(documents):
            with st.expander(f"📄 {doc['filename']} (上传时间: {doc['upload_time']})", expanded=False):
                col1, col2 = st.columns([3, 1])
                
                with col1:
                    st.caption(f"📦 向量片段数：{doc['chunks_count']}")
                    st.caption(f"⏰ 上传时间：{doc['upload_time']}")
                
                with col2:
                    # 删除按钮
                    delete_key = f"delete_btn_{idx}"
                    if st.button("🗑️ 删除", key=delete_key, type="secondary"):
                        st.session_state["delete_confirm"] = doc['filename']
                        st.rerun()
        
        st.markdown("---")
        st.warning("⚠️ 删除操作不可恢复，请谨慎操作！")
    
    # 二次确认对话框框
    if st.session_state["delete_confirm"]:
        filename_to_delete = st.session_state["delete_confirm"]
        
        # 使用模态框风格的确认
        st.markdown("### ⚠️ 确认删除")
        with st.container(border=True):
            st.warning(f"**即将删除文件：** `{filename_to_delete}`")
            st.info("此操作将同时删除：\n- 向量数据库中的相关数据\n- MD5记录\n\n**删除后无法恢复！**")
            
            col1, col2 = st.columns(2)
            
            with col1:
                if st.button("✅ 确认删除", type="primary", use_container_width=True):
                    with st.spinner("正在删除..."):
                        result = st.session_state["kb_service"].delete_document(filename_to_delete)
                        
                        if "[成功]" in result:
                            st.success(result)
                            # 标记需要刷新RAG服务
                            st.session_state["need_refresh_rag"] = True
                            # 清除确认状态
                            st.session_state["delete_confirm"] = None
                            # 延迟刷新页面
                            time.sleep(1)
                            st.rerun()
                        else:
                            st.error(result)
            
            with col2:
                if st.button("❌ 取消", use_container_width=True):
                    st.session_state["delete_confirm"] = None
                    st.rerun()
