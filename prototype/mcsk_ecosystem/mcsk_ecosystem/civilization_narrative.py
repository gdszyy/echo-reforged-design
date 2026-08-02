"""Subject-safe Chinese narration for the civilization vertical slice.

This module is deliberately read-only.  It translates recorded physical and
actor-private events, but it never turns custody into entitlement, a private
version into shared truth, an expectation into knowledge, or a preparation
into an action.  Subject visibility is defined here once for direct narrative
consumers (Web, audit and experiment reports).
"""

from __future__ import annotations

import json
from typing import Any, Mapping, Sequence

from .canonical import sha256_json
from .errors import NarrativeEvidenceError


CIVILIZATION_WORLD_STORY_KINDS = frozenset(
    {
        "physical_object_seeded",
        "physical_space_seeded",
        "physical_actor_seeded",
        "object_relocated",
        "object_state_changed",
        "actor_space_changed",
        "body_block_changed",
        "action_settled",
    }
)

CIVILIZATION_NARRATIVE_KINDS = frozenset(
    {
        *CIVILIZATION_WORLD_STORY_KINDS,
        "observation_recorded",
        "interpretation_formed",
        "practice_memory_recorded",
        "practice_memory_revised",
        "practice_memory_forgotten",
        "claim_version_recorded",
        "response_expectation_recorded",
        "action_prepared",
        "stance_recorded",
        "decision_boundary_opened",
        "world_initialized",
        "actor_profile_seeded",
        "actor_moved",
        "candidates_generated",
        "candidate_selected",
        "action_attempted",
        "signal_emitted",
        "signal_arrived",
        "current_q_received",
    }
)

_CUE_ZH = {
    "object_access": "接触或取放物体",
    "object_return": "归还或重新放置物体",
    "object_response": "对物体接触作出响应",
    "container_access": "操作容器开合",
    "object_lock": "锁定物体",
    "object_unlock": "解锁物体",
    "body_block": "以身体阻拦通路",
    "body_unblock": "移开阻拦通路的身体",
    "space_entry": "进入空间",
    "space_exit": "离开空间",
    "travel": "移动到另一地点",
    "signal_response": "回应物理信号",
    "expression": "公开产生物理表达",
    "remain": "留在当前位置",
}

_OPERATION_ZH = {
    "remain": "留在原位",
    "emit_signal": "发出物理信号",
    "pick_up_object": "拿起并携带物体",
    "place_object": "把所持物体放到可达位置",
    "open_object": "打开物体",
    "close_object": "关闭物体",
    "lock_object": "用匹配钥匙锁定物体",
    "unlock_object": "用匹配钥匙解锁物体",
    "enter_space": "穿过入口进入空间",
    "exit_space": "穿过入口离开空间",
    "move_location": "沿相邻路径移动身体",
    "set_body_block": "把身体置于通路上",
    "clear_body_block": "把身体移出通路",
}

_STANCE_ZH = {
    "support": "支持",
    "oppose": "反对",
    "uncertain": "不确定",
    "instrumental": "策略性",
}

_LOCATION_KIND_ZH = {
    "carried_by_actor": "由主体实际携带",
    "inside_object": "位于物体内部",
    "inside_space": "位于空间内部",
    "at_location": "位于地点",
}

_OBJECT_ZH = {
    "object:travelling-bag": "防水随身袋",
    "object:carved-keepsake": "雕刻纪念物",
    "object:cedar-door": "雪松屋门",
    "object:cedar-key": "雪松屋门钥匙",
    "object:cedar-chest": "雪松储物箱",
    "object:stored-lantern": "离身存放的铜提灯",
    "object:entry-record": "住处出入记录",
    "object:response-record": "物品应对炭笔记录",
    "object:keepsake-response-record": "手绘保管提示",
    "object:mine-gate": "矿井木门",
    "object:mine-warning-mark": "矿区红色警示柱",
    "object:mine-bell": "矿区门槛警示铃",
}

_SPACE_ZH = {
    "space:cedar-house": "雪松屋内",
    "space:mine-chamber": "已开采矿室",
}

_LOCATION_ZH = {
    "settlement": "聚居地",
    "field": "田野",
    "mine": "矿区",
    "river": "河岸",
    "outpost": "前哨",
}

