from typing import List, Optional
from pydantic import BaseModel, Field
from utils.file.file import File

class GlobalState(BaseModel):
    """全局状态定义"""
    task_id: str = Field(default="", description="视频生成任务ID")
    video_url: str = Field(default="", description="生成的视频URL")
    video_data: dict = Field(default={}, description="视频生成的完整响应数据")

class GraphInput(BaseModel):
    """工作流的输入"""
    description: str = Field(..., description="视频描述文本，描述期望生成的视频内容")
    reference_images: List[File] = Field(default=[], description="参考图片列表，支持首帧、尾帧、参考图")
    reference_video: Optional[File] = Field(default=None, description="参考视频，用于视频风格参考")
    reference_audio: Optional[File] = Field(default=None, description="参考音频，作为背景音乐")
    ratio: str = Field(default="16:9", description="视频比例，如 16:9, 9:16, 1:1")
    duration: int = Field(default=11, description="视频时长（秒）")
    generate_audio: bool = Field(default=True, description="是否生成音频")
    watermark: bool = Field(default=False, description="是否添加水印")

class GraphOutput(BaseModel):
    """工作流的输出"""
    video_url: str = Field(..., description="生成的视频URL")
    video_data: dict = Field(..., description="视频生成的完整响应数据，包含任务ID、状态、分辨率等信息")

class VideoGenerationInput(BaseModel):
    """视频生成节点的输入"""
    description: str = Field(..., description="视频描述文本")
    reference_images: List[File] = Field(default=[], description="参考图片列表")
    reference_video: Optional[File] = Field(default=None, description="参考视频")
    reference_audio: Optional[File] = Field(default=None, description="参考音频")
    ratio: str = Field(default="16:9", description="视频比例")
    duration: int = Field(default=11, description="视频时长（秒）")
    generate_audio: bool = Field(default=True, description="是否生成音频")
    watermark: bool = Field(default=False, description="是否添加水印")

class VideoGenerationOutput(BaseModel):
    """视频生成节点的输出"""
    video_url: str = Field(..., description="生成的视频URL")
    video_data: dict = Field(..., description="视频生成的完整响应数据")
