"""复拍申请领域服务：研究方按用途和所需视角申请复拍领取。

业务规则：
- 幂等：同一采集计划、同一视角的补拍未确认前，重复申请并入既有待处理申请，
  不产生针对同一视角的重复待拍。
- 核对交付：在同一笔申请上核对新到图像的证明（视角与权限），若已有符合用途的
  可用图，则交付该图并解除原开柜预约；否则保留待领取，仍可继续领取。
"""
from __future__ import annotations

from typing import Any

from app.services.base import BaseModuleService
from app.store import store

OPEN_STATUSES = ("待领取", "已领取")


class ReshootRequestService(BaseModuleService):
    MODULE = "reshoot_request"
    ENTITY = "复拍申请"
    OPERATION_TERM = "申请复拍"
    ACTION_HOLD = None
    LIST_FIELDS = ["申请人", "用途目的", "所需视角", "关联藏品", "关联计划",
                   "开柜时段", "预约状态", "交付图像", "关联成果", "备注说明"]
    REQUIRED_FIELDS = ["申请人", "用途目的", "所需视角", "关联藏品"]
    STATUS_ORDER = ["待领取", "已领取", "已解除", "已完成"]
    ACTION_RULES = {"领取复拍": "已领取", "解除预约": "已解除"}
    NEGATIVE_ACTIONS = []

    def _create_entry(self, values: dict[str, Any]):
        missing = [
            field for field in self.REQUIRED_FIELDS
            if not str(values.get(field) or "").strip()
        ]
        if missing:
            return None, missing, None
        plan = str(values.get("关联计划") or "").strip()
        view = str(values.get("所需视角") or "").strip()
        artifact = str(values.get("关联藏品") or "").strip()
        for row in store.rows(self.MODULE):
            if (row.get("status") in OPEN_STATUSES
                    and str(row.get("关联计划", "")).strip() == plan
                    and str(row.get("所需视角", "")).strip() == view
                    and str(row.get("关联藏品", "")).strip() == artifact):
                return row, [], (
                    f"同一采集计划的{view}视角补拍尚未确认，"
                    f"已并入待处理申请#{row['id']}，未重复登记"
                )
        entry, _, _ = super()._create_entry(values)
        if entry is not None and not str(entry.get("预约状态") or "").strip():
            entry["预约状态"] = "待开柜"
        return entry, [], None

    def _run_action(self, entry_id: int, action: str):
        if action == "核对交付":
            return self._reconcile_delivery(entry_id)
        entry, message = super()._run_action(entry_id, action)
        if entry is not None and action == "解除预约":
            entry["预约状态"] = "已解除"
            entry["pending"] = False
            message = f"复拍申请已解除预约，原开柜时段「{entry.get('开柜时段', '')}」已释放"
        elif entry is not None and action == "领取复拍":
            entry["预约状态"] = "待开柜"
        return entry, message

    def _reconcile_delivery(self, entry_id: int):
        """在同一笔申请上让新图证明到达与人员出发相遇，核对交付与开柜预约。"""
        entry = store.find(self.MODULE, entry_id)
        if entry is None:
            return None, f"{self.ENTITY} {entry_id} 不存在或已归档"
        if entry.get("status") not in OPEN_STATUSES:
            return None, f"申请#{entry_id}当前状态为{entry.get('status')}，无需核对交付"
        artifact = str(entry.get("关联藏品", ""))
        view = str(entry.get("所需视角", ""))
        purpose = str(entry.get("用途目的", ""))
        usable = [
            img for img in store.rows("image_asset")
            if self._image_usable(img, artifact=artifact, view=view, purpose=purpose)
        ]
        if not usable:
            entry["预约状态"] = "待开柜"
            return entry, "暂无符合用途与权限的可用图，仍需按原开柜预约领取复拍"
        # 作者只指定用途和视角，未选定图：取采集日期最新的可用图（迟到的新图优先）。
        usable.sort(key=lambda img: str(img.get("采集日期", "")), reverse=True)
        chosen = usable[0]
        entry["交付图像"] = (
            f"影像#{chosen['id']}（{chosen.get('视角', '')}·{chosen.get('图像级别', '')}"
            f"·{chosen.get('采集日期', '')}）"
        )
        entry["预约状态"] = "已解除（新图已到，无需开柜）"
        entry["status"] = "已完成"
        entry["pending"] = False
        target = str(entry.get("关联成果") or "").strip() or "关联成果"
        return entry, (
            f"新图证明到达与领取相遇：{entry['交付图像']}已交付{target}，"
            f"原开柜预约已解除"
        )

    @staticmethod
    def _image_usable(img: dict[str, Any], *, artifact: str, view: str, purpose: str) -> bool:
        if img.get("status") not in ("可用", "已刊用"):
            return False
        if img.get("合规标记") != "合规" or img.get("图像级别") != "母版":
            return False
        if str(img.get("视角", "")) != view:
            return False
        if artifact and artifact not in str(img.get("关联藏品", "")):
            return False
        if "刊用" in purpose:
            # 刊用须权限可查：有证明材料，或此前已刊用留下记录。
            if not (str(img.get("证明材料", "")).strip() or img.get("status") == "已刊用"):
                return False
        return True