_OBJECT_KIND_ZH = {
    "item": "普通物品",
    "container": "容器",
    "portal": "出入口",
    "record": "实物记录",
    "marker": "物理标记",
    "fixture": "固定设施",
}

_PERCEPTION_ZH = {
    "direct_practice_source_contact": "直接接触实践来源",
    "direct_target_inspection": "直接检查目标",
    "observed_concrete_response": "观察具体响应",
    "current_physical_situation": "观察当前物理情境",
    "controlled-sensor": "受控感知",
}

_SOURCE_KIND_ZH = {
    "record": "实物记录",
    "physical_mark": "物理标记",
    "telling": "实际收到的讲述或信号",
    "demonstration": "实际观察到的示范",
    "past_event": "实际观察到的过去事件",
}

_COPY_ZH = {
    "literal-copy": "按当时理解照原样复制",
    "altered-copy": "带有误解或改动的复制",
}

_MODE_ZH = {
    "follow": "遵循本人记住的版本",
    "ask": "先询问",
    "modify": "修改后尝试",
    "violate": "不按所知版本行动",
    "oppose": "公开反对",
    "ignore": "忽略",
    "strategic": "因预期响应而策略性照做",
    "express": "作出公开物理表达",
}

_PHYSICAL_FORM_ZH = {
    "ring-threshold-bell": "在门槛前敲响警示铃",
    "one-long-ring-threshold-bell": "在门槛前敲出一次长铃声",
    "open-hand-and-one-nod": "摊开手并点头一次",
    "open-palm-response": "摊开手掌作出回应",
    "open-palm-and-step-aside": "摊开手掌并让开通路",
    "open-hand-object-response": "摊开手对物品相关行动作出回应",
}

_DOMAIN_ZH = {
    "practice_expression": "实践表达",
    "observed_signal_copy": "对所见信号的复制",
    "entry_response": "对进入请求的回应",
    "concrete_response": "具体回应",
    "concrete_object_response": "对物品行动的具体回应",
    "public_opposition": "公开反对",
    "inquiry": "询问",
    "physical_expression": "物理表达",
    "support": "支持性协作信号",
}

_REASON_ZH = {
    "physical-preconditions-met": "执行所需的物理条件满足",
    "body-blocked": "有人以身体挡住物品访问路径",
    "portal-body-blocked": "有人以身体挡住入口",
    "portal-physically-locked": "入口的物理锁已经扣上",
    "portal-physically-closed": "入口处于关闭状态",
    "container-locked": "容器的物理锁已经扣上",
    "container-closed": "容器处于关闭状态",
    "body-capacity-insufficient": "随身总负载超过身体容量",
    "object-not-in-physical-reach": "物体不在身体可及范围内",
}

_ACCESS_REASON_ZH = {
    "object-in-physical-reach": "物体在身体可及范围内",
    **_REASON_ZH,
}

_RECORD_KEY_ZH = {
    "control": "控制主张",
    "basis": "本人写下的根据",
    "physical_response": "预期的实际响应",
    "private_marker": "私人标记",
}

_RECORD_VALUE_ZH = {
    "exclusive-use": "排他使用",
    "shared-use": "共同使用",
    "carried-and-kept": "曾随身携带并保存",
    "carried-and-maintained": "曾随身携带并维护",
    "reachable-object": "当时能够实际接触",
    "stored-and-maintained": "曾存放并维护",
    "found-unheld": "发现时无人随身持有",
    "entered-through-open-door": "曾从打开的门实际进入",
    "reachable-without-holder-consent": "当时能够接触且未取得保管者同意",
    "refused_cooperation": "他人拒绝协作",
    "body_block": "他人以身体阻拦",
    "locked_portal": "入口被实际锁上",
}


def _actor_text(value: Any) -> str:
    text = str(value or "")
    if text.startswith("p") and text[1:].isdigit():
        return f"居民 {int(text[1:]) + 1:02d}"
    if text == "system:world":
        return "世界系统"
    if text == "system:clock":
        return "时间系统"
    return "未注明人物" if not text else text


def _object_text(value: Any) -> str:
    return _OBJECT_ZH.get(str(value), "一件已记录物体")


