"""
简单的FastAPI视频上传应用
"""
import uvicorn
from fastapi import FastAPI, File, UploadFile, Depends
from fastapi.middleware.cors import CORSMiddleware

from src.app.param.request import VideoHandleRequest, VideoResponse

# 创建FastAPI应用实例
app = FastAPI(
    title="AI Agent 038 - 简单视频上传API",
    description="简单的视频上传接口",
    version="1.0.0"
)

# 配置CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/")
async def root():
    """根路径"""
    return {"message": "AI Agent 038 视频上传API", "status": "running"}


@app.post("/api/video", response_model=VideoResponse)
async def upload_video(
        file: UploadFile = File(...),
        request: VideoHandleRequest = Depends()
):
    """
    上传视频文件接口
    
    - **file**: 视频文件
    - **param**: 请求参数（当前为空）
    """
    # 简单的文件信息获取
    file_name = file.filename
    file_size = 0

    # 读取文件内容（这里只是为了获取大小，实际可以保存文件）
    content = await file.read()
    file_size = len(content)

    # 重置文件指针（如果需要再次读取）
    await file.seek(0)

    return VideoResponse(
        success=True,
        message="视频文件上传成功",
        file_name=file_name,
        file_size=file_size
    )


if __name__ == "__main__":
    uvicorn.run("src.app.app:app", host="0.0.0.0", port=8000, reload=True)
