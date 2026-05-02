"""
体检报告分析功能模块
支持 PDF 和图片格式的体检报告分析
"""

import asyncio
from langchain.schema import HumanMessage
from langchain.text_splitter import CharacterTextSplitter
from langchain_community.document_loaders import UnstructuredImageLoader
from langchain_core.documents import Document
from . import LLM


def load_pdf_with_pdfplumber(pdf_path: str) -> list:
    """
    使用 pdfplumber 加载 PDF 文件
    
    参数：
    - pdf_path: PDF 文件路径
    
    返回：Document 对象列表
    """
    try:
        import pdfplumber
        
        docs = []
        with pdfplumber.open(pdf_path) as pdf:
            full_text = ""
            for page in pdf.pages:
                text = page.extract_text()
                if text:
                    full_text += text + "\n"
        
        # 创建 Document 对象
        if full_text:
            docs = [Document(page_content=full_text)]
        
        return docs
    except Exception as e:
        raise Exception(f"PDF 加载失败：{str(e)}")


async def analyze_physical_exam_report(
    user_input: str | None = "", 
    report_path: str | None = ""
):
    """
    分析体检报告（异步流式生成器）
    
    参数：
    - user_input: 用户手动输入的健康数据
    - report_path: 体检报告文件路径（PDF/图片）
    
    返回：异步生成器，逐段返回分析结果
    """
    docs = []
    
    # ===== 1. 处理文件（PDF/图片）=====
    if report_path:
        try:
            if report_path.endswith(".pdf"):
                # 使用 pdfplumber 加载 PDF
                docs = load_pdf_with_pdfplumber(report_path)
                print(f"✅ 成功加载 PDF，共 {len(docs)} 个文档片段")
            elif report_path.endswith((".png", ".jpg", ".jpeg")):
                # 使用 UnstructuredImageLoader 加载图片
                loader = UnstructuredImageLoader(report_path)
                docs = loader.load()
                print(f"✅ 成功加载图片，共 {len(docs)} 个文档片段")
            else:
                yield "❌ 不支持的文件格式，请上传 PDF/图片！"
                return
            
            # 文本切分
            text_splitter = CharacterTextSplitter(
                chunk_size=1000, 
                chunk_overlap=0
            )
            docs = text_splitter.split_documents(docs)
            print(f"✅ 文本切分完成，共 {len(docs)} 个片段\n")
            
        except Exception as e:
            yield f"❌ 文件解析失败：{str(e)}"
            return
    
    # ===== 2. 拼接提示词 =====
    prompt = f"""
这是一个单次对话，请分析以下健康数据（体检报告/手动输入），输出两部分内容：

1. 疾病风险评估：列出高血压、糖尿病等常见疾病的风险等级（如：低风险、中风险、高风险）。

2. 个性化建议：针对识别出的风险，给出简洁、可操作的改善建议（如饮食调整、运动方案、就医建议等）。

---
用户手动输入内容：
{user_input}

---
体检报告文件内容：
{[doc.page_content for doc in docs]}
---

请以清晰的结构输出分析结果，便于用户阅读理解。
    """
    
    # ===== 3. 调用大模型分析（流式返回）=====
    try:
        async for chunk in LLM.astream([HumanMessage(content=prompt)]):
            yield chunk.content
    except Exception as e:
        yield f"❌ 分析失败：{str(e)}"


async def main():
    """测试函数"""
    print("🔍 开始分析体检报告...\n")
    
    # ⭐ 使用你的真实 PDF 文件路径
    test_file = r"D:\桌面\开源大数据\《AI项目实战》\健康数据.pdf"
    
    async for chunk in analyze_physical_exam_report(
        user_input="", 
        report_path=test_file
    ):
        print(chunk, end="", flush=True)
    
    print("\n\n✅ 分析完成！")


if __name__ == "__main__":
    print("=" * 50)
    print("单元测试 - 体检报告分析功能")
    print("=" * 50)
    asyncio.run(main())