def _space_text(value: Any) -> str:
    return _SPACE_ZH.get(str(value), "一个已记录空间")


def _location_id_text(value: Any) -> str:
    return _LOCATION_ZH.get(str(value), "一个已记录地点")


def _physical_form_text(value: Any) -> str:
    text = str(value or "")
    if text in _PHYSICAL_FORM_ZH:
        return _PHYSICAL_FORM_ZH[text]
    if text.startswith("question-gesture-toward-"):
        return "朝目标作出询问手势"
    if text.startswith("head-shake-and-spoken-objection-at-"):
        return "摇头并当面提出反对"
    if text.startswith("altered-"):
        return f"经改动的{_physical_form_text(text.removeprefix('altered-'))}"
    return "一种可被现场感知的声音、身体或物体信号"


def _scalar_text(value: Any) -> str:
    if isinstance(value, bool):
        return "是" if value else "否"
    if isinstance(value, (str, int, float, bool)) or value is None:
        return json.dumps(value, ensure_ascii=False, sort_keys=True, allow_nan=False)
    return f"内容承诺#{sha256_json(value)[:12]}"


def _record_text(value: Any) -> str:
    """Render a record as attributed data, never as an endorsed proposition."""

    if not isinstance(value, Mapping):
        return _scalar_text(value)
    parts: list[str] = []
    for key in sorted(value):
        item = value[key]
        if isinstance(item, (str, int, float, bool)) or item is None:
            label = _RECORD_KEY_ZH.get(str(key), "本人记录的字段")
            rendered = _RECORD_VALUE_ZH.get(str(item), _scalar_text(item))
            parts.append(f"{label}为“{rendered}”")
        else:
            parts.append(f"{key}=内容承诺#{sha256_json(item)[:10]}")
    return "，".join(parts) if parts else "空记录"


def _target_text(value: Any) -> str:
    if not isinstance(value, Mapping):
        return "未细分目标"
    kind = value.get("kind")
    target_id = value.get("id", value.get("target_id"))
    if kind == "object":
        return _object_text(target_id)
    if kind == "space":
        return _space_text(target_id)
    if kind == "signal":
        return "一个实际信号"
    cue = _CUE_ZH.get(str(kind), "一项当前行动")
    if isinstance(target_id, str) and target_id.startswith("object:"):
        return f"{cue}：{_object_text(target_id)}"
    if isinstance(target_id, str) and target_id.startswith("space:"):
        return f"{cue}：{_space_text(target_id)}"
    return cue


def _location_text(value: Any) -> str:
    if not isinstance(value, Mapping):
        return "位置未记录"
    kind = value.get("kind")
    target_id = value.get("id")
    if kind == "carried_by_actor":
        return f"由{_actor_text(target_id)}实际携带"
    if kind == "inside_object":
        return f"位于{_object_text(target_id)}内部"
    if kind == "inside_space":
        return f"位于{_space_text(target_id)}内部"
    if kind == "at_location":
        return f"位于{_location_id_text(target_id)}"
    return "位置已记录但未细分"


def _operation_text(value: Any) -> str:
    if isinstance(value, Mapping):
        operation = value.get("operation", value.get("prepared_mode"))
    else:
        operation = value
    if operation is None:
        return "未细分操作"
    text = str(operation)
    if text in _MODE_ZH:
        return _MODE_ZH[text]
    if text.startswith("attempt-"):
        text = text.removeprefix("attempt-").replace("-", "_")
    return _OPERATION_ZH.get(text, "一项已记录的物理操作")


def is_subject_safe_participant(event: Mapping[str, Any], viewer_id: str) -> bool:
    """Whether a non-private event payload is safe to expose directly.

    Account involvement alone is intentionally insufficient: a transfer into
    the viewer's account may contain a source identity the viewer never
    perceived.  Such a world fact can be cited only through the viewer's own
    observation record and projection-safe drill-down.
    """

    if event.get("actor_id") == viewer_id:
        return True
    payload = event.get("payload")
    if not isinstance(payload, Mapping):
        return False
    if payload.get("actor_id") == viewer_id:
        return True
    born = payload.get("actor")
    if isinstance(born, Mapping) and born.get("actor_id") == viewer_id:
        return True
    return (
        event.get("kind") == "signal_arrived"
        and payload.get("recipient_actor_id") == viewer_id
    )


