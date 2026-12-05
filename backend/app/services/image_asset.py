"""影像档案领域服务：登记采集图像的视角、合规标记与访问权限。

- 同一藏品的同一视角可并存多份图像（合规母版、仅供预览的缩略图等）。
- 出处（采集设备+采集日期）在登记后保持可查；设备之后停用不抹掉停用前已形成的出处。
"""
from __future__ import annotations

from app.services.base import BaseModuleService


class ImageAssetService(BaseModuleService):
    MODULE = "image_asset"
    ENTITY = "影像档案"
    OPERATION_TERM = "登记图像"
    ACTION_HOLD = None
    LIST_FIELDS = ["关联藏品", "采集计划", "视角", "图像级别", "合规标记", "采集设备",
                   "采集日期", "存储路径", "访问权限", "证明材料", "备注说明"]
    REQUIRED_FIELDS = ["关联藏品", "视角", "图像级别"]
    STATUS_ORDER = ["待核验", "可用", "已刊用", "已下线"]
    ACTION_RULES = {"核验合规": "可用", "标记刊用": "已刊用", "下线处理": "已下线"}
    NEGATIVE_ACTIONS = ["下线处理"]

    def _run_action(self, entry_id, action):
        entry, message = super()._run_action(entry_id, action)
        if entry is not None:
            # 仅待核验的图像算待处理；可用/已刊用/已下线都不是待办。
            entry["pending"] = entry.get("status") == "待核验"
        return entry, message
