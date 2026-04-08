import os
import json
import time
import logging
import requests
from typing import Optional
from langchain_core.runnables import RunnableConfig
from langgraph.runtime import Runtime
from coze_coding_utils.runtime_ctx.context import Context
from graphs.state import VideoGenerationInput, VideoGenerationOutput

# 配置日志
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def video_generation_node(
    state: VideoGenerationInput,
    config: RunnableConfig,
    runtime: Runtime[Context]
) -> VideoGenerationOutput:
    """
    title: Seedance 2.0 视频生成
    desc: 调用火山引擎 Seedance 2.0 API 生成视频，支持文本、图片、视频、音频多模态输入
    integrations: volcano-ark
    """
    ctx = runtime.context
    
    # 获取 API Key
    from coze_workload_identity import Client
    client = Client()
    wechat_bot_credential = client.get_integration_credential("integration-volcano-ark")
    api_key = json.loads(wechat_bot_credential)["ark_api_key"]
    
    # 构建 content 列表
    content = []
    
    # 添加文本描述
    content.append({
        "type": "text",
        "text": state.description
    })
    
    # 添加参考图片
    for image in state.reference_images:
        content.append({
            "type": "image_url",
            "image_url": {
                "url": image.url
            },
            "role": "reference_image"
        })
    
    # 添加参考视频
    if state.reference_video:
        content.append({
            "type": "video_url",
            "video_url": {
                "url": state.reference_video.url
            },
            "role": "reference_video"
        })
    
    # 添加参考音频
    if state.reference_audio:
        content.append({
            "type": "audio_url",
            "audio_url": {
                "url": state.reference_audio.url
            },
            "role": "reference_audio"
        })
    
    # 构建请求
    headers = {
        "Content-Type": "application/json",
        "Authorization": f"Bearer {api_key}",
        "X-Client-Request-Id": "Coze,Integrations"
    }
    
    request_body = {
        "model": "doubao-seedance-2-0-260128",
        "content": content,
        "generate_audio": state.generate_audio,
        "ratio": state.ratio,
        "duration": state.duration,
        "watermark": state.watermark
    }
    
    # 创建视频生成任务
    try:
        response = requests.post(
            'https://ark.cn-beijing.volces.com/api/v3/contents/generations/tasks',
            json=request_body,
            headers=headers
        )
        response.raise_for_status()
        result = response.json()
        task_id = result.get("id", "")
        
        if not task_id:
            raise Exception("创建视频生成任务失败，未返回任务ID")
            
    except requests.exceptions.RequestException as e:
        raise Exception(f"创建视频生成任务失败: {e}")
    
    # 轮询任务状态
    max_retries = 900  # 最多轮询15分钟（900秒）
    retry_count = 0
    last_progress_log = 0
    
    logger.info(f"视频生成任务已创建，任务ID: {task_id}")
    logger.info(f"开始轮询任务状态，最长等待时间: {max_retries} 秒")
    
    while retry_count < max_retries:
        try:
            status_response = requests.get(
                f'https://ark.cn-beijing.volces.com/api/v3/contents/generations/tasks/{task_id}',
                headers=headers
            )
            status_response.raise_for_status()
            data = status_response.json()
            
            # 每隔30秒输出一次进度
            if retry_count - last_progress_log >= 15:  # 15 * 2秒 = 30秒
                logger.info(f"视频生成进行中... 已等待 {retry_count * 2} 秒，正在轮询状态")
                last_progress_log = retry_count
            
            if data.get('error'):
                raise Exception(
                    f"视频生成失败: status_code={data.get('error', {}).get('status_code')}, "
                    f"message={data.get('error', {}).get('message')}"
                )
            
            status = data.get('status')
            
            if status == 'cancelled':
                logger.warning(f"视频生成任务被取消: {task_id}")
                return VideoGenerationOutput(
                    video_url="",
                    video_data=data
                )
            elif status == 'failed':
                error_detail = data.get('error', {})
                logger.error(f"视频生成失败: {error_detail}")
                raise Exception(f"视频生成失败: {data}")
            elif status in ['queued', 'running']:
                # 视频生成中，等待2秒后轮询状态
                time.sleep(2)
                retry_count += 1
                continue
            elif status == 'succeeded':
                logger.info(f"视频生成成功！任务ID: {task_id}")
                video_url = data.get('content', {}).get('video_url', '')
                return VideoGenerationOutput(
                    video_url=video_url,
                    video_data=data
                )
            else:
                raise Exception(f"视频生成状态未知: {status}")
                
        except requests.exceptions.RequestException as e:
            logger.error(f"网络请求失败: {e}")
            raise Exception(f"网络请求失败: {e}")
        except Exception as e:
            logger.error(f"视频生成状态轮询失败: {e}")
            raise Exception(f"视频生成状态轮询失败: {e}")
    
    # 超时处理
    error_msg = f"视频生成超时，已等待 {max_retries} 秒（{max_retries // 60} 分钟）。任务ID: {task_id}"
    logger.error(error_msg)
    raise Exception(error_msg)