def subject_event_visibility(
    events: Sequence[Mapping[str, Any]], viewer_id: str, as_of_tick: int
) -> tuple[dict[str, str], dict[str, Mapping[str, Any]]]:
    """Return the authoritative subject boundary for narrative consumers.

    Observed world facts are evidence-only: their raw payload must not become
    a subject-facing sentence.  Only the owner's private records and a narrow
    set of subject-safe participant facts may be narrated directly.
    """

    if not isinstance(viewer_id, str) or not viewer_id:
        raise NarrativeEvidenceError("viewer_id must be a non-empty string")
    if not isinstance(as_of_tick, int) or isinstance(as_of_tick, bool) or as_of_tick < 0:
        raise NarrativeEvidenceError("as_of_tick must be a non-negative integer")
    by_id = {event["event_id"]: event for event in events}
    visible: dict[str, str] = {}
    observations: list[Mapping[str, Any]] = []
    for event in events:
        if event["tick"] > as_of_tick:
            continue
        if event["scope"] == "private":
            if event["owner_actor_id"] == viewer_id:
                visible[event["event_id"]] = "subject_record"
                if event["kind"] == "observation_recorded":
                    observations.append(event)
        elif is_subject_safe_participant(event, viewer_id):
            visible[event["event_id"]] = "participant_record"

    for observation in observations:
        observed_ids = observation["payload"].get("observed_event_ids")
        if not isinstance(observed_ids, list) or not observed_ids or any(
            not isinstance(item, str) or not item for item in observed_ids
        ):
            raise NarrativeEvidenceError(
                f"observation has no valid observed_event_ids: {observation['event_id']}"
            )
        for observed_id in observed_ids:
            observed = by_id.get(observed_id)
            if observed is None:
                raise NarrativeEvidenceError(
                    f"observation references unknown evidence: {observed_id}"
                )
            if observed["scope"] != "world":
                raise NarrativeEvidenceError(
                    f"observation cannot acquire non-world evidence: {observed_id}"
                )
            if (
                observed["tick"] > observation["tick"]
                or observed["sequence"] >= observation["sequence"]
                or observed_id not in observation["parent_event_ids"]
            ):
                raise NarrativeEvidenceError(
                    f"observation contains future or ungrounded evidence: {observed_id}"
                )
            visible.setdefault(observed_id, "observed_world_fact")
    return visible, by_id


def subject_story_primary_allowed(visibility_mode: str) -> bool:
    """Observed world facts are evidence nodes, never raw subject prose."""

    return visibility_mode in {"subject_record", "participant_record"}


def _render_object_seed(event: Mapping[str, Any]) -> str:
    payload = event["payload"]
    item = payload.get("object", {})
    if not isinstance(item, Mapping):
        return f"第 {event['tick']} 时刻，账本记录了一条物体初始物理事实。"
    state_bits = [
        _location_text(item.get("location")),
        f"实际保管者为 {_actor_text(item.get('custodian_actor_id')) if item.get('custodian_actor_id') else '未指定'}",
        f"质量 {item.get('mass_u64')}、容量 {item.get('capacity_u64')}",
    ]
    if item.get("open") is not None:
        state_bits.append("处于打开状态" if item.get("open") else "处于关闭状态")
    if item.get("locked") is not None:
        state_bits.append("物理锁已锁定" if item.get("locked") else "物理锁未锁定")
    marks = item.get("mark_tokens")
    if isinstance(marks, list) and marks:
        state_bits.append(f"带有 {len(marks)} 个可见痕迹标记")
    return (
        f"第 {event['tick']} 时刻，{_object_text(item.get('object_id'))}作为"
        f"{_OBJECT_KIND_ZH.get(str(item.get('object_kind')), '已记录物体')}进入世界时的物理状态为：{'；'.join(state_bits)}。"
        "这条物理记录本身不赋予访问权限。"
    )


