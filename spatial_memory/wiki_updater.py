import json
import os
import time

from .io import ensure_dir, read_text, write_text


class SpatialWikiUpdater:
    def __init__(self, wiki_dir: str, llm_client):
        self.wiki_dir = wiki_dir
        self.llm = llm_client

    def update_all(self, map_state: dict, objects: list = None):
        self.update_map_overview(map_state, objects or [])

        for region in map_state.get("regions", []):
            self.update_region_page(region)

        for obj in (objects or []):
            self.update_object_page(obj)

    def update_map_overview(self, map_state: dict, objects: list = None):
        path = os.path.join(self.wiki_dir, "map_overview.md")
        old_page = read_text(path, default="")

        prompt = self._build_map_overview_prompt(
            old_page=old_page,
            map_state=map_state,
            objects=objects or [],
        )

        new_page = self.llm.complete(prompt)
        write_text(path, new_page)

    def update_region_page(self, region_state: dict):
        regions_dir = os.path.join(self.wiki_dir, "regions")
        ensure_dir(regions_dir)

        region_id = region_state["id"]
        path = os.path.join(regions_dir, f"{region_id}.md")

        old_page = read_text(path, default="")

        prompt = self._build_region_prompt(
            old_page=old_page,
            region_state=region_state,
        )

        new_page = self.llm.complete(prompt)
        write_text(path, new_page)

    def update_object_page(self, object_state: dict):
        objects_dir = os.path.join(self.wiki_dir, "objects")
        ensure_dir(objects_dir)

        object_id = object_state["id"]
        path = os.path.join(objects_dir, f"{object_id}.md")

        old_page = read_text(path, default="")

        prompt = self._build_object_prompt(
            old_page=old_page,
            object_state=object_state,
        )

        new_page = self.llm.complete(prompt)
        write_text(path, new_page)

    def _build_map_overview_prompt(self, old_page: str, map_state: dict, objects: list = None) -> str:
        objects_summary = json.dumps(objects or [], ensure_ascii=False, indent=2) if objects else "[]"
        return f"""
你正在为机器人或智能体维护一个持久的空间记忆Wiki。

任务：更新全局地图概览页面。

规则：
- 仅使用提供的结构化状态信息，不要虚构。
- 仅在旧信息仍然与新状态一致时保留。
- 将不确定的事实标记为不确定。
- 保持页面简洁，对未来导航和规划有用。
- 使用中文输出，仅返回Markdown格式。

旧页面：
{old_page}

新的结构化地图状态：
{json.dumps(map_state, ensure_ascii=False, indent=2)}

检测到的物体列表：
{objects_summary}

当前时间戳：{time.time()}
"""

    def _build_region_prompt(self, old_page: str, region_state: dict) -> str:
        return f"""
你正在为机器人或智能体维护一个持久的空间记忆Wiki。

任务：更新单个区域页面。

规则：
- 仅使用提供的区域状态信息，不要虚构。
- 提供边界框、质心、源帧和不确定性信息（如果有）。
- 仅在旧信息仍然一致时保留。
- 保持页面对空间推理和导航有用。
- 使用中文输出，仅返回Markdown格式。

旧区域页面：
{old_page}

新的区域状态：
{json.dumps(region_state, ensure_ascii=False, indent=2)}
"""

    def _build_object_prompt(self, old_page: str, object_state: dict) -> str:
        return f"""
你正在为机器人或智能体维护一个持久的空间记忆Wiki。

任务：更新单个物体页面。

规则：
- 仅使用提供的物体状态信息，不要虚构属性。
- 提供位置、置信度和最后出现信息（如果有）。
- 使用中文输出，仅返回Markdown格式。

旧物体页面：
{old_page}

新的物体状态：
{json.dumps(object_state, ensure_ascii=False, indent=2)}
"""