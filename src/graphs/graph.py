from langgraph.graph import StateGraph, END
from graphs.state import (
    GlobalState,
    GraphInput,
    GraphOutput
)
from graphs.nodes.video_generation_node import video_generation_node

# 创建状态图，指定工作流的入参和出参
builder = StateGraph(GlobalState, input_schema=GraphInput, output_schema=GraphOutput)

# 添加视频生成节点
builder.add_node("video_generation", video_generation_node)

# 设置入口点
builder.set_entry_point("video_generation")

# 添加边，视频生成后直接结束
builder.add_edge("video_generation", END)

# 编译图
main_graph = builder.compile()