def _render_space_seed(event: Mapping[str, Any]) -> str:
    payload = event["payload"]
    space = payload.get("space", {})
    if not isinstance(space, Mapping):
        return f"第 {event['tick']} 时刻，账本记录了一条空间初始物理事实。"
    return (
        f"第 {event['tick']} 时刻，{_space_text(space.get('space_id'))}被记录在"
        f"{_location_id_text(space.get('parent_location_id'))}，实际出入口是{_object_text(space.get('portal_object_id'))}，物理容量为 "
        f"{space.get('capacity_u64')}。这条公开初态不列出空间内人物。"
        "这条空间记录不声明任何主体拥有排他权。"
    )


def _render_observation(event: Mapping[str, Any]) -> str:
    payload = event["payload"]
    observed = payload.get("observed_event_ids", [])
    count = len(observed) if isinstance(observed, list) else 0
    projection = payload.get("projection", {})
    details: list[str] = []
    if isinstance(projection, Mapping):
        target = projection.get("target") or projection.get("cue")
        if isinstance(target, Mapping):
            details.append(f"当前目标为 {_target_text(target)}")
        if "physically_accessible" in projection:
            details.append(
                "目标在身体可及范围内" if projection.get("physically_accessible") else "目标不在身体可及范围内"
            )
        if projection.get("access_reason") is not None:
            details.append(
                f"物理可达性记录为{_ACCESS_REASON_ZH.get(str(projection.get('access_reason')), '一项已记录的物理条件')}"
            )
        if projection.get("source_kind") is not None:
            details.append(
                f"所接触来源是{_SOURCE_KIND_ZH.get(str(projection.get('source_kind')), '一种实际可接触介质')}"
            )
        signal = projection.get("current_signal")
        if isinstance(signal, Mapping):
            details.append(f"当前可感知信号是{_physical_form_text(signal.get('physical_form'))}")
            if signal.get("source_identity_visible") is True:
                details.append(f"可辨认来源是{_actor_text(signal.get('perceived_source_actor_id'))}")
    suffix = f"；{'；'.join(details)}" if details else ""
    return (
        f"第 {event['tick']} 时刻，{_actor_text(event['actor_id'])}通过"
        f"{_PERCEPTION_ZH.get(str(payload.get('perception_mode')), '已记录的感知方式')}"
        f"记录了 {count} 条实际观察{suffix}。句子只复述该主体的观察投影，不展开未感知的世界字段。"
    )


def _render_interpretation(event: Mapping[str, Any]) -> str:
    payload = event["payload"]
    actor = _actor_text(event["actor_id"])
    fragment = payload.get("practice_interpretation")
    if isinstance(fragment, Mapping):
        return (
            f"第 {event['tick']} 时刻，{actor}把刚才观察到的来源解释为一个私人实践片段：情境是"
            f"{_target_text(fragment.get('cue'))}，拟复用的普通操作是"
            f"{_operation_text(fragment.get('operation_template'))}，本人形成的是"
            f"{_COPY_ZH.get(str(fragment.get('interpretation_variant')), '一个私人复制版本')}。这是{actor}的解释，不是全体共享规则。"
        )
    if isinstance(payload.get("interpreted_target"), Mapping):
        return (
            f"第 {event['tick']} 时刻，{actor}根据本地接触，对{_target_text(payload['interpreted_target'])}"
            "形成了一份私人解释；该解释不改变目标的物理状态。"
        )
    if isinstance(payload.get("interpreted_response"), Mapping):
        return (
            f"第 {event['tick']} 时刻，{actor}将已观察到的具体响应解释为“"
            f"{_record_text(payload['interpreted_response'])}”。这是解释，不是对未来的保证。"
        )
    if isinstance(payload.get("interpreted_cue"), Mapping):
        return (
            f"第 {event['tick']} 时刻，{actor}把当前物理情境解释为"
            f"{_target_text(payload['interpreted_cue'])}，记录的不确定度为 {payload.get('uncertainty_u64')}。"
        )
    return f"第 {event['tick']} 时刻，{actor}根据其观察记录形成了一份私人解释。"


def _render_practice_memory(event: Mapping[str, Any]) -> str:
    payload = event["payload"]
    actor = _actor_text(event["actor_id"])
    fragment = payload.get("fragment", {})
    if not isinstance(fragment, Mapping):
        fragment = {}
    if event["kind"] == "practice_memory_forgotten":
        return (
            f"第 {event['tick']} 时刻，{actor}的一条私人实践片段在经过"
            f"{payload.get('elapsed_ticks')}个时刻后被标记为遗忘；它此后不能再向候选集贡献操作。"
        )
    action = "首次保留" if event["kind"] == "practice_memory_recorded" else "修订"
    prior = "" if event["kind"] == "practice_memory_recorded" else "，替代本人先前保存的版本"
    response_id = payload.get("revision_response_event_id")
    response = (
        "；本次修订还直接引用了后来实际观察到的他人响应"
        if response_id is not None and response_id in event["parent_event_ids"]
        else ""
    )
    return (
        f"第 {event['tick']} 时刻，{actor}在私人记忆中{action}一条实践片段{prior}："
        f"来源是{_SOURCE_KIND_ZH.get(str(fragment.get('source_kind')), '实际接触的来源')}，情境是{_target_text(fragment.get('cue'))}，"
        f"可贡献的普通操作为 {_operation_text(fragment.get('operation_template'))}，确信度记录为 "
        f"{fragment.get('certainty_u64')}{response}。该记忆只属于{actor}，不会自动强制选择。"
    )


def render_civilization_event(
    event: Mapping[str, Any], *, viewer_id: str | None
) -> str | None:
    """Return canonical Chinese prose for a civilization event, if covered."""

    kind = event["kind"]
    if kind not in CIVILIZATION_NARRATIVE_KINDS:
        return None
    tick = event["tick"]
    actor = _actor_text(event["actor_id"])
    payload = event["payload"]
    if kind == "world_initialized":
        if not isinstance(payload.get("objects"), list) or not isinstance(payload.get("spaces"), list):
            return None
        return (
            f"第 {tick} 时刻，世界开始记录 {len(payload.get('actors', []))} 位人物、"
            f"{len(payload.get('locations', []))} 个公共地点、{len(payload['objects'])} 件实体物品和"
            f"{len(payload['spaces'])} 个可进入空间。后续社会识别只从实际事件链只读产生。"
        )
    if kind == "actor_profile_seeded":
        return (
            f"记录开始时，{actor}获得了一份由其物理初态直接派生并保持稳定的私人决策特征；"
            "这些可追溯特征只描述此人的差异，不构成共享规则或共同真相。"
        )
    if kind == "physical_object_seeded":
        return _render_object_seed(event)
    if kind == "physical_space_seeded":
        return _render_space_seed(event)
    if kind == "physical_actor_seeded":
        seeded = payload.get("actor", {})
        location = _location_id_text(seeded.get("location_id"))
        enclosure = (
            f"，身体位于{_space_text(seeded.get('space_id'))}内"
            if seeded.get("space_id") is not None
            else "，身体位于公共空间"
        )
        return (
            f"第 {tick} 时刻，{_actor_text(seeded.get('actor_id'))}的初始身体位置记录为"
            f"{location}{enclosure}。这只是可观察的物理初态。"
        )
    if kind == "decision_boundary_opened":
        if not str(payload.get("decision_id", "")).startswith("civilization-decision:"):
            return None
        return f"第 {tick} 时刻，{actor}进入了一次形成普通候选并作出选择的决策时点。"
    if kind == "object_relocated":
        if viewer_id is not None:
            return (
                f"第 {tick} 时刻，{actor}实际移动了{_object_text(payload.get('object_id'))}：从"
                f"“{_location_text(payload.get('before_location'))}”变为“{_location_text(payload.get('after_location'))}”；"
                f"可见的实际持有者从{_actor_text(payload.get('before_holder_actor_id')) if payload.get('before_holder_actor_id') else '无人'}变为"
                f"{_actor_text(payload.get('after_holder_actor_id')) if payload.get('after_holder_actor_id') else '无人'}。"
                "人物视角不据此展开未被观察投影传递的账本保管信息，也不推断权利归属。"
            )
        return (
            f"第 {tick} 时刻，{actor}实际移动了{_object_text(payload.get('object_id'))}：从"
            f"“{_location_text(payload.get('before_location'))}”变为“{_location_text(payload.get('after_location'))}”；"
            f"实际持有者从{_actor_text(payload.get('before_holder_actor_id')) if payload.get('before_holder_actor_id') else '无人'}变为"
            f"{_actor_text(payload.get('after_holder_actor_id')) if payload.get('after_holder_actor_id') else '无人'}，账本保管者从"
            f"{_actor_text(payload.get('before_custodian_actor_id')) if payload.get('before_custodian_actor_id') else '未指定'}变为"
            f"{_actor_text(payload.get('after_custodian_actor_id')) if payload.get('after_custodian_actor_id') else '未指定'}。这只陈述物理持有和保管变化。"
        )
    if kind == "object_state_changed":
        field = "打开状态" if payload.get("field") == "open" else "物理锁状态"
        return (
            f"第 {tick} 时刻，{actor}把{_object_text(payload.get('object_id'))}的{field}从"
            f"{_scalar_text(payload.get('before'))} 改为 {_scalar_text(payload.get('after'))}。"
            "只有这项物理状态能够直接影响后续可达性。"
        )
    if kind == "actor_space_changed":
        if payload.get("to_space_id") is not None:
            movement = f"从空间外进入{_space_text(payload.get('to_space_id'))}"
        else:
            movement = f"从{_space_text(payload.get('from_space_id'))}离开到空间外"
        return (
            f"第 {tick} 时刻，{_actor_text(payload.get('actor_id', event['actor_id']))}通过物理入口"
            f"{_object_text(payload.get('via_portal_object_id'))}{movement}。这条记录不推断是否获得社会许可。"
        )
    if kind == "actor_moved":
        return (
            f"第 {tick} 时刻，{_actor_text(payload.get('actor_id', event['actor_id']))}沿实际相邻路径从"
            f"{_location_id_text(payload.get('from_location_id'))}移动到"
            f"{_location_id_text(payload.get('to_location_id'))}。这条记录只说明身体位置改变。"
        )
    if kind == "body_block_changed":
        if payload.get("after_blocker_actor_id") is None:
            action = f"移开了原先阻拦{_object_text(payload.get('target_id'))}的身体"
        else:
            action = (
                f"把身体置于{_object_text(payload.get('target_id'))}的访问路径上；当前阻拦者是"
                f"{_actor_text(payload.get('after_blocker_actor_id'))}"
            )
        return f"第 {tick} 时刻，{actor}{action}。这是可造成硬阻止的身体事实。"
    if kind == "signal_emitted":
        recipient = _actor_text(payload.get("recipient_actor_id")) if payload.get("recipient_actor_id") else "现场未指定接收者"
        trace_count = len(payload.get("trace_tokens", [])) if isinstance(payload.get("trace_tokens", []), list) else 0
        return (
            f"第 {tick} 时刻，{actor}实际作出了“{_physical_form_text(payload.get('physical_form'))}”这一物理信号，"
            f"用途记录为{_DOMAIN_ZH.get(str(payload.get('operation_domain')), '一种具体现场表达')}，接收目标是{recipient}，"
            f"并携带 {trace_count} 个可见痕迹标记。此句只确认公开表达发生，不把它扩展为群体共识。"
        )
    if kind == "signal_arrived":
        if payload.get("source_identity_visible") is True:
            source = f"可辨认来源是{_actor_text(payload.get('perceived_source_actor_id'))}"
        else:
            source = "来源身份未被感知"
        return (
            f"第 {tick} 时刻，一个物理信号到达{_actor_text(payload.get('recipient_actor_id'))}；"
            f"可感知形态是“{_physical_form_text(payload.get('physical_form'))}”，{source}。"
        )
    if kind == "observation_recorded":
        return _render_observation(event)
    if kind == "interpretation_formed":
        return _render_interpretation(event)
    if kind in {"practice_memory_recorded", "practice_memory_revised", "practice_memory_forgotten"}:
        return _render_practice_memory(event)
    if kind == "claim_version_recorded":
        revision = "首次版本" if payload.get("revises_event_id") is None else "修订版本，替代本人先前的版本"
        return (
            f"第 {tick} 时刻，{actor}在自己的私人记录中为{_target_text(payload.get('target'))}写下主张的{revision}："
            f"“{_record_text(payload.get('claim'))}”。这只证明{actor}写下了这个版本；它不改变实际持有、保管或访问条件，也不代表其他主体同意。"
        )
    if kind == "response_expectation_recorded":
        revision = "首次记录" if payload.get("revises_event_id") is None else "修订先前记录"
        return (
            f"第 {tick} 时刻，{actor}针对{_target_text(payload.get('target'))}{revision}了一项私人响应预期："
            f"“{_record_text(payload.get('expected_response'))}”，确信度为 {payload.get('certainty_u64')}，"
            f"依据 {len(payload.get('evidence_event_ids', []))} 条已观察事件。预期不是他人知识、承诺或已经发生的响应。"
        )
    if kind == "action_prepared":
        operation = payload.get("operation", {})
        prepared_mode = operation.get("prepared_mode") if isinstance(operation, Mapping) else operation
        return (
            f"第 {tick} 时刻，{actor}私下准备在{_target_text(payload.get('target'))}情境中"
            f"{_MODE_ZH.get(str(prepared_mode), '采取一项普通候选行动')}；准备记录引用了 {len(payload.get('knowledge_event_ids', []))} 条本人已知事件，"
            f"响应预期{'已关联' if payload.get('expectation_event_id') else '未关联'}，私人立场"
            f"{'已关联' if payload.get('stance_event_id') else '未关联'}。准备不等于选择、尝试或公开支持。"
        )
    if kind == "stance_recorded":
        revision = "首次记录" if payload.get("revises_event_id") is None else "修订先前版本"
        source_memory_id = payload.get("source_memory_event_id")
        memory_basis = (
            "；该立场记录直接引用了本人保存的实践记忆"
            if source_memory_id is not None and source_memory_id in event["parent_event_ids"]
            else ""
        )
        return (
            f"第 {tick} 时刻，{actor}对{_target_text(payload.get('target'))}{revision}了私人立场“"
            f"{_STANCE_ZH.get(str(payload.get('stance')), '未明确')}”{memory_basis}。该立场只属于{actor}；"
            "没有实际信号事件时，它不是公开表达，也不是群体态度。"
        )
    if kind == "candidates_generated":
        candidates = payload.get("candidates", [])
        activated = payload.get("activated_memory_event_ids", [])
        return (
            f"第 {tick} 时刻，{actor}为当前情境生成了 {len(candidates) if isinstance(candidates, list) else 0} 个普通候选，"
            f"其中有 {len(activated) if isinstance(activated, list) else 0} 条本人实践记忆参与贡献。"
            "候选仍可被选择、修改、反对或忽略。"
        )
    if kind == "candidate_selected":
        candidate = payload.get("candidate", {})
        operation_intent = candidate.get("operation_intent") if isinstance(candidate, Mapping) else None
        alternatives = payload.get("unselected_signatures", [])
        return (
            f"第 {tick} 时刻，{actor}在当前决策中选择了“{_operation_text(operation_intent)}”这一普通候选，同时保留了"
            f"{len(alternatives) if isinstance(alternatives, list) else 0} 个未选候选的记录。"
        )
    if kind == "current_q_received":
        return f"第 {tick} 时刻，{actor}收到一个当前物理信号；该信号随后只能作为普通候选输入。"
    if kind == "action_attempted":
        feasibility = "当时满足物理前置条件" if payload.get("feasible_at_attempt") else "当时不满足物理前置条件"
        return (
            f"第 {tick} 时刻，{actor}实际尝试了“{_operation_text(payload.get('operation'))}”；{feasibility}。"
            "尝试事件不说明其动机或正当性。"
        )
    if kind == "action_settled":
        status = "完成" if payload.get("status") == "COMPLETED" else "被拒绝"
        return (
            f"第 {tick} 时刻，{actor}对“{_operation_text(payload.get('operation'))}”的尝试结算为{status}，"
            f"物理原因是{_REASON_ZH.get(str(payload.get('reason')), '一项已记录的物理条件')}。结算只判断物理执行结果，不评价社会正当性。"
        )
    return None


__all__ = [
    "CIVILIZATION_NARRATIVE_KINDS",
    "CIVILIZATION_WORLD_STORY_KINDS",
    "is_subject_safe_participant",
    "render_civilization_event",
    "subject_event_visibility",
    "subject_story_primary_allowed",
]
