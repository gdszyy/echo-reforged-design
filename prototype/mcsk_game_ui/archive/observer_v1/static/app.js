(() => {
  "use strict";

  function evidenceSnapshotKey(snapshot) {
    return [
      snapshot?.eventId || "",
      snapshot?.runId || "",
      snapshot?.viewerMode || "",
      snapshot?.subjectId || "",
      snapshot?.knowledgeAnchorEventId || "",
    ].join("\u0000");
  }

  function createEvidenceLoadCoordinator({
    clearContent = () => {},
    controllerFactory = () => new AbortController(),
  } = {}) {
    let epoch = 0;
    let activeController = null;

    const invalidate = (message) => {
      epoch += 1;
      if (activeController) activeController.abort();
      activeController = null;
      clearContent(message);
      return epoch;
    };
    const begin = (snapshot, message) => {
      const requestEpoch = invalidate(message);
      const controller = controllerFactory();
      activeController = controller;
      const captured = Object.freeze({ ...snapshot });
      return Object.freeze({
        epoch: requestEpoch,
        controller,
        snapshot: captured,
        snapshotKey: evidenceSnapshotKey(captured),
      });
    };
    const canCommit = (token, currentSnapshot) => (
      Boolean(token)
      && token.epoch === epoch
      && token.controller === activeController
      && token.snapshotKey === evidenceSnapshotKey(currentSnapshot)
    );
    const finish = (token) => {
      if (token?.controller === activeController) activeController = null;
    };
    return Object.freeze({
      invalidate,
      begin,
      canCommit,
      finish,
      epoch: () => epoch,
    });
  }

  const evidenceDomHarness = globalThis.__MCSK_EVIDENCE_DOM_HARNESS__;
  if (evidenceDomHarness?.exportOnly === true) {
    evidenceDomHarness.createEvidenceLoadCoordinator = createEvidenceLoadCoordinator;
    evidenceDomHarness.evidenceSnapshotKey = evidenceSnapshotKey;
    return;
  }

  const byId = (id) => document.getElementById(id);
  const state = {
    selectedTick: null,
    latestTick: 0,
    selectedActor: null,
    activeEventId: null,
    activeEvidenceRunId: null,
    activeKnowledgeAnchorEventId: null,
    playing: false,
    advancing: false,
    speed: 1,
    timer: null,
    refreshToken: 0,
    notificationTimer: null,
    people: [],
    civilization: null,
    activeEvidenceTrigger: null,
    subjectDetailCache: new Map(),
  };

  const elements = {
    connection: byId("connection-status"),
    currentTick: byId("current-tick"),
    scrubber: byId("tick-scrubber"),
    scrubberOutput: byId("scrubber-output"),
    play: byId("play-button"),
    step: byId("step-button"),
    speed: byId("speed-select"),
    latest: byId("latest-button"),
    refresh: byId("refresh-button"),
    worldLead: byId("world-lead"),
    worldSummary: byId("world-summary"),
    worldStory: byId("world-story"),
    worldContext: byId("world-context"),
    civilizationStatus: byId("civilization-status"),
    civilizationObjects: byId("civilization-objects"),
    civilizationSpaces: byId("civilization-spaces"),
    civilizationExpressions: byId("civilization-expressions"),
    civilizationPatterns: byId("civilization-patterns"),
    civilizationCarrying: byId("civilization-carrying"),
    civilizationExperiments: byId("civilization-experiments"),
    peopleList: byId("people-list"),
    personFilter: byId("person-filter"),
    personProfile: byId("person-profile"),
    personStory: byId("person-story"),
    personStoryTitle: byId("person-story-title"),
    personCivilization: byId("person-civilization"),
    selectedPersonLabel: byId("selected-person-label"),
    timelineForm: byId("timeline-form"),
    timelineFrom: byId("timeline-from"),
    timelineTo: byId("timeline-to"),
    timelineEvents: byId("timeline-events"),
    sliceForm: byId("slice-form"),
    sliceTick: byId("slice-tick"),
    sliceFrom: byId("slice-from"),
    sliceTo: byId("slice-to"),
    sliceOutput: byId("slice-output"),
    compareForm: byId("compare-form"),
    compareOutput: byId("compare-output"),
    dialog: byId("evidence-dialog"),
    closeDialog: byId("close-dialog"),
    viewForm: byId("evidence-view-form"),
    viewerMode: byId("viewer-mode"),
    viewerSubject: byId("viewer-subject"),
    evidenceViewLabel: byId("evidence-view-label"),
    evidenceSummary: byId("evidence-summary"),
    evidenceOutput: byId("evidence-output"),
    researchSuite: byId("research-suite"),
    notification: byId("notification"),
  };

  const evidenceLoadCoordinator = createEvidenceLoadCoordinator({
    clearContent: clearEvidenceContents,
  });

  const STAGE_LABELS = Object.freeze({
    dependent: "需要照料",
    capable: "可独立行动",
    elder: "年长",
    dead: "已死亡",
  });

  const LOCATION_LABELS = Object.freeze({
    settlement: "聚居地",
    field: "田野",
    mine: "矿区",
    river: "河岸",
    outpost: "前哨",
  });

  const RESOURCE_LABELS = Object.freeze({
    food: "食物",
    ore: "矿石",
    marker: "交换标记",
  });

  const DOMAIN_LABELS = Object.freeze({
    production: "生产",
    consumption: "消耗",
    loss: "损失",
    exchange: "交换",
    care: "照料供给",
    support: "支持",
    provision: "物资供给",
    movement: "移动",
    body_formation: "形成新生命",
    environmental_loss: "环境资源损失",
    direct_material_exchange: "直接交换物资",
    food_consumption: "消耗食物",
    food_relocation: "搬运食物",
    ore_extraction: "开采矿石",
    body_movement: "人物移动",
    controlled_physical_stimulus: "受控物理刺激",
    practice_expression: "实践表达",
    observed_signal_copy: "对所见信号的复制",
    entry_response: "对进入请求的响应",
    concrete_response: "具体响应",
    concrete_object_response: "对物体行动的具体响应",
    public_opposition: "公开反对",
    inquiry: "询问",
    physical_expression: "物理表达",
    physical_object_relocation: "物体实际移动",
    physical_open_lock_change: "开合或锁状态变化",
    body_movement_through_portal: "身体穿过入口",
    body_occupies_access_path: "身体占据访问路径",
    other: "其他变化",
    unspecified: "未细分的行动",
    recorded: "已记录",
    completed: "完成",
    success: "完成",
    settled: "已完成",
    failed: "未完成",
  });

  const EVENT_KIND_LABELS = Object.freeze({
    world_initialized: "世界建立",
    time_advanced: "时间前进",
    resource_transferred: "资源转移",
    actor_moved: "人物移动",
    body_state_changed: "身体状态变化",
    actor_born: "新生命出生",
    actor_grew: "人物成长",
    actor_died: "人物死亡",
    signal_emitted: "发出信号",
    signal_arrived: "收到信号",
    resource_shortage_observed: "发现资源短缺",
    observation_recorded: "记录观察",
    interpretation_formed: "形成解释",
    belief_updated: "更新看法",
    source_memory_recorded: "记住信息来源",
    memory_cause_recorded: "记录记忆变化原因",
    current_q_received: "收到当前信号",
    decision_boundary_opened: "开始作出选择",
    candidates_generated: "形成可选行动",
    candidate_selected: "选择行动",
    action_attempted: "尝试行动",
    action_settled: "行动完成结算",
    lifecycle_condition_detected: "发现生命阶段条件",
    lifecycle_attempted: "尝试生命阶段变化",
    lifecycle_settled: "生命阶段变化完成",
    environment_condition_detected: "发现环境条件",
    environment_attempted: "尝试环境变化",
    environment_settled: "环境变化完成",
    physical_object_seeded: "物体进入世界",
    physical_space_seeded: "空间进入世界",
    physical_actor_seeded: "身体位置进入物理世界",
    object_relocated: "物体位置改变",
    object_state_changed: "物体状态改变",
    actor_space_changed: "人物进出空间",
    body_block_changed: "身体阻拦改变",
    practice_memory_recorded: "保存实践记忆",
    practice_memory_revised: "修订实践记忆",
    practice_memory_forgotten: "遗忘实践记忆",
    claim_version_recorded: "记录个人主张",
    response_expectation_recorded: "记录响应预期",
    action_prepared: "准备采取行动",
    stance_recorded: "记录个人立场",
  });

  const EVENT_MEANINGS = Object.freeze({
    world_initialized: "这条记录确定了世界开始时的人物、地点和资源，是后续所有变化的起点。",
    time_advanced: "统一时间向前推进了一步。",
    resource_transferred: "一定数量的资源已经从一个账户转移到另一个账户。",
    actor_moved: "一位人物已经从原地点来到新地点。",
    body_state_changed: "一位人物的身体状态已经发生并记录了变化。",
    actor_born: "世界中已经记录了一位新出生的人物。",
    actor_grew: "一位人物已经从一个生命阶段进入下一个阶段。",
    actor_died: "一位人物的死亡已经作为世界事实记录。",
    signal_emitted: "一位人物已经发出了可被传播的信号。",
    signal_arrived: "一个信号已经到达接收者。",
    resource_shortage_observed: "一位人物实际观察到了某种资源短缺。",
    observation_recorded: "一位人物把自己当时能够看到的世界事件记成了观察。",
    interpretation_formed: "一位人物根据已有观察形成了自己的解释。",
    belief_updated: "一位人物根据可获得的信息更新了自己的看法。",
    source_memory_recorded: "一位人物记住了信息的来源；若来源身份不可见，记录也不会补出身份。",
    memory_cause_recorded: "记忆为什么变化已经留下来源记录。",
    current_q_received: "一位人物收到了当前可用于选择行动的信号。",
    decision_boundary_opened: "一位人物进入了可以形成并选择行动的时刻。",
    candidates_generated: "一位人物基于当时可知信息形成了若干可选行动。",
    candidate_selected: "一位人物已经从可选行动中选定了一项。",
    action_attempted: "一位人物已经实际尝试执行所选行动。",
    action_settled: "一次行动的结果已经完成记录；只有结算后的世界变化才算事实。",
    lifecycle_condition_detected: "系统从已有状态中发现了生命阶段变化条件。",
    lifecycle_attempted: "一次生命阶段变化已经进入尝试。",
    lifecycle_settled: "一次生命阶段变化已经完成结算。",
    environment_condition_detected: "系统从已有状态中发现了环境变化条件。",
    environment_attempted: "一次环境变化已经进入尝试。",
    environment_settled: "一次环境变化已经完成结算。",
  });

  const SETTLEMENT_REASON_LABELS = Object.freeze({
    "physical-preconditions-met": "执行这项行动所需的物理条件满足",
    "path-and-body-capacity-met": "相邻路径存在，而且身体具备移动能力",
    "actor-not-alive": "行动者当时已经不再存活",
    "resource-account-missing": "行动需要的资源账户不存在",
    "source-resource-insufficient": "来源账户中的资源不足",
    "target-not-reachable": "目标人物当时无法到达",
    "source-not-reachable": "资源来源当时无法到达",
    "body-capacity-insufficient": "身体能力不足以完成移动",
    "move-source-changed": "尝试时人物已经不在原先地点",
    "path-not-adjacent": "目的地与当前地点并不相邻",
    "unknown-operation": "账本无法识别这项操作",
    "food-consumption-settled": "食物消耗已经完成结算",
    "consumption-window-unmet": "本轮应进食的时间窗口没有满足",
    "stress-threshold-reached": "累计身体压力达到记录阈值",
    "body-blocked": "有人以身体挡住物体访问路径",
    "portal-body-blocked": "有人以身体挡住入口",
    "portal-physically-locked": "入口的物理锁已经扣上",
    "portal-physically-closed": "入口处于关闭状态",
    "container-locked": "容器的物理锁已经扣上",
    "container-closed": "容器处于关闭状态",
    "object-not-in-physical-reach": "物体不在身体可及范围内",
    "matching-key-carried": "行动者实际携带着匹配钥匙",
    "body-occupies-closure-path": "有身体仍占据即将关闭的路径",
    "body-occupies-lock-path": "有身体仍占据即将上锁的路径",
    "lifespan-reached": "年龄达到记录的寿命上限",
    "accumulated-body-stress": "累计身体压力达到死亡条件",
    "age-limit-reached": "年龄达到寿命上限",
  });

  const PHYSICAL_FORM_LABELS = Object.freeze({
    "three-short-stone-taps": "三次短促的石击声",
    "ring-threshold-bell": "在门槛前敲响警示铃",
    "one-long-ring-threshold-bell": "在门槛前敲出一次长铃声",
    "open-hand-and-one-nod": "摊开手并点头一次",
    "raised-palm-and-step-across-path": "举起手掌并站到通路上",
    "closed-hand-and-head-shake": "合拢手掌并摇头",
    "spoken-entry-request": "当面提出进入请求",
    "spoken-entry-permission": "当面表示允许进入",
    "spoken-entry-refusal": "当面表示拒绝进入",
    "open-hand-request-for-carved-keepsake": "伸出手请求接触雕刻纪念物",
    "open-palm-permission-for-carved-keepsake": "摊开手掌表示允许接触雕刻纪念物",
    "closed-hand-refusal-for-carved-keepsake": "合拢手掌表示拒绝接触雕刻纪念物",
    "head-shake-without-body-obstruction": "摇头表达反对但没有形成身体阻拦",
    "two-soft-knocks-and-spoken-entry-request": "轻敲两次并当面提出进入请求",
    "spoken-refusal-without-body-obstruction": "当面拒绝但没有形成身体阻拦",
    "open-palm-response": "摊开手掌作出回应",
    "open-palm-and-step-aside": "摊开手掌并让开通路",
    "open-hand-object-response": "摊开手对物体相关行动作出回应",
    "altered-one-long-ring-threshold-bell": "以改动后的方式在门槛前敲出一次长铃声",
  });

  const CONDITION_LABELS = Object.freeze({
    "maturity-threshold-reached": "年龄达到可独立行动的成熟阈值",
    "accumulated-body-stress": "累计身体压力达到死亡条件",
    "age-limit-reached": "年龄达到寿命上限",
    "body-and-local-stock-support-new-dependent": "聚居地的人数、可独立行动者与本地食物共同满足形成新生命的物理条件",
    "material-degradation": "一单位物资达到环境损失条件",
    "declared-physical-relocation": "一次受控的实体资源搬运条件成立",
    "E02-marker-placed-in-observer-reach": "一个交换标记将被放入观察者可及范围",
  });

  const OBJECT_KIND_LABELS = Object.freeze({
    item: "普通物品",
    container: "容器",
    portal: "物理入口",
    record: "实体记录",
    marker: "物理标记",
    fixture: "固定设施",
  });

  const CUE_LABELS = Object.freeze({
    object_access: "接触或取放物体",
    object_return: "归还或重新放置物体",
    object_response: "对物体相关行动作出响应",
    container_access: "开合容器或入口",
    object_lock: "给物体上锁",
    object_unlock: "给物体解锁",
    body_block: "用身体阻拦访问路径",
    body_unblock: "退出身体阻拦位置",
    space_entry: "进入空间",
    space_exit: "离开空间",
    signal_response: "对进入信号作出响应",
    travel: "移动到另一地点",
    expression: "作出物理表达",
    remain: "留在原处",
  });

  const PREPARED_MODE_LABELS = Object.freeze({
    follow: "按本人记住的实践版本行动",
    ask: "先询问",
    modify: "修改后尝试",
    violate: "不按所知版本行动",
    oppose: "公开反对",
    ignore: "忽略",
    strategic: "因预期他人响应而策略性照做",
    express: "作出公开物理表达",
  });

  const ACCESS_REASON_LABELS = Object.freeze({
    "object-in-physical-reach": "物体在身体可及范围内",
    "object-not-in-physical-reach": "物体不在身体可及范围内",
    "body-blocked": "有人以身体挡住物体访问路径",
    "portal-body-blocked": "有人以身体挡住入口",
    "portal-physically-locked": "入口的物理锁已经扣上",
    "portal-physically-closed": "入口处于关闭状态",
    "container-locked": "容器的物理锁已经扣上",
    "container-closed": "容器处于关闭状态",
    "body-capacity-insufficient": "随身总负载超过身体容量",
    "matching-key-carried": "行动者实际携带着匹配钥匙",
    "object-unlocked": "物体没有上锁",
    "object-open": "物体处于打开状态",
    "space-capacity-available": "空间仍有实际容纳余量",
  });

  const PHYSICAL_RESPONSE_LABELS = Object.freeze({
    refused_cooperation: "他人拒绝协作",
    body_block: "他人以身体阻拦",
    locked_portal: "入口被实际锁上",
    permission_signal: "他人发出允许信号",
    refusal_signal: "他人发出拒绝信号",
    return_signal: "他人发出归还相关信号",
  });

  const RECOGNITION_CATEGORY_LABELS = Object.freeze({
    contested_control_practice: "可争议控制惯行",
    practice_transmission: "实践传承",
    dissent_distribution: "异议分布",
    exclusion_trajectory: "排斥轨迹",
    stable_cooperation_boundary: "稳定协作边界",
  });

  const FIELD_LABELS = Object.freeze({
    actor_id: "人物编号",
    owner_actor_id: "记录所属人物",
    event_id: "事件编号",
    parent_event_ids: "直接前因事件",
    fact_event_id: "事实事件编号",
    source_event_id: "来源事件编号",
    settlement_event_id: "结算事件编号",
    tick: "时刻",
    as_of_tick: "观察截至时刻",
    current_tick: "当前时刻",
    from_tick: "开始时刻",
    to_tick: "结束时刻",
    tick_range: "发生时间范围",
    start_tick: "开始时刻",
    end_tick: "结束时刻",
    kind: "事件类型",
    scope: "记录范围",
    truth_class: "事实类别",
    visibility_basis: "可见依据",
    location_id: "地点",
    from_location_id: "原地点",
    to_location_id: "新地点",
    resource: "资源",
    amount: "数量",
    operation_domain: "行动类别",
    status: "状态",
    outcome: "结果",
    stage: "生命阶段",
    from_stage: "原生命阶段",
    to_stage: "新生命阶段",
    alive: "是否存活",
    population: "人口",
    resources: "资源",
    locations: "地点",
    movement: "移动",
    metrics: "统计",
    journal: "事件账本",
    event_count: "事件数量",
    evidence_event_ids: "依据事件",
    drilldown_event_ids: "可下钻事件",
    causal_trace: "因果链",
    causal_edges: "因果连接",
    events: "事件记录",
    requested_event: "当前查看事件",
    payload: "事件载荷",
    viewer: "查看视角",
    mode: "视角类型",
    redaction: "信息隔离检查",
    read_only_verified: "只读验证通过",
    schema_version: "数据结构版本",
    state_hash: "世界状态摘要",
    event_hash: "事件摘要",
    previous_event_hash: "上一事件摘要",
    config_hash: "配置摘要",
    rules_hash: "规则摘要",
    seed: "随机种子",
    experiment_id: "实验编号",
    equivalent: "结果是否一致",
    differences: "差异",
    left: "左侧运行",
    right: "右侧运行",
  });

  function create(tag, className, text) {
    const node = document.createElement(tag);
    if (className) node.className = className;
    if (text !== undefined) node.textContent = String(text);
    return node;
  }

  function showNotification(message, kind = "info") {
    window.clearTimeout(state.notificationTimer);
    elements.notification.textContent = message;
    elements.notification.dataset.visible = "true";
    elements.notification.dataset.kind = kind;
    state.notificationTimer = window.setTimeout(() => {
      elements.notification.textContent = "";
      delete elements.notification.dataset.visible;
      delete elements.notification.dataset.kind;
    }, kind === "error" ? 8000 : 3500);
  }

  function errorMessage(error) {
    return error instanceof Error ? error.message : String(error);
  }

  function setLoading(container, label = "正在读取已经发生的记录……") {
    container.replaceChildren(create("p", "loading-state", label));
    container.setAttribute("aria-busy", "true");
  }

  function setError(container, error) {
    container.replaceChildren(create("p", "error-state", errorMessage(error)));
    container.setAttribute("aria-busy", "false");
  }

  async function request(path, options = {}) {
    const response = await fetch(path, {
      ...options,
      headers: {
        Accept: "application/json",
        ...(options.headers || {}),
      },
    });
    let payload;
    try {
      payload = await response.json();
    } catch (_error) {
      throw new Error(`观察服务返回了无法读取的响应（HTTP ${response.status}）。`);
    }
    if (!response.ok) {
      const message = payload?.error?.message || `请求失败（HTTP ${response.status}）。`;
      throw new Error(message);
    }
    return payload;
  }

  function queryString(values) {
    const parameters = new URLSearchParams();
    for (const [key, value] of Object.entries(values)) {
      if (value !== null && value !== undefined && value !== "") {
        parameters.set(key, String(value));
      }
    }
    const result = parameters.toString();
    return result ? `?${result}` : "";
  }

  function selectedTickQuery() {
    return state.selectedTick === null ? "" : queryString({ tick: state.selectedTick });
  }

  function dataOf(payload) {
    return payload && Object.prototype.hasOwnProperty.call(payload, "data") ? payload.data : payload;
  }

  function isObject(value) {
    return value !== null && typeof value === "object" && !Array.isArray(value);
  }

  function firstArray(value, keys) {
    if (Array.isArray(value)) return value;
    if (!isObject(value)) return [];
    for (const key of keys) {
      if (Array.isArray(value[key])) return value[key];
      if (typeof value[key] === "string") return [value[key]];
    }
    return [];
  }

  function extractTick(value, depth = 0) {
    if (depth > 3 || value === null || value === undefined) return null;
    if (Array.isArray(value)) {
      for (const item of value.slice(0, 20)) {
        const found = extractTick(item, depth + 1);
        if (found !== null) return found;
      }
      return null;
    }
    if (!isObject(value)) return null;
    for (const key of ["current_tick", "latest_tick", "to_tick", "tick"]) {
      if (Number.isSafeInteger(value[key]) && value[key] >= 0) return value[key];
    }
    for (const key of ["world", "summary", "state", "result", "snapshot"]) {
      const found = extractTick(value[key], depth + 1);
      if (found !== null) return found;
    }
    return null;
  }

  function mappedLabel(map, value, fallback = null) {
    if (value === null || value === undefined || value === "") return fallback || "未记录";
    const key = String(value).replace(/^"|"$/g, "").toLowerCase();
    return map[key] || fallback || String(value).replace(/^"|"$/g, "");
  }

  function actorLabel(value) {
    if (value === null || value === undefined || value === "") return "未注明人物";
    const text = String(value).replace(/^"|"$/g, "");
    if (text.startsWith("unknown:")) return "身份未知的来源";
    const resident = text.match(/^Resident\s+(\d+)$/i);
    if (resident) return `居民 ${resident[1].padStart(2, "0")}`;
    const actor = text.match(/^p(\d+)$/i);
    if (actor) return `居民 ${(Number(actor[1]) + 1).toString().padStart(2, "0")}`;
    const account = text.match(/^acct:p(\d+)$/i);
    if (account) return `居民 ${(Number(account[1]) + 1).toString().padStart(2, "0")} 的资源账户`;
    if (text === "system:world") return "世界系统";
    if (text === "system:clock") return "时间系统";
    if (text.startsWith("env:")) return `${mappedLabel(LOCATION_LABELS, text.slice(4))}的环境储备`;
    if (text.startsWith("loc:")) return `${mappedLabel(LOCATION_LABELS, text.slice(4))}的公共储备`;
    if (text.startsWith("sink:")) return "已消耗或损失的资源";
    return text;
  }

  function locationLabel(value) {
    return mappedLabel(LOCATION_LABELS, value);
  }

  function resourceLabel(value) {
    return mappedLabel(RESOURCE_LABELS, value);
  }

  function stageLabel(value) {
    return mappedLabel(STAGE_LABELS, value);
  }

  function domainLabel(value, preserveCode = false) {
    const clean = String(value ?? "unspecified").replace(/^"|"$/g, "");
    const label = DOMAIN_LABELS[clean.toLowerCase()];
    if (label) return label;
    return preserveCode ? `其他已记录行动（${clean}）` : "其他已记录行动";
  }

  function eventKindLabel(value) {
    const clean = String(value ?? "event");
    return EVENT_KIND_LABELS[clean] || `其他记录（${clean}）`;
  }

  function accountLabel(value) {
    return actorLabel(value);
  }

  function physicalFormLabel(value) {
    if (value === null || value === undefined || value === "") return "一种未进一步描述的物理信号";
    const text = String(value);
    if (PHYSICAL_FORM_LABELS[text]) return PHYSICAL_FORM_LABELS[text];
    if (text.startsWith("altered-")) return `经本人改动的${physicalFormLabel(text.slice("altered-".length))}`;
    if (text.startsWith("question-gesture-toward-")) {
      return `朝向${targetReferenceLabel(text.slice("question-gesture-toward-".length))}作出询问手势`;
    }
    if (text.startsWith("head-shake-and-spoken-objection-at-")) {
      return `朝向${targetReferenceLabel(text.slice("head-shake-and-spoken-objection-at-".length))}摇头并当面表示反对`;
    }
    return "一种已经发生、但当前词典没有进一步命名的物理信号";
  }

  function settlementReasonLabel(value) {
    if (value === null || value === undefined || value === "") return "账本没有记录更具体的结算理由";
    return SETTLEMENT_REASON_LABELS[String(value)]
      || ACCESS_REASON_LABELS[String(value)]
      || "账本记录了一项当前词典尚未进一步命名的物理条件";
  }

  function conditionLabel(value) {
    if (value === null || value === undefined || value === "") return "账本没有进一步命名的条件";
    return CONDITION_LABELS[String(value)] || `账本标记为“${String(value)}”的条件`;
  }

  function signalSourceLabel(value) {
    if (value === null || value === undefined || value === "" || String(value).startsWith("unknown:")) {
      return "身份未知的来源";
    }
    return actorLabel(value);
  }

  function targetReferenceLabel(value) {
    const text = String(value || "");
    if (text.startsWith("space:")) return civilizationSpaceLabel(text);
    if (text.startsWith("object:")) return civilizationObjectLabel(text);
    if (text.startsWith("p") && /^p\d+$/.test(text)) return actorLabel(text);
    if (["settlement", "field", "mine", "river", "outpost"].includes(text)) return locationLabel(text);
    return "一个已记录的物理目标";
  }

  function cueTargetLabel(cue) {
    if (!isObject(cue)) return "一项未进一步说明的当前情境";
    const kind = String(cue.kind || "");
    const targetId = cue.target_id || cue.id;
    const target = ["space_entry", "space_exit", "signal_response"].includes(kind)
      ? civilizationSpaceLabel(targetId)
      : kind === "travel"
        ? locationLabel(targetId)
        : targetReferenceLabel(targetId);
    return `${CUE_LABELS[kind] || "处理当前情境"}：${target}`;
  }

  function physicalLocationLabel(value) {
    if (!isObject(value)) return "一个未进一步说明的位置";
    if (value.kind === "carried_by_actor") return `由${actorLabel(value.id)}实际携带`;
    if (value.kind === "inside_object") return `位于${civilizationObjectLabel(value.id)}内部`;
    if (value.kind === "inside_space") return `位于${civilizationSpaceLabel(value.id)}内部`;
    if (value.kind === "at_location") return `留在${locationLabel(value.id)}`;
    return "一个已记录、但当前词典未进一步命名的位置";
  }

  function physicalOperationLabel(operation, targetRef = null) {
    const target = targetReferenceLabel(targetRef);
    return ({
      emit_signal: "作出一个可感知的物理信号",
      pick_up_object: `拿起并携带${target}`,
      place_object: `把${target}放到身体可达的位置`,
      open_object: `实际打开${target}`,
      close_object: `实际关闭${target}`,
      lock_object: `实际锁上${target}`,
      unlock_object: `实际解锁${target}`,
      enter_space: `穿过入口进入${target}`,
      exit_space: `穿过入口离开${target}`,
      move_location: `移动到${target}`,
      set_body_block: `用身体挡住${target}的访问路径`,
      clear_body_block: `从${target}的访问路径移开身体`,
      remain: "留在原处并不改变物理位置",
    })[String(operation)] || "尝试一项账本已记录的局部物理动作";
  }

  function civilizationCandidateParts(candidate) {
    const match = String(candidate?.signature || "").match(/^civilization:([^:]+):([^:]+):(.+)$/);
    return match ? { mode: match[1], operation: match[2], target_ref: match[3] } : null;
  }

  function candidateActionLabel(candidate, actorId = null) {
    if (!isObject(candidate)) return "一项内容未完整保存的候选行动";
    const signature = String(candidate.signature || "");
    const intent = String(candidate.operation_intent || "");
    const target = candidate.target_actor_id;
    const civilization = civilizationCandidateParts(candidate);
    if (civilization) {
      const mode = PREPARED_MODE_LABELS[civilization.mode] || "按一个普通候选方式行动";
      return `${mode}：${physicalOperationLabel(civilization.operation, civilization.target_ref)}`;
    }
    if (signature === "consume-one-food" || intent === "consume-held-food") {
      return "吃掉自己持有的 1 单位食物";
    }
    if (signature.startsWith("take-food-from-") || intent === "move-accessible-food-to-own-account") {
      return "从当前地点拿取 1 单位可取得的食物，放进自己的资源账户";
    }
    if (signature === "extract-one-ore" || intent === "extract-accessible-ore") {
      return "从矿区环境开采并携带 1 单位矿石";
    }
    if (signature.startsWith("transfer-food-to-") || intent === "transfer-one-food-to-visible-dependent") {
      return `把自己持有的 1 单位食物交给${actorLabel(target)}`;
    }
    if (signature === "transfer-food-for-current-q-actor" || intent === "transfer-one-food-to-current-q-actor") {
      return `把自己持有的 1 单位食物交给${signalSourceLabel(target)}`;
    }
    if (signature === "inspect-current-request" || intent === "inspect-current-request") {
      return `留在原地查看刚收到的请求${target ? `，请求关联到${signalSourceLabel(target)}` : ""}`;
    }
    if (signature === "emit-food-shortage-signal" || intent === "emit-current-food-shortage-signal") {
      return "在当前地点发出食物短缺信号";
    }
    if (signature.startsWith("move-to-") || intent === "move-to-adjacent-location") {
      const destination = signature.startsWith("move-to-") ? signature.slice("move-to-".length) : null;
      return destination ? `移动到相邻的${locationLabel(destination)}` : "移动到一个相邻地点";
    }
    if (signature === "remain-and-observe" || intent === "remain-and-observe") {
      return "留在原地继续观察";
    }
    const targetText = target && target !== actorId ? `，对象是${signalSourceLabel(target)}` : "";
    return `执行一项账本已保存、但当前词典未进一步命名的候选行动${targetText}`;
  }

  function candidateExpectedLabel(candidate) {
    const expected = String(candidate?.expected_observable || "");
    const labels = {
      "one-food-consumed": "可以观察到自己持有的食物减少 1 单位，并进入已消耗记录",
      "food-entered-own-account": "可以观察到自己账户里的食物增加 1 单位",
      "ore-entered-own-account": "可以观察到自己账户里的矿石增加 1 单位",
      "food-entered-target-account": "可以观察到目标人物账户里的食物增加 1 单位",
      "food-entered-current-q-actor-account": "可以观察到当前请求者账户里的食物增加 1 单位",
      "current-request-inspected": "可以观察到当前请求已经被查看",
      "food-shortage-signal-present": "可以观察到当前地点出现食物短缺信号",
      "actor-at-destination": "可以观察到人物已经到达目的地",
      "actor-remained-at-location": "可以观察到人物仍在当前地点",
      "physical-signal-present": "可以观察到实际产生的物理信号",
      "object-carried-by-actor": "可以观察到物体由行动者实际携带",
      "object-left-at-destination": "可以观察到物体留在目标位置",
      "object-open-state-visible": "可以观察到物体处于打开状态",
      "object-closed-state-visible": "可以观察到物体处于关闭状态",
      "object-lock-state-visible": "可以观察到物体的锁状态发生或未发生变化",
      "actor-body-inside-space": "可以观察到行动者身体位于空间内",
      "actor-body-outside-space": "可以观察到行动者身体位于空间外",
      "actor-body-at-adjacent-location": "可以观察到行动者身体到达相邻地点",
      "actor-body-across-access-path": "可以观察到行动者身体占据访问路径",
      "access-path-cleared-of-body": "可以观察到访问路径不再被该行动者身体占据",
      "actor-remained-at-position": "可以观察到行动者仍留在原处",
    };
    return labels[expected] || (expected ? "预期会留下一个账本已记录的可观察结果" : "账本没有保存预期结果");
  }

  function candidateBasisLabel(candidate, observation) {
    const projection = observation?.payload?.projection || {};
    const signature = String(candidate?.signature || "");
    const intent = String(candidate?.operation_intent || "");
    const civilization = civilizationCandidateParts(candidate);
    if (civilization) {
      const details = [];
      if (isObject(projection.cue)) details.push(`当前观察目标是${cueTargetLabel(projection.cue)}`);
      if (typeof projection.physically_accessible === "boolean") {
        details.push(projection.physically_accessible ? "目标在身体可及范围内" : "目标不在身体可及范围内");
      }
      if (projection.access_reason) {
        details.push(`可达性记录为${ACCESS_REASON_LABELS[projection.access_reason] || "一项已记录的物理条件"}`);
      }
      if (Number.isFinite(projection.carried_mass_u64) && Number.isFinite(projection.carry_capacity_u64)) {
        details.push(`当时随身总负载为 ${numberText(projection.carried_mass_u64)}，身体容量为 ${numberText(projection.carry_capacity_u64)}`);
      }
      if (isObject(projection.current_signal)) details.push(describeCurrentSignal(projection.current_signal));
      return details.length
        ? `这项普通候选只使用了本轮投影中可见的条件：${details.join("；")}`
        : "账本把它保存为本轮普通候选，但没有提供更多可读形成条件";
    }
    if (signature === "consume-one-food" || intent === "consume-held-food") {
      return `形成这项方案时，他观察到自己持有 ${numberText(projection.own_food)} 单位食物`;
    }
    if (signature.startsWith("take-food-from-") || intent === "move-accessible-food-to-own-account") {
      return `形成这项方案时，他观察到周围有 ${numberText(projection.local_accessible_food)} 单位可取得食物，自己有 ${numberText(projection.own_food)} 单位`;
    }
    if (signature === "extract-one-ore" || intent === "extract-accessible-ore") {
      return `形成这项方案时，他在${locationLabel(projection.location_id)}观察到 ${numberText(projection.local_accessible_ore)} 单位可取得矿石，自己有 ${numberText(projection.own_ore)} 单位矿石`;
    }
    if (signature.startsWith("transfer-food-to-") || intent.includes("transfer-one-food")) {
      return `形成这项方案时，他观察到自己有 ${numberText(projection.own_food)} 单位食物，目标人物在其可见范围内`;
    }
    if (signature === "inspect-current-request" || intent === "inspect-current-request") {
      return "这项方案来自本时刻实际收到的信号";
    }
    if (signature === "emit-food-shortage-signal" || intent === "emit-current-food-shortage-signal") {
      return `形成这项方案时，他观察到自己持有的食物为 ${numberText(projection.own_food)}`;
    }
    if (signature.startsWith("move-to-") || intent === "move-to-adjacent-location") {
      return `这项方案以当时所在的${locationLabel(projection.location_id)}及其相邻路径为条件`;
    }
    if (signature === "remain-and-observe" || intent === "remain-and-observe") {
      return "不改变位置是本轮保留的基础方案";
    }
    return "账本保存了这项候选，但没有保存更易读的形成条件";
  }

  function operationActionLabel(payload, candidate = null, actorId = null) {
    if (candidate) return candidateActionLabel(candidate, actorId);
    const operation = String(payload?.operation || "");
    const signature = String(payload?.candidate_signature || "");
    if (signature) return candidateActionLabel({ signature, target_actor_id: payload?.target_actor_id }, actorId);
    const commitment = isObject(payload?.physical_commitment) ? payload.physical_commitment : {};
    const targetRef = commitment.object_id || commitment.space_id || commitment.target_id
      || commitment.to_location_id || commitment.decision_target?.id;
    if ([
      "emit_signal", "pick_up_object", "place_object", "open_object", "close_object",
      "lock_object", "unlock_object", "enter_space", "exit_space", "move_location",
      "set_body_block", "clear_body_block", "remain",
    ].includes(operation)) return physicalOperationLabel(operation, targetRef);
    return ({
      consume_resource: "消耗自己持有的资源",
      take_resource: "把可取得的资源转入自己的账户",
      transfer_resource: `把资源交给${actorLabel(payload?.target_actor_id)}`,
      move: "移动到相邻地点",
      emit_signal: "发出一个本地物理信号",
      remain: "留在原地",
    }[operation] || "执行所选行动");
  }

  function tickLabel(value) {
    return Number.isSafeInteger(Number(value)) ? `第 ${Number(value)} 时刻` : "时间未注明";
  }

  function humanizeNarrativeText(value) {
    const text = String(value ?? "").trim();
    let match;

    match = text.match(/^At tick (\d+), the recorded world began with (\d+) actors across (\d+) locations\.$/);
    if (match) return `${tickLabel(Number(match[1]))}，这个世界从 ${match[2]} 位居民和 ${match[3]} 个地点开始。`;

    match = text.match(/^At tick (\d+), (.+?) units of (.+?) moved from (.+?) to (.+?) under (.+?)\.$/);
    if (match) {
      return `${tickLabel(Number(match[1]))}，${match[2]} 单位${resourceLabel(match[3])}从${actorLabel(match[4])}转移到${actorLabel(match[5])}；记录类别是${domainLabel(match[6])}。`;
    }

    match = text.match(/^At tick (\d+), (.+?) moved from (.+?) to (.+?)\.$/);
    if (match) return `${tickLabel(Number(match[1]))}，${actorLabel(match[2])}从${locationLabel(match[3])}来到${locationLabel(match[4])}。`;

    match = text.match(/^At tick (\d+), (.+?) changed (.+?) from (.+?) to (.+?)\.$/);
    if (match) return `${tickLabel(Number(match[1]))}，${actorLabel(match[2])}的${mappedLabel(FIELD_LABELS, match[3], match[3])}从 ${match[4]} 变为 ${match[5]}。`;

    match = text.match(/^At tick (\d+), actor (.+?) was recorded as born\.$/);
    if (match) return `${tickLabel(Number(match[1]))}，${actorLabel(match[2])}出生并被记录进这个世界。`;

    match = text.match(/^At tick (\d+), (.+?) changed stage from (.+?) to (.+?)\.$/);
    if (match) return `${tickLabel(Number(match[1]))}，${actorLabel(match[2])}从“${stageLabel(match[3])}”成长为“${stageLabel(match[4])}”。`;

    match = text.match(/^At tick (\d+), (.+?) was recorded dead for reason (.+?)\.$/);
    if (match) return `${tickLabel(Number(match[1]))}，${actorLabel(match[2])}死亡；记录的直接原因是 ${match[3]}。`;

    match = text.match(/^At tick (\d+), (.+?) emitted signal (.+?)\.$/);
    if (match) return `${tickLabel(Number(match[1]))}，${actorLabel(match[2])}发出了一个信号。`;

    match = text.match(/^At tick (\d+), signal (.+?) arrived for (.+?)\.$/);
    if (match) return `${tickLabel(Number(match[1]))}，一个信号到达了${actorLabel(match[3])}。`;

    match = text.match(/^At tick (\d+), (.+?) recorded a shortage of (.+?)\.$/);
    if (match) return `${tickLabel(Number(match[1]))}，${actorLabel(match[2])}发现${resourceLabel(match[3])}短缺。`;

    match = text.match(/^At tick (\d+), (.+?) recorded (\d+) world observation\(s\)\.$/);
    if (match) return `${tickLabel(Number(match[1]))}，${actorLabel(match[2])}记录了 ${match[3]} 条自己实际看到的世界情况。`;

    match = text.match(/^At tick (\d+), (.+?) formed an interpretation from recorded observations\.$/);
    if (match) return `${tickLabel(Number(match[1]))}，${actorLabel(match[2])}根据自己看到的情况形成了解释。`;

    match = text.match(/^At tick (\d+), (.+?) updated belief (.+?) to (.+)\.$/);
    if (match) return `${tickLabel(Number(match[1]))}，${actorLabel(match[2])}更新了自己当时的看法。`;

    match = text.match(/^At tick (\d+), (.+?) recorded a source memory linked to (.+?)\.$/);
    if (match) {
      const source = match[3] === "an unknown perceived source"
        ? "一个身份未知的来源"
        : actorLabel(match[3].replace(/^perceived source\s+/, ""));
      return `${tickLabel(Number(match[1]))}，${actorLabel(match[2])}记住了一条来自${source}的信息。`;
    }

    match = text.match(/^At tick (\d+), (.+?) recorded memory change cause (.+?)\.$/);
    if (match) return `${tickLabel(Number(match[1]))}，${actorLabel(match[2])}记录了这次记忆变化的来源。`;

    match = text.match(/^At tick (\d+), (.+?) received current signal (.+?)\.$/);
    if (match) return `${tickLabel(Number(match[1]))}，${actorLabel(match[2])}收到了一个当前信号。`;

    match = text.match(/^At tick (\d+), a decision boundary opened for (.+?)\.$/);
    if (match) return `${tickLabel(Number(match[1]))}，${actorLabel(match[2])}开始考虑接下来要做什么。`;

    match = text.match(/^At tick (\d+), (.+?) generated (\d+) recorded candidate action\(s\)\.$/);
    if (match) return `${tickLabel(Number(match[1]))}，${actorLabel(match[2])}形成了 ${match[3]} 个可选行动。`;

    match = text.match(/^At tick (\d+), (.+?) selected candidate (.+?)\.$/);
    if (match) return `${tickLabel(Number(match[1]))}，${actorLabel(match[2])}从可选行动中作出了选择。`;

    match = text.match(/^At tick (\d+), (.+?) attempted recorded operation (.+?)\.$/);
    if (match) return `${tickLabel(Number(match[1]))}，${actorLabel(match[2])}尝试执行一项${domainLabel(match[3])}。`;

    match = text.match(/^At tick (\d+), (.+?)'s action settled as (.+?)\.$/);
    if (match) return `${tickLabel(Number(match[1]))}，${actorLabel(match[2])}这次行动的结果已经记录为“${domainLabel(match[3])}”。`;

    match = text.match(/^At tick (\d+), a lifecycle condition was recorded for (.+?)\.$/);
    if (match) return `${tickLabel(Number(match[1]))}，${actorLabel(match[2])}出现了生命阶段变化的条件。`;

    match = text.match(/^At tick (\d+), a lifecycle transition was attempted for (.+?)\.$/);
    if (match) return `${tickLabel(Number(match[1]))}，${actorLabel(match[2])}进入了一次生命阶段变化尝试。`;

    match = text.match(/^At tick (\d+), a lifecycle transition settled for (.+?)\.$/);
    if (match) return `${tickLabel(Number(match[1]))}，${actorLabel(match[2])}的生命阶段变化已经完成记录。`;

    match = text.match(/^At tick (\d+), an environment condition was recorded at (.+?)\.$/);
    if (match) return `${tickLabel(Number(match[1]))}，${locationLabel(match[2])}出现了环境变化条件。`;

    match = text.match(/^At tick (\d+), an environment transition was attempted at (.+?)\.$/);
    if (match) return `${tickLabel(Number(match[1]))}，${locationLabel(match[2])}进入了一次环境变化尝试。`;

    match = text.match(/^At tick (\d+), an environment transition settled at (.+?)\.$/);
    if (match) return `${tickLabel(Number(match[1]))}，${locationLabel(match[2])}的环境变化已经完成记录。`;

    match = text.match(/^At tick (\d+), (.+?) had a recorded (.+?) event\.$/);
    if (match) return `${tickLabel(Number(match[1]))}，${actorLabel(match[2])}留下了一条“${eventKindLabel(match[3])}”记录。`;

    if (/^At tick \d+,/.test(text)) {
      const tick = Number(text.match(/^At tick (\d+),/)?.[1]);
      return `${tickLabel(tick)}，系统留下了一条可追溯但尚未翻译的记录；完整原文可在技术记录中查看。`;
    }
    return text || "这条记录没有可展示的文字。";
  }

  function evidenceIds(item) {
    const found = new Set();
    const add = (value) => {
      if (typeof value === "string" && value.length > 0) found.add(value);
      if (Array.isArray(value)) value.forEach(add);
      if (isObject(value)) {
        if (typeof value.event_id === "string") add(value.event_id);
        if (typeof value.fact_event_id === "string") add(value.fact_event_id);
      }
    };
    if (typeof item === "string" || Array.isArray(item)) return [];
    if (!isObject(item)) return [];
    for (const key of [
      "evidence_event_id",
      "evidence_event_ids",
      "event_id",
      "event_ids",
      "fact_event_id",
      "fact_event_ids",
      "source_event_id",
      "settlement_event_id",
      "cause_event_id",
      "effect_event_id",
      "evidence",
    ]) {
      add(item[key]);
    }
    return Array.from(found);
  }

  function normalizeEvidenceRefs(value) {
    const refs = [];
    const seen = new Set();
    const add = (item) => {
      const eventId = typeof item === "string" ? item : item?.event_id;
      const runId = typeof item === "string" ? null : item?.run_id;
      const knowledgeAnchorEventId = typeof item === "string"
        ? null
        : item?.knowledge_anchor_event_id;
      if (typeof eventId !== "string" || !eventId) return;
      if (runId !== null && runId !== undefined && (typeof runId !== "string" || !runId)) return;
      if (
        knowledgeAnchorEventId !== null
        && knowledgeAnchorEventId !== undefined
        && (typeof knowledgeAnchorEventId !== "string" || !knowledgeAnchorEventId)
      ) return;
      const normalizedRunId = typeof runId === "string" ? runId : null;
      const normalizedKnowledgeAnchorEventId = typeof knowledgeAnchorEventId === "string"
        ? knowledgeAnchorEventId
        : null;
      const key = [
        normalizedRunId || "",
        eventId,
        normalizedKnowledgeAnchorEventId || "",
      ].join("\u0000");
      if (seen.has(key)) return;
      seen.add(key);
      refs.push({
        run_id: normalizedRunId,
        event_id: eventId,
        knowledge_anchor_event_id: normalizedKnowledgeAnchorEventId,
      });
    };
    if (Array.isArray(value)) value.forEach(add);
    else add(value);
    return refs;
  }

  function evidenceRefs(item) {
    if (isObject(item) && Object.prototype.hasOwnProperty.call(item, "evidence_refs")) {
      return normalizeEvidenceRefs(item.evidence_refs);
    }
    return normalizeEvidenceRefs(evidenceIds(item));
  }

  function evidenceButtons(ids, viewerMode = "audit", subjectId = null, label = "查看依据") {
    const wrapper = create("span", "evidence-links");
    const refs = normalizeEvidenceRefs(ids);
    refs.forEach((ref, index) => {
      const eventId = ref.event_id;
      const suffix = refs.length > 1 ? ` ${index + 1}` : "";
      const button = create("button", "evidence-button", `${label}${suffix}`);
      button.type = "button";
      button.dataset.eventId = eventId;
      if (ref.run_id) button.dataset.runId = ref.run_id;
      if (ref.knowledge_anchor_event_id) {
        button.dataset.knowledgeAnchorEventId = ref.knowledge_anchor_event_id;
      }
      button.title = `打开事件 ${eventId}`;
      button.setAttribute("aria-label", `${label}${suffix}`);
      button.addEventListener("click", () => {
        state.activeEvidenceTrigger = button;
        openEvidence(
          eventId,
          viewerMode,
          subjectId,
          ref.run_id,
          ref.knowledge_anchor_event_id,
        );
      });
      wrapper.append(button);
    });
    return wrapper;
  }

  function evidenceDisclosure(ids, viewerMode = "audit", subjectId = null, label = "查看依据") {
    const refs = normalizeEvidenceRefs(ids);
    if (refs.length <= 4) return evidenceButtons(refs, viewerMode, subjectId, label);
    const disclosure = create("details", "evidence-disclosure");
    disclosure.append(
      create("summary", null, `${refs.length} 条逐项依据`),
      evidenceButtons(refs, viewerMode, subjectId, label),
    );
    return disclosure;
  }

  function displayValue(value, key = "") {
    if (value === null) return "无";
    if (value === true) return "是";
    if (value === false) return "否";
    if (Array.isArray(value)) return `${value.length} 项`;
    if (isObject(value)) {
      if (Object.prototype.hasOwnProperty.call(value, "value")) return displayValue(value.value, key);
      return `${Object.keys(value).length} 个字段`;
    }
    if (typeof value === "number") return new Intl.NumberFormat("zh-CN").format(value);
    if (typeof value === "string") {
      const normalized = key.toLowerCase();
      if (normalized === "kind" || normalized.endsWith("_kind")) return eventKindLabel(value);
      if (normalized.includes("location")) return locationLabel(value);
      if (normalized === "stage" || normalized.endsWith("_stage")) return stageLabel(value);
      if (normalized === "resource") return resourceLabel(value);
      if (normalized.includes("actor_id")) return actorLabel(value);
      if (normalized.includes("account_id")) return actorLabel(value);
      if (normalized.includes("operation") || normalized === "status" || normalized === "outcome") return domainLabel(value, true);
      if (normalized === "scope") return value === "world" ? "全局事实" : value === "private" ? "人物私人记录" : value;
      if (normalized === "mode") return value === "audit" ? "全局审计" : value === "subject" ? "人物所知" : value;
    }
    return String(value);
  }

  function numeric(value, fallback = 0) {
    return typeof value === "number" && Number.isFinite(value) ? value : fallback;
  }

  function numberText(value, fallback = "未记录") {
    return typeof value === "number" && Number.isFinite(value)
      ? new Intl.NumberFormat("zh-CN").format(value)
      : String(fallback);
  }

  function eventPayload(event) {
    return isObject(event?.payload) ? event.payload : {};
  }

  function eventByKind(events, kind) {
    return events.find((event) => event?.kind === kind) || null;
  }

  function eventsByKind(events, kind) {
    return events.filter((event) => event?.kind === kind);
  }

  function describeCurrentSignal(signal) {
    if (!isObject(signal)) return "当时没有收到当前信号";
    const source = signal.source_identity_visible
      ? signalSourceLabel(signal.perceived_source_actor_id)
      : "一个当时无法识别身份的来源";
    const emitted = Number.isSafeInteger(signal.emitted_tick) ? `，该信号在${tickLabel(signal.emitted_tick)}发出` : "";
    return `当时收到了${physicalFormLabel(signal.physical_form)}；记录把它归在“${domainLabel(signal.operation_domain)}”类别，感知来源是${source}${emitted}`;
  }

  function describeObservationEvent(event) {
    const projection = eventPayload(event).projection || {};
    const actor = actorLabel(event?.actor_id || projection.actor_id);
    const location = locationLabel(projection.location_id || event?.location_id);
    if (Object.prototype.hasOwnProperty.call(projection, "marker_presence_detected")) {
      const patch = projection.visible_patch === "partial-shelf"
        ? "货架中当时可见的一小部分"
        : "自己当时能够看到的范围";
      const countText = Number.isFinite(projection.own_marker_count)
        ? `，并数到自己持有 ${projection.own_marker_count} 个交换标记`
        : "";
      return `${actor}在${location}通过受控观察查看了${patch}；在这次有限视野中，${projection.marker_presence_detected ? "检测到了交换标记" : "没有检测到交换标记"}${countText}。这只是他当时可及的观察范围，不能据此断言整个世界是否存在标记。`;
    }
    if (isObject(projection.cue)) {
      const details = [`当前目标是${cueTargetLabel(projection.cue)}`];
      const actorLocation = projection.actor_location_id || event?.location_id;
      if (actorLocation) details.push(`身体位于${locationLabel(actorLocation)}`);
      if (projection.actor_space_id) details.push(`身体在${civilizationSpaceLabel(projection.actor_space_id)}内`);
      if (Number.isFinite(projection.carried_mass_u64) && Number.isFinite(projection.carry_capacity_u64)) {
        details.push(`随身总负载为 ${numberText(projection.carried_mass_u64)}，身体容量为 ${numberText(projection.carry_capacity_u64)}`);
      }
      if (typeof projection.physically_accessible === "boolean") {
        details.push(projection.physically_accessible ? "目标在身体可及范围内" : "目标不在身体可及范围内");
      }
      if (projection.access_reason) {
        details.push(`物理可达性记录为${ACCESS_REASON_LABELS[projection.access_reason] || "一项已记录的物理条件"}`);
      }
      if (projection.body_blocker_actor_id) {
        details.push(`${actorLabel(projection.body_blocker_actor_id)}的身体当时占据相关访问路径`);
      }
      if (isObject(projection.target_object)) {
        const object = projection.target_object;
        details.push(`${civilizationObjectLabel(object.object_id)}是${OBJECT_KIND_LABELS[object.object_kind] || "实体物体"}`);
        if (typeof object.open === "boolean") details.push(object.open ? "该物体处于打开状态" : "该物体处于关闭状态");
        if (typeof object.locked === "boolean") details.push(object.locked ? "该物体的锁已经扣上" : "该物体没有上锁");
      }
      if (isObject(projection.portal)) {
        if (typeof projection.portal.open === "boolean") details.push(projection.portal.open ? "入口处于打开状态" : "入口处于关闭状态");
        if (typeof projection.portal.locked === "boolean") details.push(projection.portal.locked ? "入口的锁已经扣上" : "入口没有上锁");
      }
      if (typeof projection.adjacent === "boolean") details.push(projection.adjacent ? "目标地点与当前位置相邻" : "目标地点与当前位置不相邻");
      if (isObject(projection.current_signal)) details.push(describeCurrentSignal(projection.current_signal));
      return `${actor}只把自己在本轮实际可得的物理情境记入观察：${details.join("；")}。这份私人观察不包含未感知的世界字段。`;
    }
    if (projection.source_ref || projection.source_kind) {
      const sourceKinds = {
        record: "一份实体记录",
        physical_mark: "一个物理标记",
        telling: "一次实际收到的讲述或信号",
        demonstration: "一次当场观察到的示范",
        past_event: "一项当场观察到的过去行动",
      };
      const source = String(projection.source_ref || "").startsWith("object:")
        ? civilizationObjectLabel(projection.source_ref)
        : sourceKinds[projection.source_kind] || "一项实际接触到的实践来源";
      const detail = Array.isArray(projection.visible_mark_tokens)
        ? `，其中有 ${projection.visible_mark_tokens.length} 项当时可见的物理痕迹`
        : "";
      const response = isObject(projection.revision_response)
        ? `；同一次观察还包括一项后来实际发生的${eventKindLabel(projection.revision_response.kind)}`
        : "";
      return `${actor}在${location}实际接触了${source}${detail}${response}。观察记录只保存当时可见的来源形态，不把来源直接变成规则真值。`;
    }
    if (isObject(projection.target) || Array.isArray(projection.observed_response_event_ids)) {
      const target = isObject(projection.target) ? privateTargetLabel(projection.target) : "相关物理目标";
      const count = Array.isArray(projection.observed_response_event_ids)
        ? projection.observed_response_event_ids.length
        : 0;
      return `${actor}在${location}实际观察了与${target}有关的具体响应${count ? `，共引用 ${count} 条当时可见事件` : ""}。这只说明响应进入了本人的观察链。`;
    }
    const hasResourceProjection = [
      "local_accessible_food", "local_accessible_ore", "own_food", "own_ore", "own_stress",
    ].some((key) => Object.prototype.hasOwnProperty.call(projection, key));
    if (!hasResourceProjection) {
      return `${actor}在${location}留下了一份私人观察；服务没有向当前视图提供可安全展开的进一步字段，因此界面没有补写数值或动机。`;
    }
    const dependents = Array.isArray(projection.nearby_dependents_without_food)
      ? projection.nearby_dependents_without_food
      : [];
    const dependentText = dependents.length
      ? `；可见范围内还有 ${dependents.length} 位没有食物、需要照料的人：${dependents.map(actorLabel).join("、")}`
      : "；可见范围内没有发现缺少食物的受照料者";
    return `${actor}在${location}记录了自己当时实际可获得的信息：周围可取得食物 ${numberText(projection.local_accessible_food)} 单位、矿石 ${numberText(projection.local_accessible_ore)} 单位；自己持有食物 ${numberText(projection.own_food)} 单位、矿石 ${numberText(projection.own_ore)} 单位，压力记录为 ${numberText(projection.own_stress)}${dependentText}；${describeCurrentSignal(projection.current_signal)}。这些数值只是他的观察投影，不代表他看到了整个世界。`;
  }

  function describeInterpretationEvent(event, observation = null) {
    const payload = eventPayload(event);
    if (isObject(payload.practice_interpretation)) {
      const fragment = payload.practice_interpretation;
      const cue = isObject(fragment.cue) ? fragment.cue : {};
      const operation = isObject(fragment.operation_template) ? fragment.operation_template : {};
      const copy = fragment.interpretation_variant === "altered-copy"
        ? "形成了带有误解或改动的版本"
        : "按本人当时的理解形成了照原样复制的版本";
      const source = fragment.source_kind === "telling"
        ? (payload.source_identity_known ? "一次来源身份可辨认的实际讲述" : "一次来源身份不可辨认的实际讲述")
        : fragment.source_kind === "demonstration"
          ? "一次当场观察到的示范"
          : fragment.source_kind === "record" || fragment.source_kind === "physical_mark"
            ? civilizationObjectLabel(fragment.source_ref)
            : "一项实际观察到的来源";
      return `${actorLabel(event?.actor_id)}把${source}解释为与${cueTargetLabel(cue)}有关的实践片段，并${copy}；片段中的可尝试动作是${physicalOperationLabel(operation.operation, operation.object_id || operation.space_id || cue.target_id)}。这仍是本人解释，不是共享规则真值。`;
    }
    if (isObject(payload.interpreted_target)) {
      return `${actorLabel(event?.actor_id)}根据本地实际接触，对${privateTargetLabel(payload.interpreted_target)}形成了一份私人解释；该解释不会改变目标的物理状态、持有或访问条件。`;
    }
    if (isObject(payload.interpreted_response)) {
      const response = payload.interpreted_response.physical_response;
      return `${actorLabel(event?.actor_id)}把刚才观察到的具体响应解释为“${PHYSICAL_RESPONSE_LABELS[response] || "一种已记录的实际响应"}”。这项解释只属于本人。`;
    }
    if (isObject(payload.interpreted_cue)) {
      const signal = isObject(payload.interpreted_signal)
        ? `；同时把${describeCurrentSignal(payload.interpreted_signal)}纳入本轮解释`
        : "；本轮没有把当前信号纳入解释";
      return `${actorLabel(event?.actor_id)}把当前物理情境解释为${cueTargetLabel(payload.interpreted_cue)}${signal}。账本记录的不确定度为 ${numberText(payload.uncertainty_u64)}；这仍是本人解释。`;
    }
    if (Object.prototype.hasOwnProperty.call(payload, "interpreted_value")) {
      const subject = actorLabel(event?.actor_id);
      const valueText = typeof payload.interpreted_value === "boolean"
        ? (payload.interpreted_value ? "交换标记在自己当前可及范围内" : "交换标记不在自己当前可及范围内")
        : `观察所指的值是“${displayValue(payload.interpreted_value)}”`;
      return `${subject}根据上面的有限观察，把结果解释为“${valueText}”；账本记录的不确定度值为 ${numberText(payload.uncertainty_u64)}。`;
    }
    const observedSignal = observation?.payload?.projection?.current_signal;
    let signalText = "他没有把任何当前信号纳入这次解释";
    if (observedSignal) {
      signalText = payload.current_signal_actor_id
        ? `他把信号来源解释为${actorLabel(payload.current_signal_actor_id)}`
        : "他知道有信号到达，但无法识别来源身份";
    }
    return `${actorLabel(event?.actor_id)}把观察解释为：当前地点可取得食物 ${numberText(payload.interpreted_local_food)} 单位，自己持有食物 ${numberText(payload.interpreted_own_food)} 单位；${signalText}。账本记录的不确定度值为 ${numberText(payload.uncertainty_u64)}。`;
  }

  function describeBeliefEvent(event) {
    const payload = eventPayload(event);
    if (payload.belief_key === "marker-present-in-own-reach" || typeof payload.value !== "object" || payload.value === null) {
      const valueText = typeof payload.value === "boolean"
        ? (payload.value ? "交换标记在自己当前可及范围内" : "交换标记不在自己当前可及范围内")
        : `这项判断的值是“${displayValue(payload.value)}”`;
      const revision = payload.revises_event_id
        ? "这条看法直接修订了此前对同一问题的记录"
        : "这是账本中首次保存的这一看法";
      return `${actorLabel(event?.actor_id)}当时相信“${valueText}”，确定度记录值为 ${numberText(payload.certainty_u64)}。${revision}；它仍是人物看法，不是世界事实。`;
    }
    const value = payload.value || {};
    const location = String(payload.belief_key || "").startsWith("situation-at:")
      ? locationLabel(String(payload.belief_key).slice("situation-at:".length))
      : locationLabel(event?.location_id);
    const revision = payload.revises_event_id
      ? "这条看法修订了他此前对同一处境的记录"
      : "这是账本中首次保存的这一处境看法";
    return `${actorLabel(event?.actor_id)}当时形成的看法是：在${location}，周围可取得食物 ${numberText(value.local_accessible_food)} 单位，自己持有食物 ${numberText(value.own_food)} 单位，${value.signal_present ? "有当前信号" : "没有当前信号"}；确定度记录值为 ${numberText(payload.certainty_u64)}。${revision}。`;
  }

  function describeMemoryEvent(event) {
    const payload = eventPayload(event);
    const perceived = payload.perceived_source_event || {};
    const source = perceived.source_identity_visible
      ? signalSourceLabel(perceived.perceived_source_actor_id)
      : "身份未知的来源";
    const result = String(perceived.observable_result || "");
    const resultText = result.includes("food")
      ? "食物进入了自己的资源账户"
      : result.includes("ore") ? "矿石进入了自己的资源账户" : "一次可观察的资源变化已经发生";
    if (!isObject(payload.memory_event)) {
      return `${actorLabel(event?.actor_id)}记录到“${resultText}”，但来源身份当时不可见，因此没有形成可归因到具体人物的来源记忆；这里不会从全局事实反推出是谁。`;
    }
    const priority = payload.memory_event?.payload?.priority_u64;
    const priorityText = Number.isFinite(priority) ? `，内部优先度记录值为 ${priority}` : "";
    return `${actorLabel(event?.actor_id)}留下了一条来源记忆：他记得自己观察到“${resultText}”，并把物理来源辨认为${source}${priorityText}。这只说明他记住了来源，不代表这条记忆后来成为选择动机。`;
  }

  function describeCurrentQEvent(event) {
    const trace = eventPayload(event).trace || {};
    const source = signalSourceLabel(trace.actor_id);
    return `${actorLabel(event?.actor_id)}把刚到达的信号登记为本轮可以影响候选形成的当前请求；请求来源记为${source}，类别是“${domainLabel(trace.operation_domain)}”。`;
  }

  function describeCandidatesEvent(event, observation = null) {
    const candidates = Array.isArray(eventPayload(event).candidates) ? eventPayload(event).candidates : [];
    if (!candidates.length) return `${actorLabel(event?.actor_id)}的候选集合为空；这是一条不完整记录。`;
    const descriptions = candidates.map((candidate, index) => (
      `方案 ${index + 1} 是“${candidateActionLabel(candidate, event?.actor_id)}”；${candidateBasisLabel(candidate, observation)}；若执行成功，${candidateExpectedLabel(candidate)}`
    ));
    const memoryCount = Array.isArray(eventPayload(event).activated_memory_event_ids)
      ? eventPayload(event).activated_memory_event_ids.length
      : 0;
    const memoryText = memoryCount
      ? `本轮另有 ${memoryCount} 条本人来源记忆进入候选形成依据。`
      : "本轮没有激活本人此前的来源记忆。";
    return `${actorLabel(event?.actor_id)}基于上述观察形成了 ${candidates.length} 个可选方案：${descriptions.join("；")}。${memoryText}`;
  }

  function describeSelectionEvent(event, candidatesEvent = null) {
    const payload = eventPayload(event);
    const selected = payload.candidate || {};
    const candidates = Array.isArray(eventPayload(candidatesEvent).candidates)
      ? eventPayload(candidatesEvent).candidates
      : [];
    const unselectedSignatures = Array.isArray(payload.unselected_signatures) ? payload.unselected_signatures : [];
    const unselected = unselectedSignatures.map((signature) => {
      const candidate = candidates.find((item) => item?.signature === signature) || { signature };
      return `“${candidateActionLabel(candidate, event?.actor_id)}”`;
    });
    const alternatives = unselected.length
      ? `没有选择的方案是${unselected.join("、")}`
      : "当时没有其他候选方案";
    return `${actorLabel(event?.actor_id)}最终选择了“${candidateActionLabel(selected, event?.actor_id)}”；${alternatives}。为什么选中它：账本只证明系统按固定、可重放的选择规则在这组候选中记录了这一结果，没有记录人物的主观选择理由，因此不能推断饥饿、善意或其他动机。`;
  }

  function describeAttemptEvent(event, selectedEvent = null) {
    const payload = eventPayload(event);
    const candidate = eventPayload(selectedEvent).candidate || null;
    const action = operationActionLabel(payload, candidate, event?.actor_id);
    const target = payload.target_actor_id && payload.target_actor_id !== event?.actor_id
      ? `，行动对象是${signalSourceLabel(payload.target_actor_id)}`
      : "";
    return `${actorLabel(event?.actor_id)}随后实际尝试“${action}”${target}。尝试发生时的可行性检查结果是：${payload.feasible_at_attempt ? "执行条件允许" : "执行条件不允许"}。`;
  }

  function describeSettlementEvent(event, selectedEvent = null) {
    const payload = eventPayload(event);
    const candidate = eventPayload(selectedEvent).candidate || null;
    const action = operationActionLabel(payload, candidate, event?.actor_id);
    const completed = payload.status === "COMPLETED";
    return `${actorLabel(event?.actor_id)}尝试的“${action}”最终被记录为${completed ? "已完成" : "被拒绝"}；结算记录给出的理由是：${settlementReasonLabel(payload.reason)}。这个理由解释的是行动能否执行，不是人物为什么作出选择。`;
  }

  function describeResourceTransferEvent(event) {
    const payload = eventPayload(event);
    return `已结算的世界事实是：${numberText(payload.amount)} 单位${resourceLabel(payload.resource)}从${accountLabel(payload.source_account_id)}转移到${accountLabel(payload.destination_account_id)}；来源余额从 ${numberText(payload.source_before)} 变为 ${numberText(payload.source_after)}，接收方余额从 ${numberText(payload.destination_before)} 变为 ${numberText(payload.destination_after)}。`;
  }

  function describeBodyChangeEvent(event) {
    const payload = eventPayload(event);
    const field = payload.field === "stress" ? "压力" : payload.field === "last_consumed_tick" ? "上次进食时刻" : fieldLabel(payload.field || "身体状态");
    return `已结算的世界事实是：${actorLabel(event?.actor_id || payload.actor_id)}的${field}从 ${displayValue(payload.before)} 变为 ${displayValue(payload.after)}；记录原因是${settlementReasonLabel(payload.reason)}。`;
  }

  function describeMoveEvent(event) {
    const payload = eventPayload(event);
    return `已结算的世界事实是：${actorLabel(event?.actor_id || payload.actor_id)}从${locationLabel(payload.from_location_id)}移动到${locationLabel(payload.to_location_id)}。`;
  }

  function describeSignalEvent(event) {
    const payload = eventPayload(event);
    if (event?.kind === "signal_arrived") {
      const source = payload.source_identity_visible
        ? signalSourceLabel(payload.perceived_source_actor_id)
        : "当时无法识别身份的来源";
      return `${physicalFormLabel(payload.physical_form)}到达了${actorLabel(payload.recipient_actor_id)}所在地点；接收者能感知的来源是${source}，信号类别是“${domainLabel(payload.operation_domain)}”。`;
    }
    const recipient = payload.recipient_actor_id
      ? actorLabel(payload.recipient_actor_id)
      : "同一地点内符合条件的接收者";
    return `已结算的世界事实是：${actorLabel(payload.sender_actor_id || event?.actor_id)}发出了${physicalFormLabel(payload.physical_form)}，可由${recipient}接收；信号类别是“${domainLabel(payload.operation_domain)}”。`;
  }

  function describePhysicalSeedEvent(event) {
    const payload = eventPayload(event);
    if (event.kind === "physical_actor_seeded") {
      const actor = isObject(payload.actor) ? payload.actor : {};
      const space = payload.space_id ? `，身体位于${civilizationSpaceLabel(payload.space_id)}内` : "，身体位于公共地点范围";
      return `${tickLabel(event.tick)}的物理初态记录了${actorLabel(actor.actor_id)}位于${locationLabel(actor.location_id || event.location_id)}${space}，随身容量为 ${numberText(actor.carry_capacity_u64)}。这只陈述身体初态。`;
    }
    if (event.kind === "physical_space_seeded") {
      const space = isObject(payload.space) ? payload.space : {};
      return `${tickLabel(event.tick)}的物理初态记录了${civilizationSpaceLabel(space.space_id)}：它位于${locationLabel(space.parent_location_id || event.location_id)}，通过${civilizationObjectLabel(space.portal_object_id)}进出，容纳上限为 ${numberText(space.capacity_u64)}。`;
    }
    const object = isObject(payload.object) ? payload.object : {};
    const context = isObject(payload.resolved_context) ? payload.resolved_context : {};
    const place = context.carrier_actor_id
      ? `随${actorLabel(context.carrier_actor_id)}的身体移动`
      : context.space_id
        ? `留在${civilizationSpaceLabel(context.space_id)}内`
        : `留在${locationLabel(context.location_id || event.location_id)}`;
    return `${tickLabel(event.tick)}的物理初态记录了${civilizationObjectLabel(object.object_id)}：它是${OBJECT_KIND_LABELS[object.object_kind] || "实体物体"}，${place}。初态位置、保管和锁状态都不授予合法所有。`;
  }

  function describeObjectRelocationEvent(event) {
    const payload = eventPayload(event);
    const holderBefore = payload.before_holder_actor_id ? actorLabel(payload.before_holder_actor_id) : "无人实际持有";
    const holderAfter = payload.after_holder_actor_id ? actorLabel(payload.after_holder_actor_id) : "无人实际持有";
    const custodianBefore = payload.before_custodian_actor_id ? actorLabel(payload.before_custodian_actor_id) : "未记录具体保管者";
    const custodianAfter = payload.after_custodian_actor_id ? actorLabel(payload.after_custodian_actor_id) : "未记录具体保管者";
    return `${actorLabel(event?.actor_id)}实际移动了${civilizationObjectLabel(payload.object_id)}：从“${physicalLocationLabel(payload.before_location)}”变为“${physicalLocationLabel(payload.after_location)}”；实际持有从${holderBefore}变为${holderAfter}，保管记录从${custodianBefore}变为${custodianAfter}。这只陈述物理持有和保管变化，不判断权利。`;
  }

  function describeObjectStateEvent(event) {
    const payload = eventPayload(event);
    const object = civilizationObjectLabel(payload.object_id);
    if (payload.field === "open") {
      return `${actorLabel(event?.actor_id)}使${object}从${payload.before ? "打开" : "关闭"}状态变为${payload.after ? "打开" : "关闭"}状态。这是实际物体状态变化。`;
    }
    if (payload.field === "locked") {
      return `${actorLabel(event?.actor_id)}使${object}从${payload.before ? "上锁" : "未上锁"}状态变为${payload.after ? "上锁" : "未上锁"}状态。只有这项物理锁状态能形成相应硬约束。`;
    }
    return `${actorLabel(event?.actor_id)}改变了${object}的一项实际物理状态；当前词典没有进一步命名该字段。`;
  }

  function describeActorSpaceEvent(event) {
    const payload = eventPayload(event);
    const actor = actorLabel(payload.actor_id || event.actor_id);
    const portal = civilizationObjectLabel(payload.via_portal_object_id);
    if (payload.to_space_id) {
      return `${actor}的身体实际穿过${portal}，从空间外进入${civilizationSpaceLabel(payload.to_space_id)}。这条记录不推断是否得到社会许可。`;
    }
    return `${actor}的身体实际穿过${portal}，离开${civilizationSpaceLabel(payload.from_space_id)}。`;
  }

  function describeBodyBlockEvent(event) {
    const payload = eventPayload(event);
    const target = targetReferenceLabel(payload.target_id);
    if (payload.after_blocker_actor_id) {
      return `${actorLabel(payload.after_blocker_actor_id)}实际把身体置于${target}的访问路径上，形成物理阻拦；这项身体事实可以影响可达性，但不自动证明权利。`;
    }
    const prior = payload.before_blocker_actor_id ? actorLabel(payload.before_blocker_actor_id) : actorLabel(event.actor_id);
    return `${prior}的身体已经从${target}的访问路径移开，原有身体阻拦随之解除。`;
  }

  function describePracticeMemoryEvent(event) {
    const payload = eventPayload(event);
    const fragment = isObject(payload.fragment) ? payload.fragment : {};
    const source = fragment.source_kind === "telling"
      ? "一次实际收到的讲述或信号"
      : fragment.source_kind === "demonstration" || fragment.source_kind === "past_event"
        ? "一次实际观察到的行动"
        : civilizationObjectLabel(fragment.source_ref);
    const variant = fragment.interpretation_variant === "altered-copy"
      ? "带有误解或改动的版本"
      : "按本人当时理解照原样复制的版本";
    const action = physicalOperationLabel(
      fragment.operation_template?.operation,
      fragment.operation_template?.object_id || fragment.operation_template?.space_id || fragment.cue?.target_id,
    );
    const revision = event.kind === "practice_memory_revised"
      ? "；这份版本修订了本人此前保留的版本"
      : "";
    return `${actorLabel(event.actor_id)}把来自${source}的片段保存在私人记忆中，关联到${cueTargetLabel(fragment.cue)}，并记成${variant}；可尝试内容是${action}${revision}。记忆只能贡献普通候选。`;
  }

  function describeForgottenPracticeEvent(event) {
    const payload = eventPayload(event);
    return `${actorLabel(event.actor_id)}在经过 ${numberText(payload.elapsed_ticks)} 个时刻后遗忘了一份此前保留的实践片段；该片段从此不能再贡献候选。`;
  }

  function describeClaimEvent(event) {
    const payload = eventPayload(event);
    const claim = isObject(payload.claim) ? payload.claim : {};
    const control = ({ "exclusive-use": "排他使用", "shared-use": "共同使用" })[claim.control] || "一种本人记录的控制方式";
    const basis = ({
      "carried-and-kept": "曾随身携带并保存",
      "carried-and-maintained": "曾随身携带并维护",
      "reachable-object": "当时能够实际接触",
      "stored-and-maintained": "曾存放并维护",
      "found-unheld": "发现时无人随身持有",
      "entered-through-open-door": "曾从打开的门实际进入",
      "reachable-without-holder-consent": "当时能够接触且未取得保管者同意",
    })[claim.basis] || "本人记录的经历";
    const revision = payload.revises_event_id ? "，并修订了本人此前的版本" : "";
    return `${actorLabel(event.actor_id)}在自己的私人记录中对${privateTargetLabel(payload.target)}写下“${control}”的主张，根据是“${basis}”${revision}。这份主张不改变位置、门锁或他人的行动能力。`;
  }

  function describeExpectationEvent(event) {
    const payload = eventPayload(event);
    const response = payload.expected_response?.physical_response;
    const revision = payload.revises_event_id ? "，并修订了此前的个人预期" : "";
    return `${actorLabel(event.actor_id)}根据本人观察到的事件，预计与${privateTargetLabel(payload.target)}有关的行动后可能出现“${PHYSICAL_RESPONSE_LABELS[response] || "一种已记录的实际响应"}”；确定度记录为 ${numberText(payload.certainty_u64)}${revision}。预期不是他人的承诺。`;
  }

  function describePreparedEvent(event) {
    const payload = eventPayload(event);
    const mode = PREPARED_MODE_LABELS[payload.operation?.prepared_mode] || "采用一个普通行动方式";
    return `${actorLabel(event.actor_id)}私下准备在${cueTargetLabel(payload.target)}情境中${mode}；准备记录引用了 ${Array.isArray(payload.knowledge_event_ids) ? payload.knowledge_event_ids.length : "未记录"} 条本人已知事件。准备不等于选择、尝试或公开支持。`;
  }

  function describeStanceEvent(event) {
    const payload = eventPayload(event);
    const stance = ({ support: "支持", oppose: "反对", instrumental: "策略性考虑照做", uncertain: "尚未认可或仍不确定" })[payload.stance]
      || "一种本人记录的立场";
    const revision = payload.revises_event_id ? "，并修订了本人此前的立场版本" : "";
    return `${actorLabel(event.actor_id)}把自己对${cueTargetLabel(payload.target)}的私人立场记录为“${stance}”${revision}。知道一种实践、预测他人响应、准备照做与公开支持仍是不同记录。`;
  }

  function describeLifecycleEvent(event) {
    const payload = eventPayload(event);
    const subject = actorLabel(payload.subject_actor_id);
    if (event.kind === "lifecycle_condition_detected") {
      if (payload.condition === "body-and-local-stock-support-new-dependent") {
        return `生命过程检查在${locationLabel(event.location_id)}发现：${conditionLabel(payload.condition)}。这只是检测到形成新生命的物理条件，尚未表示出生已经发生。`;
      }
      return `生命过程检查在${locationLabel(event.location_id)}发现：${subject}满足“${conditionLabel(payload.condition)}”。这只是检测到条件，尚未表示变化已经发生。`;
    }
    if (event.kind === "lifecycle_attempted") {
      return `系统随后针对${subject}尝试执行上述生命阶段变化；这条尝试直接承接已检测到的条件，尚未成为最终事实。`;
    }
    return `针对${subject}的生命阶段变化被记录为${payload.status === "COMPLETED" ? "已完成" : "未完成"}；结算条件是“${conditionLabel(payload.condition)}”。真正的人口或身体变化由后续出生、成长或死亡事实证明。`;
  }

  function describeEnvironmentEvent(event) {
    const payload = eventPayload(event);
    const resource = resourceLabel(payload.resource);
    const source = accountLabel(payload.source_account_id || payload.account_id);
    const destination = payload.destination_account_id ? accountLabel(payload.destination_account_id) : "已损失资源账户";
    if (event.kind === "environment_condition_detected") {
      return `环境检查在${locationLabel(event.location_id)}发现：${source}中的${resource}满足“${conditionLabel(payload.condition)}”。这只是条件记录，资源尚未因此改变。`;
    }
    if (event.kind === "environment_attempted") {
      return `系统尝试把 ${numberText(payload.amount)} 单位${resource}从${source}移向${destination}；这一步仍是尝试，实际余额要以下游资源事实为准。`;
    }
    return `这次环境变化结算为${payload.status === "COMPLETED" ? "已完成" : "未完成"}，类别是“${domainLabel(payload.operation_domain)}”${payload.condition ? `，对应条件是“${conditionLabel(payload.condition)}”` : ""}。实际损失或转移仍由后续资源事实证明。`;
  }

  function describeRedactedObservedWorldEvent(event, contextEvents) {
    const projections = Array.isArray(eventPayload(event).subject_observation_projections)
      ? eventPayload(event).subject_observation_projections
      : [];
    const record = projections[0] || {};
    const projection = record.projection || {};
    const observation = contextEvents.find((item) => item?.event_id === record.observation_event_id);
    const observer = actorLabel(projection.actor_id);
    const observedWhen = observation ? tickLabel(observation.tick) : "后来的一次观察中";
    return `${observer}在${observedWhen}的观察中引用了这条${tickLabel(event.tick)}的“${eventKindLabel(event.kind)}”世界事实。人物视角只证明它进入了自己的观察因果链；其中的人物、资源、数量等原始载荷已经隐藏。随附的地点与资源投影属于整次局部观察，不能单独归因给这一条世界事实。`;
  }

  function describeEvent(event, contextEvents = []) {
    if (!isObject(event)) return "这条记录缺少可读内容。";
    const sameTickEvents = contextEvents.filter((item) => item?.tick === event.tick);
    const observation = eventByKind(sameTickEvents, "observation_recorded");
    const candidates = eventByKind(sameTickEvents, "candidates_generated");
    const selected = eventByKind(sameTickEvents, "candidate_selected");
    const payload = eventPayload(event);
    if (payload.raw_world_payload_redacted) {
      return describeRedactedObservedWorldEvent(event, contextEvents);
    }
    switch (event.kind) {
      case "world_initialized":
        return `世界在${tickLabel(event.tick)}建立，成为后续事件的共同起点。`;
      case "time_advanced":
        return `统一时间推进到${tickLabel(event.tick)}，由此允许本时刻的观察和行动发生。`;
      case "decision_boundary_opened":
        return `${actorLabel(event.actor_id)}在${locationLabel(event.location_id)}进入本轮选择时刻；这条记录只表示选择过程开始，后续记录才说明他看到了什么和选了什么。`;
      case "observation_recorded": return describeObservationEvent(event);
      case "interpretation_formed": return describeInterpretationEvent(event, observation);
      case "belief_updated": return describeBeliefEvent(event);
      case "source_memory_recorded": return describeMemoryEvent(event);
      case "memory_cause_recorded":
        return `${actorLabel(event.actor_id)}保存了一条说明本人记忆为何发生变化的私人来源记录；它只连接已发生的记忆变化，不推断未记录的心理动机。`;
      case "current_q_received": return describeCurrentQEvent(event);
      case "candidates_generated": return describeCandidatesEvent(event, observation);
      case "candidate_selected": return describeSelectionEvent(event, candidates);
      case "action_attempted": return describeAttemptEvent(event, selected);
      case "action_settled": return describeSettlementEvent(event, selected);
      case "resource_transferred": return describeResourceTransferEvent(event);
      case "actor_moved": return describeMoveEvent(event);
      case "body_state_changed": return describeBodyChangeEvent(event);
      case "signal_emitted":
      case "signal_arrived": return describeSignalEvent(event);
      case "actor_born":
        return `已结算的世界事实是：${actorLabel(payload.actor?.actor_id || payload.actor_id)}在${tickLabel(event.tick)}于${locationLabel(payload.actor?.location_id || event.location_id)}出生并进入世界记录，新资源账户从零开始。账本保留了身体来源证据，但这不预设家庭或亲属关系。`;
      case "actor_grew":
        return `已结算的世界事实是：${actorLabel(payload.actor_id || event.actor_id)}从“${stageLabel(payload.from_stage)}”成长到“${stageLabel(payload.to_stage)}”。`;
      case "actor_died":
        return `已结算的世界事实是：${actorLabel(payload.actor_id || event.actor_id)}死亡；账本记录的直接原因是${settlementReasonLabel(payload.reason)}。其资源仍保存在${locationLabel(payload.inventory_preserved_at_location_id)}的原账户中，这不表示继承或关系转移。`;
      case "resource_shortage_observed":
        return `${actorLabel(event.actor_id)}在自己的可见范围内观察到${resourceLabel(payload.resource)}短缺；这不等于整个世界都没有这种资源。`;
      case "physical_object_seeded":
      case "physical_space_seeded":
      case "physical_actor_seeded": return describePhysicalSeedEvent(event);
      case "object_relocated": return describeObjectRelocationEvent(event);
      case "object_state_changed": return describeObjectStateEvent(event);
      case "actor_space_changed": return describeActorSpaceEvent(event);
      case "body_block_changed": return describeBodyBlockEvent(event);
      case "practice_memory_recorded":
      case "practice_memory_revised": return describePracticeMemoryEvent(event);
      case "practice_memory_forgotten": return describeForgottenPracticeEvent(event);
      case "claim_version_recorded": return describeClaimEvent(event);
      case "response_expectation_recorded": return describeExpectationEvent(event);
      case "action_prepared": return describePreparedEvent(event);
      case "stance_recorded": return describeStanceEvent(event);
      case "lifecycle_condition_detected":
      case "lifecycle_attempted":
      case "lifecycle_settled": return describeLifecycleEvent(event);
      case "environment_condition_detected":
      case "environment_attempted":
      case "environment_settled": return describeEnvironmentEvent(event);
      default:
        return `${eventMetaText(event)}留下了一条“${eventKindLabel(event.kind)}”记录；当前展示没有足够的已验证字段继续解释，完整技术记录仍可下钻查看。`;
    }
  }

  function makeMetricCard(label, value, note, primary = false) {
    const card = create("div", `metric-card${primary ? " metric-card--primary" : ""}`);
    card.append(create("dt", null, label), create("dd", null, displayValue(value)));
    if (note) card.append(create("small", null, note));
    return card;
  }

  function renderWorldContext(source, population, resources, locations, movement) {
    elements.worldContext.replaceChildren(create("h3", null, "这个世界由什么构成"));

    const populationByLocation = locations.alive_population || locations.all_recorded_population || {};
    const locationBlock = create("section", "context-block");
    locationBlock.append(create("h4", null, "居民现在在哪里"));
    const locationList = create("ul", "location-list");
    const locationEntries = Object.entries(populationByLocation);
    const maxPopulation = Math.max(1, ...locationEntries.map(([, count]) => numeric(count)));
    if (!locationEntries.length) {
      locationList.append(create("li", "evidence-note", "目前没有地点分布记录。"));
    } else {
      for (const [locationId, count] of locationEntries) {
        const row = create("li", "location-row");
        const bar = create("span", "location-bar");
        const fill = create("span");
        fill.style.width = `${Math.max(0, Math.min(100, (numeric(count) / maxPopulation) * 100))}%`;
        bar.append(fill);
        row.append(create("span", null, locationLabel(locationId)), bar, create("strong", null, `${numberText(count)} 人`));
        locationList.append(row);
      }
    }
    locationBlock.append(locationList);

    const flowClassified = resources.flows?.classified || {};
    const changes = [
      ["出生", numberText(population.born)],
      ["成长", numberText(population.grew)],
      ["死亡", numberText(population.died ?? population.dead)],
      ["迁移", numberText(movement.count)],
      ["生产记录", numberText(flowClassified.production?.event_count)],
      ["照料供给", numberText(source.care?.transfer_event_count ?? source.metrics?.care?.transfer_event_count)],
    ];
    const changeBlock = create("section", "context-block");
    changeBlock.append(create("h4", null, "从开始到现在的变化"));
    const changeList = create("ul", "change-list");
    for (const [label, count] of changes) {
      const item = document.createElement("li");
      item.append(create("strong", null, count), document.createTextNode(label));
      changeList.append(item);
    }
    changeBlock.append(changeList);
    elements.worldContext.append(locationBlock, changeBlock);
  }

  function renderSummary(value) {
    const source = isObject(value?.summary) ? value.summary : value;
    elements.worldSummary.replaceChildren();
    elements.worldSummary.setAttribute("aria-busy", "false");
    if (!isObject(source) || Object.keys(source).length === 0) {
      elements.worldSummary.append(create("p", "empty-state", "当前时点没有可展示的世界摘要。"));
      elements.worldLead.textContent = "这个时刻还没有足够的记录形成世界概况。";
      elements.worldContext.replaceChildren(create("p", "empty-state", "暂无世界构成记录。"));
      return;
    }

    const metrics = isObject(source.metrics) ? source.metrics : source;
    const population = source.population || metrics.population || {};
    const resources = source.resources || metrics.resources || {};
    const locations = source.locations || metrics.locations || {};
    const movement = source.movement || metrics.movement || {};
    const tickValue = source.as_of_tick ?? source.tick ?? metrics.as_of_tick;
    const tick = Number.isSafeInteger(tickValue) ? tickValue : null;
    const alive = numberText(population.alive);
    const dependent = numberText(population.alive_by_stage?.dependent);
    const locationCount = numberText(locations.location_count);
    const resourceTotals = resources.current?.total_by_resource || {};
    const food = numberText(resourceTotals.food);
    const eventCount = numberText(source.journal?.event_count ?? metrics.event_count);

    elements.worldLead.textContent = tick === 0
      ? `世界刚刚建立：${alive} 位居民分布在 ${locationCount} 个地点，其中 ${dependent} 位仍需要照料。`
      : tick !== null
        ? `${tickLabel(tick)}，这里有 ${alive} 位居民，其中 ${dependent} 位需要照料；事件账本已经记录了 ${eventCount} 件事。`
        : `服务没有提供可验证的当前时刻；居民、地点和事件数量只按已返回字段显示，缺失项不会补成零。`;

    elements.worldSummary.append(
      makeMetricCard("当前居民", alive, "仍然存活的人数", true),
      makeMetricCard("需要照料", dependent, "尚不能独立行动"),
      makeMetricCard("生活地点", locationCount, "有居民或资源记录的地点"),
      makeMetricCard("全局食物储备", food, "包括环境与公共储备"),
      makeMetricCard("已经记录的事", eventCount, "事件账本中的记录数"),
    );
    renderWorldContext(source, population, resources, locations, movement);
  }

  function storyText(item) {
    if (typeof item === "string") return humanizeNarrativeText(item);
    if (!isObject(item)) return displayValue(item);
    for (const key of ["text", "sentence", "narrative", "summary", "title", "claim"]) {
      if (typeof item[key] === "string" && item[key]) return humanizeNarrativeText(item[key]);
    }
    return "这是一条有依据、但暂时没有简明文字的记录。";
  }

  function storyTick(item) {
    if (isObject(item?.tick_range) && Number.isSafeInteger(item.tick_range.start_tick)) {
      return item.tick_range.start_tick;
    }
    if (Number.isSafeInteger(item?.tick)) return item.tick;
    const text = typeof item === "string" ? item : item?.text;
    const match = typeof text === "string" ? text.match(/^At tick (\d+),/) : null;
    return match ? Number(match[1]) : null;
  }

  async function subjectEventDetail(eventId, subjectId) {
    if (!eventId || !subjectId) throw new Error("人物经历缺少可验证的事件或人物编号。");
    const cacheKey = `${subjectId}:${eventId}`;
    if (state.subjectDetailCache.has(cacheKey)) return state.subjectDetailCache.get(cacheKey);
    const pending = request(
      `/api/events/${encodeURIComponent(eventId)}${queryString({ viewer_mode: "subject", subject_id: subjectId })}`,
    ).then((payload) => {
      const actualMode = payload?.view?.mode || payload?.viewer?.mode || "subject";
      const actualSubject = payload?.view?.subject_id || payload?.viewer?.subject_id || subjectId;
      if (actualMode !== "subject" || actualSubject !== subjectId) {
        throw new Error("观察服务没有返回请求的人物视角，已拒绝用其他视角补写经历。");
      }
      return dataOf(payload);
    }).catch((error) => {
      state.subjectDetailCache.delete(cacheKey);
      throw error;
    });
    state.subjectDetailCache.set(cacheKey, pending);
    return pending;
  }

  function idsFromEvents(events) {
    return Array.from(new Set(events.map((event) => event?.event_id).filter(Boolean)));
  }

  function episodeClause(label, text, events) {
    return { label, text, event_ids: idsFromEvents(events.filter(Boolean)) };
  }

  function episodeFromSubjectTrace(
    group,
    detail,
    subjectId,
    knowledgeAnchorEventId,
  ) {
    const traceEvents = Array.isArray(detail?.causal_trace?.events) ? detail.causal_trace.events : [];
    const groupIds = new Set(group.event_ids);
    const directlyClaimedEvents = traceEvents.filter((event) => groupIds.has(event?.event_id));
    const tickEvents = directlyClaimedEvents.length
      ? directlyClaimedEvents
      : traceEvents.filter((event) => group.tick === null || event?.tick === group.tick);
    const boundary = eventByKind(tickEvents, "decision_boundary_opened");
    const observation = eventByKind(tickEvents, "observation_recorded");
    const interpretation = eventByKind(tickEvents, "interpretation_formed");
    const belief = eventByKind(tickEvents, "belief_updated");
    const sourceMemories = eventsByKind(tickEvents, "source_memory_recorded");
    const practiceMemories = tickEvents.filter((event) => [
      "practice_memory_recorded", "practice_memory_revised", "practice_memory_forgotten",
    ].includes(event?.kind));
    const claims = eventsByKind(tickEvents, "claim_version_recorded");
    const expectations = eventsByKind(tickEvents, "response_expectation_recorded");
    const stances = eventsByKind(tickEvents, "stance_recorded");
    const preparations = eventsByKind(tickEvents, "action_prepared");
    const currentQ = eventByKind(tickEvents, "current_q_received");
    const candidates = eventByKind(tickEvents, "candidates_generated");
    const selected = eventByKind(tickEvents, "candidate_selected");
    const attempt = eventByKind(tickEvents, "action_attempted");
    const settlement = eventByKind(tickEvents, "action_settled");
    const effects = tickEvents.filter((event) => [
      "resource_transferred",
      "actor_moved",
      "body_state_changed",
      "signal_emitted",
      "actor_born",
      "actor_grew",
      "actor_died",
      "signal_arrived",
      "object_relocated",
      "object_state_changed",
      "actor_space_changed",
      "body_block_changed",
    ].includes(event?.kind));

    if (!tickEvents.length) {
      throw new Error("人物视角返回的因果链中没有这一时刻的记录。");
    }

    const clauses = [];
    if (observation) {
      clauses.push(episodeClause("当时的处境与实际观察", describeObservationEvent(observation), [boundary, observation]));
    } else {
      clauses.push(episodeClause("当时发生了什么", describeEvent(tickEvents[0], tickEvents), [tickEvents[0]]));
    }

    const judgmentParts = [];
    if (interpretation) judgmentParts.push(describeInterpretationEvent(interpretation, observation));
    if (belief) judgmentParts.push(describeBeliefEvent(belief));
    for (const memory of sourceMemories) judgmentParts.push(describeMemoryEvent(memory));
    for (const memory of practiceMemories) judgmentParts.push(describeEvent(memory, tickEvents));
    for (const claim of claims) judgmentParts.push(describeClaimEvent(claim));
    for (const expectation of expectations) judgmentParts.push(describeExpectationEvent(expectation));
    for (const stance of stances) judgmentParts.push(describeStanceEvent(stance));
    for (const preparation of preparations) judgmentParts.push(describePreparedEvent(preparation));
    if (currentQ) judgmentParts.push(describeCurrentQEvent(currentQ));
    if (judgmentParts.length) {
      clauses.push(episodeClause(
        sourceMemories.length || practiceMemories.length || currentQ
          ? "判断、看法与可用记忆"
          : claims.length || expectations.length || stances.length || preparations.length
            ? "判断、预期、立场与行动准备"
            : "判断与当时看法",
        judgmentParts.join(" "),
        [
          interpretation, belief, ...sourceMemories, ...practiceMemories, ...claims,
          ...expectations, ...stances, ...preparations, currentQ,
        ],
      ));
    }
    if (candidates) {
      clauses.push(episodeClause(
        "当时有哪些可选方案",
        describeCandidatesEvent(candidates, observation),
        [candidates, ...sourceMemories, ...practiceMemories, ...preparations, currentQ],
      ));
    }
    if (selected) {
      clauses.push(episodeClause("作出的选择与理由边界", describeSelectionEvent(selected, candidates), [candidates, selected]));
    }
    if (attempt || settlement) {
      const actionText = [
        attempt ? describeAttemptEvent(attempt, selected) : "账本没有保存实际尝试记录。",
        settlement ? describeSettlementEvent(settlement, selected) : "记录目前只到尝试，尚无结算。",
      ].join(" ");
      clauses.push(episodeClause("实际动作与结算", actionText, [selected, attempt, settlement]));
    }
    if (effects.length) {
      clauses.push(episodeClause(
        "行动真正造成的结果",
        effects.map((event) => describeEvent(event, tickEvents)).join(" "),
        [settlement, ...effects],
      ));
    } else if (settlement) {
      const chosen = eventPayload(selected).candidate || null;
      const result = eventPayload(settlement).status === "COMPLETED"
        ? `本轮没有额外的资源、移动、信号或身体变化事件；已完成的“${operationActionLabel(eventPayload(settlement), chosen, subjectId)}”本身就是结算结果。`
        : "本轮行动未完成，因此没有产生后续世界事实。";
      clauses.push(episodeClause("行动真正造成的结果", result, [settlement]));
    }

    const causalKinds = [
      ["observation_recorded", "上面列出的实际观察"],
      ["interpretation_formed", "对观察的解释"],
      ["belief_updated", "当时形成的看法"],
      ["source_memory_recorded", "可用的来源记忆"],
      ["practice_memory_recorded", "新保留的实践片段"],
      ["practice_memory_revised", "修订后的实践片段"],
      ["practice_memory_forgotten", "被遗忘的实践片段"],
      ["claim_version_recorded", "本人写下的主张版本"],
      ["response_expectation_recorded", "本人对他人响应的预期"],
      ["stance_recorded", "本人记录的立场"],
      ["action_prepared", "本人准备采取的行动"],
      ["current_q_received", "本轮收到的当前请求"],
      ["candidates_generated", "具体候选方案"],
      ["candidate_selected", selected ? `选中“${candidateActionLabel(eventPayload(selected).candidate, subjectId)}”` : "选择记录"],
      ["action_attempted", "实际尝试"],
      ["action_settled", "行动结算"],
    ];
    const causalSteps = causalKinds.filter(([kind]) => eventByKind(tickEvents, kind)).map(([, label]) => label);
    if (effects.length) causalSteps.push("上面列出的世界结果");
    const tickIds = new Set(idsFromEvents(tickEvents));
    const tickEdges = (Array.isArray(detail?.causal_trace?.causal_edges) ? detail.causal_trace.causal_edges : [])
      .filter((edge) => tickIds.has(edge?.cause_event_id) && tickIds.has(edge?.effect_event_id));
    const redaction = detail?.redaction || {};
    const hidden = numeric(redaction.hidden_causal_edge_count);
    const boundaryText = hidden > 0
      ? `人物视角另隐藏了 ${hidden} 条他当时不可见的因果连接；没有把其他人的私人记录或未观察到的世界载荷补进来。`
      : "当前人物视角没有需要隐藏的额外因果连接，也没有载入其他人的私人记录。";
    const revisionText = belief && eventPayload(belief).revises_event_id
      ? "本轮看法还直接修订了此前的同类看法。"
      : "";
    clauses.push(episodeClause(
      "记录中的因果",
      `账本中可验证的顺序是：${causalSteps.join(" → ")}；本时刻可见 ${tickEdges.length} 条直接因果连接。${revisionText}${boundaryText}`,
      tickEvents,
    ));

    const projection = eventPayload(observation).projection || {};
    const location = locationLabel(projection.location_id || boundary?.location_id || tickEvents[0]?.location_id);
    const chosenAction = selected ? candidateActionLabel(eventPayload(selected).candidate, subjectId) : null;
    const settledStatus = settlement ? eventPayload(settlement).status : null;
    const lead = chosenAction
      ? `${actorLabel(subjectId)}在${location}完成了一轮有记录的判断与行动：在比较具体方案后选择了“${chosenAction}”，行动${settledStatus === "COMPLETED" ? "完成" : settledStatus === "REJECTED" ? "被拒绝" : "尚未结算"}。`
      : belief
        ? `${actorLabel(subjectId)}在${location}完成了一次有记录的观察与看法更新；下面分别说明他看到了什么、怎样解释，以及相信了什么。`
        : `${actorLabel(subjectId)}在${location}留下了一段可追溯的个人经历。`;
    for (const clause of clauses) {
      clause.evidence_refs = clause.event_ids.map((eventId) => ({
        event_id: eventId,
        knowledge_anchor_event_id: knowledgeAnchorEventId,
      }));
    }
    return {
      text: lead,
      event_ids: group.event_ids,
      knowledge_anchor_event_id: knowledgeAnchorEventId,
      tick_range: group.tick === null ? null : { start_tick: group.tick, end_tick: group.tick },
      display_episode_size: group.items.length,
      clauses,
      evidence_event_count: tickEvents.length,
    };
  }

  async function personEpisode(items, subjectId) {
    const grouped = [];
    for (const item of items) {
      const tick = storyTick(item);
      const rawText = typeof item === "string" ? item : String(item?.text || "");
      const startsNewChain = /decision boundary opened|lifecycle condition was recorded|environment condition was recorded/.test(rawText);
      let group = grouped.at(-1);
      if (!group || group.tick !== tick || startsNewChain) {
        group = { tick, items: [], event_ids: [] };
        grouped.push(group);
      }
      group.items.push(item);
      group.event_ids.push(...evidenceIds(item));
    }

    const selectedGroups = selectReadableStory(grouped, 14);
    const episodes = await Promise.all(selectedGroups.items.map(async (group) => {
      group.event_ids = Array.from(new Set(group.event_ids));
      const anchorId = group.event_ids.at(-1);
      if (!anchorId) {
        return {
          text: `${actorLabel(subjectId)}留下了一段个人经历，但这段记录没有可下钻的事件编号。`,
          event_ids: [],
          tick_range: group.tick === null ? null : { start_tick: group.tick, end_tick: group.tick },
          clauses: [episodeClause("详细内容暂不可读", "缺少事件编号，因此不能从人物视角验证并拼接具体内容。", [])],
        };
      }
      try {
        const detail = await subjectEventDetail(anchorId, subjectId);
        return episodeFromSubjectTrace(group, detail, subjectId, anchorId);
      } catch (error) {
        return {
          text: `${actorLabel(subjectId)}在${group.tick === null ? "这段时间" : tickLabel(group.tick)}留下了记录，但详细内容暂时无法安全读取。`,
          event_ids: group.event_ids,
          tick_range: group.tick === null ? null : { start_tick: group.tick, end_tick: group.tick },
          display_episode_size: group.items.length,
          clauses: [episodeClause(
            "详细内容暂不可读",
            `人物视角读取失败：${errorMessage(error)}。为了避免泄露隐藏事实，界面没有改用全局审计数据补写。`,
            [],
          )],
        };
      }
    }));
    return { items: episodes, omitted: selectedGroups.omitted };
  }

  function selectReadableStory(items, limit = 24) {
    if (items.length <= limit) return { items, omitted: 0 };
    return {
      items: [items[0], ...items.slice(-(limit - 1))],
      omitted: items.length - limit,
    };
  }

  async function renderStory(value, container, viewerMode = "audit", subjectId = null) {
    const rawItems = firstArray(value, ["sentences", "claims", "items", "story", "entries", "narrative"]);
    const personResult = viewerMode === "subject" ? await personEpisode(rawItems, subjectId) : null;
    const readableItems = personResult ? personResult.items : rawItems;
    if (viewerMode === "subject" && state.selectedActor !== subjectId) return;
    const selected = selectReadableStory(readableItems);
    container.replaceChildren();
    container.setAttribute("aria-busy", "false");
    if (!selected.items.length) {
      const item = create("li", "empty-state", "这个时刻还没有足够的事件形成可读故事。向前运行后再回来看看。");
      container.append(item);
      return;
    }
    for (const storyItem of selected.items) {
      const listItem = document.createElement("li");
      const ids = evidenceIds(storyItem);
      if (typeof storyItem?.claim_id === "string" && storyItem.claim_id) {
        listItem.dataset.claimId = storyItem.claim_id;
      }
      if (ids.length) listItem.dataset.evidenceEventIds = ids.join(",");
      const tick = storyTick(storyItem);
      if (tick !== null) listItem.append(create("time", "story-time", tickLabel(tick)));
      let readableText = storyText(storyItem);
      listItem.dataset.narrativeText = readableText;
      const tickPrefix = tick === null ? "" : `${tickLabel(tick)}，`;
      if (tickPrefix && readableText.startsWith(tickPrefix)) readableText = readableText.slice(tickPrefix.length);
      if (Array.isArray(storyItem?.clauses)) {
        const episode = create("article", "story-episode");
        episode.append(create("p", "story-text story-text--lead", readableText));
        const steps = create("dl", "episode-steps");
        for (const clause of storyItem.clauses) {
          const term = create("dt", null, clause.label || "这一步");
          const description = document.createElement("dd");
          description.append(create("p", null, clause.text || "这一步没有可读内容。"));
          const clauseRefs = evidenceRefs(clause);
          if (clauseRefs.length) {
            description.append(evidenceDisclosure(
              clauseRefs,
              viewerMode,
              subjectId,
              `查看“${clause.label || "这一步"}”的依据`,
            ));
          } else {
            description.append(create("span", "evidence-note", "这一说明只陈述缺失边界，没有补写事件内容。"));
          }
          steps.append(term, description);
        }
        episode.append(steps);
        listItem.append(episode);
      } else {
        listItem.append(create("span", "story-text", readableText));
      }
      if (ids.length && !Array.isArray(storyItem?.clauses)) {
        const episodeSize = numeric(storyItem?.display_episode_size);
        if (episodeSize > 1) {
          listItem.append(
            evidenceDisclosure(ids, viewerMode, subjectId, "查看这段经历的依据"),
            create("span", "evidence-note", `这段话合并了同一时刻的 ${episodeSize} 条个人记录。`),
          );
        } else {
          listItem.append(evidenceDisclosure(ids, viewerMode, subjectId));
        }
      } else if (!Array.isArray(storyItem?.clauses)) {
        listItem.append(create("span", "evidence-note", "这条展示没有可用的下钻编号。"));
      } else {
        listItem.append(create(
          "span",
          "episode-evidence-note evidence-note",
          `本段由当前人物视角可见的 ${numeric(storyItem.evidence_event_count, ids.length)} 条事件共同支持；每一步都可单独下钻。`,
        ));
      }
      container.append(listItem);
    }
    const omittedByService = numeric(value?.omitted_visible_event_count);
    const omitted = selected.omitted + numeric(personResult?.omitted) + omittedByService;
    if (omitted > 0) {
      container.append(create("li", "evidence-note", `为便于阅读，这里收起了 ${omitted} 条较早记录；完整事件仍保存在研究与审计工具中。`));
    }
  }

  function peopleItems(value) {
    if (Array.isArray(value)) return value;
    if (!isObject(value)) return [];
    for (const key of ["people", "actors", "items", "residents"]) {
      const candidate = value[key];
      if (Array.isArray(candidate)) return candidate;
      if (isObject(candidate)) {
        return Object.entries(candidate).map(([actorId, item]) =>
          isObject(item) ? { actor_id: actorId, ...item } : { actor_id: actorId, value: item },
        );
      }
    }
    return [];
  }

  function actorIdentity(person, index) {
    if (!isObject(person)) return `person-${index}`;
    return person.actor_id || person.person_id || person.id || `person-${index}`;
  }

  function personName(person, index = 0) {
    const actorId = actorIdentity(person, index);
    const raw = isObject(person) ? person.display_name || person.name || actorId : actorId;
    return actorLabel(raw);
  }

  const CIVILIZATION_OBJECT_LABELS = Object.freeze({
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
  });

  const CIVILIZATION_SPACE_LABELS = Object.freeze({
    "space:cedar-house": "雪松屋内",
    "space:mine-chamber": "已开采矿室",
  });

  const PRACTICE_LABELS = Object.freeze({
    object_access: "接触或拿取物品",
    object_return: "归还物品",
    object_response: "对物品相关行动作出响应",
    container_access: "开合容器或门",
    object_lock: "改变锁的状态",
    object_unlock: "解开物体的锁",
    body_block: "用身体阻拦访问路径",
    body_unblock: "退出身体阻拦位置",
    space_entry: "进入空间",
    space_exit: "离开空间",
    signal_response: "对进入信号作出响应",
    expression: "作出物理表达",
    remain: "留在原处",
    travel: "移动到另一地点",
  });

  const STANCE_TEXT = Object.freeze({
    support: "支持",
    oppose: "反对",
    instrumental: "只因眼前策略而考虑照做",
    uncertain: "尚未认可或仍不确定",
  });

  const COPY_TEXT = Object.freeze({
    "literal-copy": "按当时理解照原样保留",
    "altered-copy": "以发生偏差的版本保留",
  });

  function civilizationObjectLabel(value) {
    if (value === null || value === undefined || value === "") return "未注明物体";
    return CIVILIZATION_OBJECT_LABELS[String(value)] || "一件已记录物体";
  }

  function civilizationSpaceLabel(value) {
    if (value === null || value === undefined || value === "") return "外部公共地点";
    return CIVILIZATION_SPACE_LABELS[String(value)] || "一个已记录空间";
  }

  function physicalFormLabel(value) {
    return mappedLabel(PHYSICAL_FORM_LABELS, value, "一种可被感知的身体、声音或物体信号");
  }

  function practiceLabel(value) {
    return mappedLabel(PRACTICE_LABELS, value, "一项当时可选的行动");
  }

  function makeFactCard(title, sentence, ids, viewerMode = "audit", subjectId = null, tag = "") {
    const card = create("article", "fact-card");
    const heading = create("h4", "fact-card__heading");
    heading.append(create("strong", null, title));
    if (tag) heading.append(create("span", null, tag));
    card.append(heading, create("p", "fact-card__sentence", sentence));
    if (ids.length) {
      const evidence = create("div", "fact-card__evidence");
      evidence.append(evidenceDisclosure(ids, viewerMode, subjectId, "核对这句话的依据"));
      card.append(evidence);
    } else {
      card.append(create("p", "evidence-note", "服务没有为这句话提供可下钻的事件编号；界面不会补造依据。"));
    }
    return card;
  }

  function renderCivilizationObjects(items) {
    elements.civilizationObjects.replaceChildren();
    elements.civilizationObjects.setAttribute("aria-busy", "false");
    if (!items.length) {
      elements.civilizationObjects.append(create("p", "empty-state", "这个运行没有启用可审计的实体物品层。"));
      return;
    }
    for (const item of items) {
      const name = civilizationObjectLabel(item.object_id);
      const context = isObject(item.resolved_context) ? item.resolved_context : {};
      const direct = isObject(item.physical_location) ? item.physical_location : {};
      let place;
      if (context.carrier_actor_id) {
        place = direct.kind === "inside_object"
          ? `装在${civilizationObjectLabel(direct.id)}内，并随${actorLabel(context.carrier_actor_id)}的身体移动`
          : `正由${actorLabel(context.carrier_actor_id)}随身携带`;
      } else if (context.space_id) {
        place = `留在${civilizationSpaceLabel(context.space_id)}内`;
      } else {
        place = `留在${locationLabel(context.location_id || direct.id)}`;
      }
      const facts = [`${name}${place}`];
      facts.push(context.carrier_actor_id
        ? `实际随身持有者是${actorLabel(context.carrier_actor_id)}`
        : "当前没有实际随身持有者");
      if (item.actual_custodian_actor_id) {
        facts.push(`当前保管记录指向${actorLabel(item.actual_custodian_actor_id)}，这项记录本身不授予权限`);
      } else {
        facts.push("当前没有记录具体保管者");
      }
      if (Number.isFinite(item.mass_u64)) facts.push(`物体质量记为 ${numberText(item.mass_u64)}`);
      if (item.object_kind === "container" || item.object_kind === "portal") {
        facts.push(item.open ? "现在处于打开状态" : "现在处于关闭状态");
        if (item.object_kind === "container" && Number.isFinite(item.capacity_u64)) {
          facts.push(`容器内部容量记为 ${numberText(item.capacity_u64)}`);
        }
        if (item.locked) facts.push(`锁已经扣上${item.key_object_id ? `，需要实际取得${civilizationObjectLabel(item.key_object_id)}才能解锁` : ""}`);
        else if (item.key_object_id) facts.push("锁目前没有扣上");
      }
      if (item.trace_medium && item.trace_medium !== "none") {
        const medium = item.trace_medium === "physical_mark" ? "物理标记" : item.trace_medium === "record" ? "实体记录" : "实体痕迹";
        const count = Array.isArray(item.mark_tokens) ? item.mark_tokens.length : 0;
        facts.push(`${medium}上保留了 ${count} 项可观察痕迹；痕迹需要被具体人物实际接触和解释后才可能进入私人记忆`);
      }
      if (item.body_blocker_actor_id) facts.push(`${actorLabel(item.body_blocker_actor_id)}正以身体形成物理阻拦`);
      elements.civilizationObjects.append(
        makeFactCard(name, `${facts.join("；")}。`, evidenceIds(item), "audit", null, "物理事实"),
      );
    }
  }

  function renderCivilizationSpaces(items) {
    elements.civilizationSpaces.replaceChildren();
    elements.civilizationSpaces.setAttribute("aria-busy", "false");
    if (!items.length) {
      elements.civilizationSpaces.append(create("p", "empty-state", "这个运行没有启用可进入的独立空间。"));
      return;
    }
    for (const item of items) {
      const name = civilizationSpaceLabel(item.space_id);
      const occupants = Array.isArray(item.occupant_actor_ids) ? item.occupant_actor_ids : [];
      const portal = isObject(item.portal_physical_state) ? item.portal_physical_state : {};
      const occupancy = occupants.length
        ? `里面实际有${occupants.map(actorLabel).join("、")}`
        : "里面当前没有人物";
      const access = portal.locked
        ? "入口的锁已经扣上，进入会被物理约束阻止"
        : portal.open
          ? "入口打开且未上锁，单凭社会表达不会形成空气墙"
          : "入口关闭但未上锁，必须先实际打开入口";
      const block = portal.body_blocker_actor_id
        ? `；${actorLabel(portal.body_blocker_actor_id)}还站在入口形成身体阻拦`
        : "";
      elements.civilizationSpaces.append(
        makeFactCard(
          name,
          `${name}位于${locationLabel(item.parent_location_id)}；${occupancy}；${access}${block}。`,
          evidenceIds(item),
          "audit",
          null,
          `容量 ${item.capacity_u64 ?? "未注明"}`,
        ),
      );
    }
  }

  function renderCivilizationExpressions(items) {
    elements.civilizationExpressions.replaceChildren();
    elements.civilizationExpressions.setAttribute("aria-busy", "false");
    const visible = [...items].reverse();
    if (!visible.length) {
      elements.civilizationExpressions.append(create("p", "empty-state", "截至这个时刻，没有可展示的人物公开信号。"));
      return;
    }
    for (const item of visible) {
      const recipient = item.recipient_actor_id ? `，对象是${actorLabel(item.recipient_actor_id)}` : "";
      const visibility = item.source_identity_visible === true
        ? "接收者可辨认来源身份"
        : item.source_identity_visible === false
          ? "接收者当时无法辨认来源身份"
          : "当前摘要没有说明接收者能否辨认来源身份";
      elements.civilizationExpressions.append(
        makeFactCard(
          `${tickLabel(item.tick)} · ${actorLabel(item.sender_actor_id)}`,
          `全局账本记录${actorLabel(item.sender_actor_id)}实际做出了“${physicalFormLabel(item.physical_form)}”${recipient}；${visibility}。这项物理表达不等于全体同意，也不会自行阻止动作。`,
          evidenceIds(item),
          "audit",
          null,
          "物理信号 · 审计视角",
        ),
      );
    }
  }

  function renderCivilizationCarrying(entries) {
    elements.civilizationCarrying.replaceChildren();
    elements.civilizationCarrying.setAttribute("aria-busy", "false");
    const rows = isObject(entries) ? Object.entries(entries) : [];
    if (!rows.length) {
      elements.civilizationCarrying.append(create("p", "empty-state", "服务没有提供随身总负载与身体容量摘要；界面不会用零补空白。"));
      return;
    }
    for (const [actorId, item] of rows) {
      const explicitEvidence = evidenceIds(item);
      const sentence = `${actorLabel(actorId)}当前身体统一承载的物体与可携资源总负载为 ${numberText(item?.carried_mass_u64)}，其中物体为 ${numberText(item?.carried_object_mass_u64)}、可携资源为 ${numberText(item?.carried_fungible_mass_u64)}；身体容量为 ${numberText(item?.carry_capacity_u64)}。容器内物品仍计入同一身体负载。`;
      const card = makeFactCard(actorLabel(actorId), sentence, explicitEvidence, "audit", null, "物理容量");
      if (!explicitEvidence.length) {
        card.append(create(
          "p",
          "evidence-note",
          "当前服务尚未为这项容量摘要提供逐句事件编号；界面没有把附近物体的位置依据冒充为容量证明。",
        ));
      }
      elements.civilizationCarrying.append(card);
    }
  }

  function experimentReportItems(value) {
    if (!isObject(value)) return [];
    const candidate = value.experiment_reports || value.validation_reports || value.experiments;
    if (Array.isArray(candidate)) return candidate;
    if (isObject(candidate)) {
      return Object.entries(candidate).map(([experimentId, report]) => (
        isObject(report) ? { experiment_id: experimentId, ...report } : { experiment_id: experimentId }
      ));
    }
    return [];
  }

  function renderExperimentReports(value) {
    elements.civilizationExperiments.replaceChildren();
    elements.civilizationExperiments.setAttribute("aria-busy", "false");
    const reports = experimentReportItems(value)
      .filter((report) => /^E1[0-5]$/.test(String(report?.experiment_id || report?.id || "")))
      .sort((left, right) => String(left.experiment_id || left.id).localeCompare(String(right.experiment_id || right.id)));
    if (!reports.length) {
      elements.civilizationExperiments.append(create(
        "p",
        "empty-state",
        "当前观察 API 没有返回 E10–E15 报告包，因此这里不显示或猜测实验 verdict。",
      ));
      return;
    }
    for (const report of reports) {
      const experimentId = String(report.experiment_id || report.id);
      const verdict = String(report.verdict || report.status || "INCONCLUSIVE").toUpperCase();
      const safeVerdict = ["PASS", "FAIL", "INCONCLUSIVE"].includes(verdict) ? verdict : "INCONCLUSIVE";
      const sentences = Array.isArray(report.sentences) ? report.sentences : [];
      const integrity = isObject(report.artifact_integrity)
        ? report.artifact_integrity
        : isObject(report.integrity)
          ? report.integrity
          : isObject(report.verification)
            ? report.verification
            : {};
      const integrityVerified = integrity.verified === true
        && typeof (integrity.report_hash || report.report_hash) === "string"
        && typeof (integrity.manifest_hash || report.manifest_hash) === "string";
      if (!integrityVerified) {
        elements.civilizationExperiments.append(makeFactCard(
          experimentId,
          "服务返回了实验条目，但没有同时提供已验证的报告哈希与 manifest 哈希；界面已拒绝展示 verdict。",
          [],
          "audit",
          null,
          "拒绝展示",
        ));
        continue;
      }
      if (sentences.length) {
        for (const sentence of sentences) {
          const text = typeof sentence === "string" ? sentence : sentence?.text;
          const refs = evidenceRefs(sentence);
          const sentenceAccepted = typeof text === "string" && text.trim() && refs.length;
          elements.civilizationExperiments.append(makeFactCard(
            experimentId,
            sentenceAccepted
              ? text.trim()
              : "报告返回了一条缺少自然语言正文或逐句事件依据的记录；界面拒绝补写结论。",
            refs,
            "audit",
            null,
            sentenceAccepted ? safeVerdict : "拒绝句子",
          ));
        }
        continue;
      }
      const summary = report.natural_language_summary || report.summary_text;
      const reportEvidence = evidenceRefs(report);
      const summaryAccepted = typeof summary === "string" && summary.trim() && reportEvidence.length;
      elements.civilizationExperiments.append(makeFactCard(
        experimentId,
        summaryAccepted
          ? summary.trim()
          : "报告没有同时提供自然语言摘要与逐句事件依据；界面没有据此编造机制说明或展示 verdict。",
        reportEvidence,
        "audit",
        null,
        summaryAccepted ? safeVerdict : "拒绝摘要",
      ));
    }
  }

  function recognitionItems(value) {
    if (!isObject(value)) return [];
    if (Array.isArray(value.patterns)) return value.patterns;
    if (isObject(value.patterns)) return Object.entries(value.patterns).map(([kind, item]) => ({ kind, ...item }));
    if (Array.isArray(value.recognized_patterns)) return value.recognized_patterns;
    if (isObject(value.categories)) {
      return Object.entries(value.categories).flatMap(([kind, items]) =>
        (Array.isArray(items) ? items : []).map((item) => ({ kind, ...item }))
      );
    }
    if (isObject(value.recognition)) return recognitionItems(value.recognition);
    return [];
  }

  function recognitionKindLabel(value) {
    return RECOGNITION_CATEGORY_LABELS[String(value)] || ({
      property_practice: "产权惯行",
      rule_transmission: "规则传承",
    })[String(value)] || "事件模式";
  }

  function recognitionScopeLabel(value) {
    if (value === "global") return "当前完整事件链";
    return targetReferenceLabel(value);
  }

  function countAgainst(observed, observedKey, threshold, thresholdKey, noun) {
    return `${noun}${numberText(observed?.[observedKey])}，门槛${numberText(threshold?.[thresholdKey])}`;
  }

  function recognitionSentence(item) {
    if (typeof item.natural_language === "string" && /[\u3400-\u9fff]/.test(item.natural_language)) {
      return item.natural_language.trim();
    }
    const category = String(item.category || item.kind || "");
    const name = recognitionKindLabel(category);
    const scope = recognitionScopeLabel(item.scope_ref);
    const status = String(item.status || "INCONCLUSIVE").toUpperCase();
    const threshold = isObject(item.threshold) ? item.threshold : {};
    const observed = isObject(item.observed) ? item.observed : {};
    let measurements;
    if (category === "contested_control_practice") {
      measurements = [
        countAgainst(observed, "distinct_claim_actor_count", threshold, "minimum_distinct_claim_actor_count", "写下主张的不同人物数"),
        countAgainst(observed, "distinct_current_claim_count", threshold, "minimum_distinct_current_claim_count", "并存的当前主张数"),
        countAgainst(observed, "completed_physical_interaction_count", threshold, "minimum_completed_physical_interaction_count", "已完成物理互动数"),
      ].join("；");
    } else if (category === "practice_transmission") {
      measurements = [
        countAgainst(observed, "retained_or_revised_memory_count", threshold, "minimum_retained_or_revised_memory_count", "保留或修订的私人片段数"),
        countAgainst(observed, "complete_memory_to_effect_chain_count", threshold, "minimum_complete_memory_to_effect_chain_count", "完整记忆到物理结果链数"),
        countAgainst(observed, "distinct_receiving_actor_count", threshold, "minimum_distinct_receiving_actor_count", "不同接收人物数"),
      ].join("；");
    } else if (category === "dissent_distribution") {
      measurements = [
        countAgainst(observed, "distinct_actor_count", threshold, "minimum_distinct_actor_count", "有记录立场的人物数"),
        countAgainst(observed, "distinct_stance_count", threshold, "minimum_distinct_stance_count", "不同立场种类数"),
        `明确反对记录数${numberText(observed.recorded_opposition_count)}`,
      ].join("；");
    } else if (category === "exclusion_trajectory") {
      measurements = [
        countAgainst(observed, "concrete_denial_episode_count", threshold, "minimum_concrete_denial_episode_count", "具体拒绝或物理阻拦片段数"),
        countAgainst(observed, "distinct_tick_count", threshold, "minimum_distinct_tick_count", "不同发生时刻数"),
        countAgainst(observed, "distinct_actor_count", threshold, "minimum_distinct_actor_count", "涉及人物数"),
      ].join("；");
    } else if (category === "stable_cooperation_boundary") {
      measurements = [
        `达到门槛的稳定人物对${numberText(observed.stable_pair_count)}`,
        countAgainst(observed, "boundary_actor_count", threshold, "minimum_boundary_actor_count", "边界内人物数"),
        countAgainst(observed, "recorded_interaction_count", threshold, "minimum_recorded_interaction_count_per_pair", "实际互动数"),
        countAgainst(observed, "distinct_tick_count", threshold, "minimum_distinct_tick_count_per_pair", "不同发生时刻数"),
      ].join("；");
    } else {
      measurements = "服务没有提供当前词典能够安全翻译的预设计数";
    }
    const conclusion = status === "RECOGNIZED"
      ? `只读识别器据此把${scope}标记为“${name}”`
      : `这些记录尚未达到“${name}”的预设门槛，因此结论保持为证据不足`;
    return `${scope}的已返回计数为：${measurements}。${conclusion}；这个事后标签不授予权限，也不进入人物选择。`;
  }

  function renderCivilizationPatterns(value) {
    elements.civilizationPatterns.replaceChildren();
    elements.civilizationPatterns.setAttribute("aria-busy", "false");
    const recognition = isObject(value?.recognition) ? value.recognition : null;
    const integrityAccepted = value?.recognition_is_read_only === true
      && recognition?.authorization_effect === "none"
      && recognition?.input_integrity?.read_only_verified === true
      && recognition?.privacy_boundary?.private_payloads_emitted === false;
    if (!integrityAccepted) {
      elements.civilizationPatterns.append(create(
        "p",
        "empty-state",
        "识别结果没有同时提供只读、零授权影响和不输出私人载荷的完整证明；界面已拒绝展示结论。",
      ));
      return;
    }
    const items = recognitionItems(value);
    if (!items.length) {
      elements.civilizationPatterns.append(create("p", "empty-state", "识别器没有返回可展示的结论；界面不会用无证据结论补空白。"));
      return;
    }
    for (const item of items) {
      const name = recognitionKindLabel(item.kind || item.category || item.pattern_kind || item.pattern_id);
      const status = String(item.status || "INCONCLUSIVE").toUpperCase();
      const verdict = String(item.verdict || "INCONCLUSIVE").toUpperCase();
      const itemEvidence = evidenceIds(item);
      const itemContractAccepted = ["RECOGNIZED", "INCONCLUSIVE"].includes(status)
        && ((status === "RECOGNIZED" && verdict === "PASS") || (status === "INCONCLUSIVE" && verdict === "INCONCLUSIVE"))
        && item.non_authorizing === true
        && (status !== "RECOGNIZED" || itemEvidence.length > 0);
      if (!itemContractAccepted) {
        elements.civilizationPatterns.append(makeFactCard(
          name,
          "识别器返回的状态、verdict、非授权标记或证据列表不符合展示契约，界面已拒绝把它解释为结论。",
          [],
          "audit",
          null,
          "拒绝展示",
        ));
        continue;
      }
      elements.civilizationPatterns.append(
        makeFactCard(
          `${name} · ${recognitionScopeLabel(item.scope_ref)}`,
          recognitionSentence(item),
          itemEvidence,
          "audit",
          null,
          status === "RECOGNIZED" ? "有证据识别" : "证据不足",
        ),
      );
    }
  }

  function renderCivilization(value) {
    state.civilization = isObject(value) ? value : null;
    const enabled = Boolean(value?.enabled);
    elements.civilizationStatus.dataset.enabled = String(enabled);
    if (!enabled) {
      elements.civilizationStatus.textContent = "当前运行使用旧版物理层；E10–E15 运行会在这里展示物、容器、住处、主张与实践传承。";
      renderCivilizationObjects([]);
      renderCivilizationSpaces([]);
      renderCivilizationExpressions([]);
      renderCivilizationPatterns(null);
      renderCivilizationCarrying(null);
      renderExperimentReports(null);
      return;
    }
    const physical = isObject(value.physical) ? value.physical : {};
    const recognitionStatus = value.recognition_is_read_only === true
      ? "识别器同时返回了只读完整性标记"
      : "识别器尚未提供可接受的只读完整性标记";
    elements.civilizationStatus.textContent = `已从事件重放得到当前物理状态；下方的持有、保管、锁与阻拦均不被解释为合法所有；${recognitionStatus}。`;
    renderCivilizationObjects(Array.isArray(physical.objects) ? physical.objects : []);
    renderCivilizationSpaces(Array.isArray(physical.spaces) ? physical.spaces : []);
    renderCivilizationExpressions(Array.isArray(physical.public_expressions) ? physical.public_expressions : []);
    renderCivilizationCarrying(physical.carried_mass_by_actor);
    renderCivilizationPatterns(value);
    renderExperimentReports(value);
  }

  function privateTargetLabel(target) {
    if (!isObject(target)) return "一个未注明目标";
    const kind = String(target.kind || "");
    const targetId = target.id || target.target_id;
    if (["space", "space_entry", "space_exit", "signal_response"].includes(kind)) {
      return civilizationSpaceLabel(targetId);
    }
    if (kind === "travel") return locationLabel(targetId);
    return civilizationObjectLabel(targetId);
  }

  function renderPersonCivilization(value, actorId) {
    elements.personCivilization.replaceChildren();
    if (!value?.enabled) {
      elements.personCivilization.append(create("p", "empty-state", "这个运行没有启用个人主张与实践记忆层。"));
      return;
    }
    const privacyAccepted = value.actor_id === actorId
      && value.knowledge_scope === "subject_available_records_only"
      && value.other_actor_private_versions_omitted === true;
    if (!privacyAccepted) {
      elements.personCivilization.append(create(
        "p",
        "error-state",
        "人物私有版本没有通过主体编号、知识范围和他人版本省略检查；界面已拒绝渲染。",
      ));
      return;
    }
    const cards = [];
    const knownWorldIds = Array.isArray(value.known_world_event_ids) ? value.known_world_event_ids : [];
    if (knownWorldIds.length) {
      const knownWorldEvidence = knownWorldIds.flatMap((item) => (
        typeof item === "string" ? [item] : evidenceIds(item)
      ));
      cards.push(makeFactCard(
        "本人实际获得的世界事实",
        `${actorLabel(actorId)}的主体隔离记录中有 ${knownWorldIds.length} 条世界事件已经通过实际观察或亲身参与进入本人可知范围；知道这些事实不等于认可相关实践。`,
        knownWorldEvidence,
        "subject",
        actorId,
        "本人所知",
      ));
    }
    const knownExpressionIds = Array.isArray(value.known_public_expressions) ? value.known_public_expressions : [];
    if (knownExpressionIds.length) {
      const expressionEvidence = knownExpressionIds.flatMap((item) => (
        typeof item === "string" ? [item] : evidenceIds(item)
      ));
      cards.push(makeFactCard(
        "本人实际感知的物理表达",
        `${actorLabel(actorId)}实际感知过 ${knownExpressionIds.length} 项人物信号；这里只证明信号进入本人经验，不推断他是否同意。`,
        expressionEvidence,
        "subject",
        actorId,
        "本人所知",
      ));
    }
    for (const item of value.own_claim_versions || []) {
      const claim = isObject(item.claim) ? item.claim : {};
      const control = ({ "exclusive-use": "排他使用", "shared-use": "共同使用" })[claim.control] || "一种控制方式";
      const basis = ({
        "carried-and-kept": "曾随身携带并保存",
        "carried-and-maintained": "曾随身携带并维护",
        "reachable-object": "当时能够接触",
        "stored-and-maintained": "曾存放并维护",
        "found-unheld": "发现时无人随身持有",
        "entered-through-open-door": "曾从打开的门实际进入",
        "reachable-without-holder-consent": "当时能够接触且未取得保管者同意",
      })[claim.basis] || "本人记录的经历";
      cards.push(makeFactCard(
        `本人对${privateTargetLabel(item.target)}的主张`,
        `${actorLabel(actorId)}私下记录了“${control}”的主张，写下的根据是“${basis}”。这份主张不会改变物体位置、门锁或他人的行动能力。`,
        evidenceIds(item), "subject", actorId, item.revises_event_id ? "修订版本" : "个人版本",
      ));
    }
    for (const item of value.own_practice_memories || []) {
      const fragment = isObject(item.fragment) ? item.fragment : {};
      const cue = isObject(fragment.cue) ? fragment.cue : {};
      const operation = isObject(fragment.operation_template) ? fragment.operation_template : {};
      const source = fragment.source_kind === "record" || fragment.source_kind === "mark" || fragment.source_kind === "physical_mark"
        ? civilizationObjectLabel(fragment.source_ref)
        : fragment.source_kind === "telling"
          ? "一次实际听到的讲述或信号"
          : "一次实际观察到的过去行动";
      const copy = COPY_TEXT[fragment.interpretation_variant] || "按本人当时的解释保留";
      const expression = operation.physical_form ? `，记成“${physicalFormLabel(operation.physical_form)}”` : "";
      cards.push(makeFactCard(
        `${practiceLabel(cue.kind)}的私人实践片段`,
        `${actorLabel(actorId)}接触了${source}，把它与${privateTargetLabel({ kind: cue.kind, id: cue.target_id })}前的${practiceLabel(cue.kind)}联系起来${expression}；这个版本是${copy}，目前${item.active ? "仍被保留" : "已经遗忘"}。`,
        evidenceIds(item), "subject", actorId, item.active ? "私人记忆" : "已遗忘",
      ));
    }
    for (const item of value.own_response_expectations || []) {
      const expected = isObject(item.expected_response) ? item.expected_response : {};
      cards.push(makeFactCard(
        `本人对他人响应的预期`,
        `${actorLabel(actorId)}预计在${privateTargetLabel(item.target)}相关行动后，可能出现“${PHYSICAL_RESPONSE_LABELS[expected.physical_response] || "一种已记录的实际响应"}”。这只是个人预测，不等于他人已经承诺。`,
        evidenceIds(item), "subject", actorId, "个人预期",
      ));
    }
    for (const item of value.own_stances || []) {
      cards.push(makeFactCard(
        `本人对${privateTargetLabel(item.target)}的立场`,
        `${actorLabel(actorId)}把自己的立场记录为“${STANCE_TEXT[item.stance] || "未明确"}”。知道一种实践与支持它是两件不同的事。`,
        evidenceIds(item), "subject", actorId, "个人立场",
      ));
    }
    for (const item of value.own_prepared_actions || []) {
      const mode = item.operation?.prepared_mode;
      const action = PREPARED_MODE_LABELS[mode] || "采取一个普通候选行动";
      cards.push(makeFactCard(
        "本人准备采取的行动",
        `${actorLabel(actorId)}在当时的候选中准备“${action}”。准备不等于尝试，更不等于已经成功结算。`,
        evidenceIds(item), "subject", actorId, "行动准备",
      ));
    }
    if (!cards.length) {
      elements.personCivilization.append(create("p", "empty-state", "截至这个时刻，这个人还没有留下可展示的私人主张、预期、立场或实践记忆。"));
      return;
    }
    elements.personCivilization.append(
      create("p", "privacy-pass", "已核对：这里只包含当前人物自己的私有版本，其他人物的私有记录未被载入。"),
      ...cards,
    );
  }

  function renderPersonProfile(person, index = 0) {
    if (!isObject(person)) {
      elements.personProfile.replaceChildren(create("p", null, "这位人物没有可展示的当前状态。"));
      return;
    }
    const name = personName(person, index);
    const heading = create("h3", "person-profile__name", name);
    const note = create(
      "p",
      null,
      "这里仅用全局人物索引确认选择对象，不把全局地点、余额或生命状态混入下方的本人经历；具体内容将从主体隔离接口读取。",
    );
    elements.personProfile.replaceChildren(heading, note);
  }

  function renderPeopleList() {
    const query = elements.personFilter.value.trim().toLocaleLowerCase("zh-CN");
    const visiblePeople = state.people.filter((person, index) => {
      if (!query) return true;
      const searchable = [
        personName(person, index),
        actorIdentity(person, index),
      ].join(" ").toLocaleLowerCase("zh-CN");
      return searchable.includes(query);
    });

    elements.peopleList.replaceChildren();
    elements.peopleList.setAttribute("aria-busy", "false");
    if (!visiblePeople.length) {
      elements.peopleList.append(create("p", "empty-state", state.people.length ? "没有符合筛选条件的人物。" : "该时刻没有人物记录。"));
      return;
    }

    visiblePeople.forEach((person, index) => {
      const actorId = actorIdentity(person, index);
      const name = personName(person, index);
      const button = create("button", "person-button");
      button.type = "button";
      button.dataset.actorId = actorId;
      button.append(create("strong", null, name), create("span", null, "读取这个人的本人可知记录"));
      if (state.selectedActor === actorId) {
        button.setAttribute("aria-current", "true");
      }
      button.addEventListener("click", () => selectPerson(actorId));
      const listItem = create("div", "person-list-item");
      listItem.setAttribute("role", "listitem");
      listItem.append(button);
      elements.peopleList.append(listItem);
    });
  }

  function renderPeople(value) {
    state.people = peopleItems(value);
    const selectedStillExists = state.people.some((person, index) => actorIdentity(person, index) === state.selectedActor);
    if (state.selectedActor && !selectedStillExists) {
      state.selectedActor = null;
      elements.selectedPersonLabel.textContent = "尚未选择人物";
      elements.personStoryTitle.textContent = "一个人的生活记录";
      elements.personStory.replaceChildren();
      elements.personCivilization.replaceChildren();
      elements.personProfile.replaceChildren(create("p", null, "从左侧选择一位人物，查看只属于他的经历。"));
    }
    if (!state.selectedActor && state.people.length) state.selectedActor = actorIdentity(state.people[0], 0);
    renderPeopleList();
    if (state.selectedActor) {
      const selectedIndex = state.people.findIndex((person, index) => actorIdentity(person, index) === state.selectedActor);
      const selected = state.people[selectedIndex];
      const name = personName(selected, selectedIndex);
      elements.selectedPersonLabel.textContent = `正在阅读：${name} 当时知道的内容`;
      elements.personStoryTitle.textContent = `从 ${name} 的视角看`;
      elements.viewerSubject.value = state.selectedActor;
      renderPersonProfile(selected, selectedIndex);
    }
  }

  async function selectPerson(actorId) {
    state.selectedActor = actorId;
    for (const button of elements.peopleList.querySelectorAll(".person-button")) {
      if (button.dataset.actorId === actorId) button.setAttribute("aria-current", "true");
      else button.removeAttribute("aria-current");
    }
    const selectedIndex = state.people.findIndex((person, index) => actorIdentity(person, index) === actorId);
    const selected = state.people[selectedIndex];
    const name = personName(selected, selectedIndex);
    elements.selectedPersonLabel.textContent = `正在阅读：${name} 当时知道的内容`;
    elements.personStoryTitle.textContent = `从 ${name} 的视角看`;
    elements.viewerSubject.value = actorId;
    renderPersonProfile(selected, selectedIndex);
    await loadPersonStory();
  }

  async function loadPersonStory() {
    if (!state.selectedActor) return;
    const actorId = state.selectedActor;
    setLoading(elements.personStory, "正在读取该主体可获得的信息…");
    setLoading(elements.personCivilization, "正在读取这个人自己的私人版本…");
    try {
      const [payload, civilizationPayload] = await Promise.all([
        request(`/api/people/${encodeURIComponent(actorId)}/story${selectedTickQuery()}`),
        request(`/api/people/${encodeURIComponent(actorId)}/civilization${selectedTickQuery()}`),
      ]);
      if (state.selectedActor !== actorId) return;
      await renderStory(dataOf(payload), elements.personStory, "subject", actorId);
      if (state.selectedActor !== actorId) return;
      renderPersonCivilization(dataOf(civilizationPayload), actorId);
    } catch (error) {
      setError(elements.personStory, error);
      setError(elements.personCivilization, error);
    }
  }

  function timelineItems(value) {
    return firstArray(value, ["events", "timeline", "items", "entries"]);
  }

  function eventSummary(event) {
    if (!isObject(event)) return displayValue(event);
    for (const key of ["summary", "text", "description"]) {
      if (typeof event[key] === "string" && event[key]) return humanizeNarrativeText(event[key]);
    }
    const parts = [];
    if (event.actor_id) parts.push(actorLabel(event.actor_id));
    if (event.location_id) parts.push(locationLabel(event.location_id));
    if (Array.isArray(event.parent_event_ids) && event.parent_event_ids.length) {
      parts.push(`${event.parent_event_ids.length} 条直接前因`);
    }
    if (event.scope === "private") parts.push("人物私人记录");
    else if (event.scope === "world") parts.push("全局事实");
    return parts.join(" · ") || "已经发生并记录";
  }

  function renderTimeline(value) {
    const events = timelineItems(value);
    elements.timelineEvents.replaceChildren();
    elements.timelineEvents.setAttribute("aria-busy", "false");
    if (!events.length) {
      elements.timelineEvents.append(create("p", "empty-state", "所选区间没有已结算事件。"));
      return;
    }
    for (const event of events.slice(0, 500)) {
      const row = create("article", "timeline-event");
      const tick = isObject(event) && Number.isSafeInteger(event.tick) ? event.tick : "?";
      const kind = isObject(event) ? event.kind || event.type || "event" : "event";
      row.append(
        create("time", null, tickLabel(tick)),
        create("span", "event-kind", eventKindLabel(kind)),
        create("span", "event-summary", eventSummary(event)),
      );
      const ids = evidenceIds(event);
      if (ids.length) row.append(evidenceButtons(ids.slice(0, 1), "audit"));
      elements.timelineEvents.append(row);
    }
    if (events.length > 500) {
      elements.timelineEvents.append(create("p", "evidence-note", `为保持界面可用，仅显示前 500 / ${events.length} 条。`));
    }
  }

  function eventIdForTree(key, value) {
    if (typeof value !== "string") return null;
    const normalized = key.toLowerCase();
    return normalized === "event_id" || normalized.endsWith("_event_id") ? value : null;
  }

  function fieldLabel(key) {
    return FIELD_LABELS[key] || String(key).replaceAll("_", " ");
  }

  function treeFieldLabel(key) {
    const wrapper = create("span", "tree-key", fieldLabel(key));
    if (fieldLabel(key) !== key) wrapper.append(create("code", "tree-technical-key", key));
    return wrapper;
  }

  function renderTree(
    value,
    viewerMode = "audit",
    subjectId = null,
    depth = 0,
    knowledgeAnchorEventId = null,
  ) {
    const list = create("ul", depth === 0 ? "inspection-tree" : "");
    if (depth > 12) {
      list.append(create("li", "tree-value", "达到展示深度上限"));
      return list;
    }
    if (Array.isArray(value)) {
      value.slice(0, 300).forEach((item, index) => {
        const row = document.createElement("li");
        if (isObject(item) || Array.isArray(item)) {
          const disclosure = document.createElement("details");
          const count = Array.isArray(item) ? `${item.length} 项` : `${Object.keys(item).length} 个字段`;
          disclosure.append(
            create("summary", null, `第 ${index + 1} 项 · ${count}`),
            renderTree(
              item,
              viewerMode,
              subjectId,
              depth + 1,
              knowledgeAnchorEventId,
            ),
          );
          row.append(disclosure);
        } else {
          row.append(create("span", "tree-key", `第 ${index + 1} 项：`), create("span", "tree-value", displayValue(item)));
        }
        list.append(row);
      });
      if (value.length > 300) list.append(create("li", "evidence-note", `其余 ${value.length - 300} 项未展开。`));
      return list;
    }
    if (isObject(value)) {
      for (const [key, item] of Object.entries(value)) {
        const row = document.createElement("li");
        const linkedEvent = eventIdForTree(key, item);
        if (viewerMode === "subject" && key === "signal_id" && typeof item === "string") {
          row.append(
            treeFieldLabel(key),
            document.createTextNode("："),
            create("span", "tree-value", "匿名信号标识已隐藏，避免从技术编号反推未观察到的来源身份"),
          );
        } else if (linkedEvent) {
          row.append(treeFieldLabel(key), document.createTextNode("："));
          row.append(evidenceButtons([
            viewerMode === "subject" && knowledgeAnchorEventId
              ? {
                event_id: linkedEvent,
                knowledge_anchor_event_id: knowledgeAnchorEventId,
              }
              : linkedEvent,
          ], viewerMode, subjectId));
        } else if (Array.isArray(item) && key.toLowerCase().endsWith("event_ids")) {
          row.append(treeFieldLabel(key), document.createTextNode("："));
          if (item.length) {
            const references = viewerMode === "subject" && knowledgeAnchorEventId
              ? item.map((eventId) => ({
                event_id: eventId,
                knowledge_anchor_event_id: knowledgeAnchorEventId,
              }))
              : item;
            row.append(evidenceDisclosure(references, viewerMode, subjectId));
          }
          else row.append(create("span", "tree-value", "无"));
        } else if (isObject(item) || Array.isArray(item)) {
          const disclosure = document.createElement("details");
          const count = Array.isArray(item) ? `${item.length} 项` : `${Object.keys(item).length} 个字段`;
          const summary = document.createElement("summary");
          summary.append(treeFieldLabel(key), document.createTextNode(` · ${count}`));
          disclosure.append(
            summary,
            renderTree(
              item,
              viewerMode,
              subjectId,
              depth + 1,
              knowledgeAnchorEventId,
            ),
          );
          if (depth === 0 && ["population", "resources", "locations", "movement", "differences"].includes(key)) {
            disclosure.open = true;
          }
          row.append(disclosure);
        } else {
          row.append(treeFieldLabel(key), document.createTextNode("："), create("span", "tree-value", displayValue(item, key)));
        }
        list.append(row);
      }
      return list;
    }
    list.append(create("li", "tree-value", displayValue(value)));
    return list;
  }

  function renderInspection(
    value,
    container,
    viewerMode = "audit",
    subjectId = null,
    knowledgeAnchorEventId = null,
  ) {
    container.replaceChildren(
      renderTree(value, viewerMode, subjectId, 0, knowledgeAnchorEventId),
    );
    container.setAttribute("aria-busy", "false");
  }

  function updateClock() {
    const observed = state.selectedTick === null ? state.latestTick : state.selectedTick;
    elements.currentTick.textContent = state.selectedTick === null
      ? `现在 · ${tickLabel(state.latestTick)}`
      : `回看过去 · ${tickLabel(state.selectedTick)}`;
    elements.scrubber.max = String(Math.max(state.latestTick, 1));
    elements.scrubber.value = String(Math.min(observed, Math.max(state.latestTick, 1)));
    elements.scrubberOutput.value = tickLabel(observed);
    elements.sliceTick.value = String(observed);
    if (state.selectedTick === null) {
      byId("left-tick").value = String(state.latestTick);
      byId("right-tick").value = String(state.latestTick);
    }
  }

  async function refreshDashboard() {
    const token = ++state.refreshToken;
    setLoading(elements.worldSummary);
    setLoading(elements.worldStory);
    setLoading(elements.peopleList);
    setLoading(elements.civilizationObjects, "正在重放物体位置…");
    setLoading(elements.civilizationSpaces, "正在重放空间状态…");
    setLoading(elements.civilizationExpressions, "正在读取实际信号…");
    setLoading(elements.civilizationPatterns, "正在运行只读识别…");
    setLoading(elements.civilizationCarrying, "正在读取统一身体负载…");
    setLoading(elements.civilizationExperiments, "正在检查实验报告接口…");
    const suffix = selectedTickQuery();
    try {
      const [summaryPayload, storyPayload, peoplePayload, civilizationPayload] = await Promise.all([
        request(`/api/world${suffix}`),
        request(`/api/world/story${suffix}`),
        request(`/api/people${suffix}`),
        request(`/api/civilization${suffix}`),
      ]);
      if (token !== state.refreshToken) return;
      const summary = dataOf(summaryPayload);
      if (state.selectedTick === null) {
        const latest = extractTick(summary);
        if (latest !== null) state.latestTick = Math.max(state.latestTick, latest);
      }
      updateClock();
      renderSummary(summary);
      await renderStory(dataOf(storyPayload), elements.worldStory, "audit");
      renderPeople(dataOf(peoplePayload));
      renderCivilization(dataOf(civilizationPayload));
      elements.connection.dataset.state = "online";
      elements.connection.innerText = "● 本地世界已连接";
      if (state.selectedActor) await loadPersonStory();
    } catch (error) {
      if (token !== state.refreshToken) return;
      setError(elements.worldSummary, error);
      setError(elements.worldStory, error);
      setError(elements.peopleList, error);
      setError(elements.civilizationObjects, error);
      setError(elements.civilizationSpaces, error);
      setError(elements.civilizationExpressions, error);
      setError(elements.civilizationPatterns, error);
      setError(elements.civilizationCarrying, error);
      setError(elements.civilizationExperiments, error);
      elements.connection.dataset.state = "error";
      elements.connection.innerText = "× 本地世界暂时不可用";
      showNotification(errorMessage(error), "error");
    }
  }

  async function loadTimeline(fromTick, toTick) {
    setLoading(elements.timelineEvents, "正在读取这段时间里发生的事……");
    try {
      const payload = await request(`/api/timeline${queryString({ from: fromTick, to: toTick })}`);
      renderTimeline(dataOf(payload));
    } catch (error) {
      setError(elements.timelineEvents, error);
    }
  }

  function pause() {
    state.playing = false;
    window.clearInterval(state.timer);
    state.timer = null;
    elements.play.textContent = "开始运行";
    elements.play.setAttribute("aria-pressed", "false");
  }

  function play() {
    if (state.playing) {
      pause();
      return;
    }
    state.selectedTick = null;
    state.playing = true;
    elements.play.textContent = "暂停运行";
    elements.play.setAttribute("aria-pressed", "true");
    updateClock();
    state.timer = window.setInterval(() => advance(state.speed), 1000);
  }

  async function advance(amount) {
    if (state.advancing) return;
    state.advancing = true;
    elements.step.disabled = true;
    try {
      const payload = await request("/api/control", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ action: "advance", value: amount }),
      });
      state.selectedTick = null;
      const tick = extractTick(dataOf(payload));
      if (tick !== null) state.latestTick = Math.max(state.latestTick, tick);
      updateClock();
      await refreshDashboard();
      const fromTick = Math.max(0, state.latestTick - 25);
      elements.timelineFrom.value = String(fromTick);
      elements.timelineTo.value = String(state.latestTick);
      await loadTimeline(fromTick, state.latestTick);
    } catch (error) {
      pause();
      showNotification(errorMessage(error), "error");
    } finally {
      state.advancing = false;
      elements.step.disabled = false;
    }
  }

  async function observeTick(tick) {
    pause();
    state.selectedTick = tick;
    updateClock();
    await refreshDashboard();
  }

  function updateSliceMode() {
    const mode = document.querySelector('input[name="slice-mode"]:checked')?.value || "point";
    const isPoint = mode === "point";
    elements.sliceTick.disabled = !isPoint;
    elements.sliceFrom.disabled = isPoint;
    elements.sliceTo.disabled = isPoint;
  }

  async function loadSlice() {
    const mode = document.querySelector('input[name="slice-mode"]:checked')?.value || "point";
    const values = mode === "point"
      ? { tick: Number(elements.sliceTick.value) }
      : { from: Number(elements.sliceFrom.value), to: Number(elements.sliceTo.value) };
    setLoading(elements.sliceOutput, "正在按事件独立重建切片…");
    try {
      const payload = await request(`/api/slice${queryString(values)}`);
      renderInspection(dataOf(payload), elements.sliceOutput, "audit");
    } catch (error) {
      setError(elements.sliceOutput, error);
    }
  }

  function comparisonParts(value) {
    if (!isObject(value)) return [value, null, null];
    const left = value.left ?? value.baseline ?? value.a ?? value.control ?? null;
    const right = value.right ?? value.candidate ?? value.b ?? value.experiment ?? null;
    const differences = value.differences ?? value.delta ?? value.comparison ?? null;
    if (left === null && right === null) return [value, null, differences];
    return [left, right, differences];
  }

  function renderComparison(value) {
    const [left, right, differences] = comparisonParts(value);
    elements.compareOutput.replaceChildren();
    if (typeof value?.equivalent === "boolean") {
      const result = create("article", `comparison-column comparison-result${value.equivalent ? " comparison-result--same" : " comparison-result--different"}`);
      result.append(
        create("h3", null, value.equivalent ? "两侧结果一致" : "两侧结果存在差异"),
        create("p", null, value.equivalent
          ? "在当前比较范围内，两侧的可复算状态、指标和故事语义相同。"
          : "至少有一项可复算状态、指标或故事语义不同；具体差异见下方。"),
      );
      elements.compareOutput.append(result);
    }
    if (differences !== null) {
      const differenceColumn = create("article", "comparison-column comparison-result");
      differenceColumn.append(create("h3", null, "发现的差异与证据边界"), renderTree(differences, "audit"));
      elements.compareOutput.append(differenceColumn);
    }
    const leftColumn = create("article", "comparison-column");
    leftColumn.append(create("h3", null, "左侧"), renderTree(left, "audit"));
    const rightColumn = create("article", "comparison-column");
    rightColumn.append(
      create("h3", null, right === null ? "对比结果" : "右侧"),
      renderTree(right === null ? value : right, "audit"),
    );
    elements.compareOutput.append(leftColumn, rightColumn);
  }

  function detailPrimaryEvent(value) {
    if (!isObject(value)) return null;
    if (isObject(value.requested_event)) return value.requested_event;
    const trace = value.causal_trace;
    if (isObject(trace) && Array.isArray(trace.events)) {
      return trace.events.find((event) => event?.event_id === state.activeEventId) || trace.events.at(-1) || null;
    }
    return null;
  }

  function eventMetaText(event) {
    if (!isObject(event)) return "时间和参与者未注明";
    const parts = [tickLabel(event.tick)];
    if (event.actor_id) parts.push(actorLabel(event.actor_id));
    if (event.location_id) parts.push(locationLabel(event.location_id));
    if (event.scope === "private") parts.push("人物私人记录");
    if (event.scope === "world") parts.push("全局事实");
    return parts.join(" · ");
  }

  function focusedCausalEvents(traceEvents, primary) {
    if (!isObject(primary) || !Array.isArray(traceEvents) || !traceEvents.length) return traceEvents;
    const byId = new Map(traceEvents.map((event) => [event?.event_id, event]));
    const ancestorIds = new Set();
    const pendingParents = [primary.event_id];
    while (pendingParents.length) {
      const eventId = pendingParents.pop();
      if (!eventId || ancestorIds.has(eventId)) continue;
      ancestorIds.add(eventId);
      const event = byId.get(eventId);
      if (!event) continue;
      for (const parentId of event.parent_event_ids || []) {
        if (byId.has(parentId)) pendingParents.push(parentId);
      }
    }

    const possibleRoots = traceEvents.filter((event) => (
      ancestorIds.has(event?.event_id)
      && event?.tick === primary.tick
      && (
        (event.kind === "decision_boundary_opened" && event.actor_id === primary.actor_id)
        || event.kind === "lifecycle_condition_detected"
        || event.kind === "environment_condition_detected"
      )
    ));
    if (!possibleRoots.length) {
      const sameTick = traceEvents.filter((event) => event?.tick === primary.tick && ancestorIds.has(event?.event_id));
      return sameTick.length ? sameTick : traceEvents;
    }
    possibleRoots.sort((left, right) => numeric(right.sequence, -1) - numeric(left.sequence, -1));
    const root = possibleRoots[0];
    const reachable = new Set([root.event_id]);
    let changed = true;
    while (changed) {
      changed = false;
      for (const event of traceEvents) {
        if (!ancestorIds.has(event?.event_id) || reachable.has(event?.event_id)) continue;
        if ((event.parent_event_ids || []).some((parentId) => reachable.has(parentId))) {
          reachable.add(event.event_id);
          changed = true;
        }
      }
    }
    return traceEvents.filter((event) => reachable.has(event?.event_id));
  }

  function renderEvidenceSummary(value, viewerMode, subjectId) {
    elements.evidenceSummary.replaceChildren();
    elements.evidenceSummary.setAttribute("aria-busy", "false");
    const primary = detailPrimaryEvent(value);
    if (!primary) {
      elements.evidenceSummary.append(create("p", "empty-state", "已经找到记录，但没有可生成简明说明的事件内容。"));
      return;
    }

    const traceEvents = Array.isArray(value?.causal_trace?.events) ? value.causal_trace.events : [];
    const edges = Array.isArray(value?.causal_trace?.causal_edges) ? value.causal_trace.causal_edges : [];
    const card = create("article", "evidence-card");
    if (typeof primary.event_id === "string" && primary.event_id) {
      card.dataset.eventId = primary.event_id;
    }
    card.append(
      create("h3", null, eventKindLabel(primary.kind)),
      create("p", "evidence-card__meta", eventMetaText(primary)),
      create("p", "evidence-card__meaning", describeEvent(primary, traceEvents)),
    );

    if (traceEvents.length) {
      const chainHeading = create("h3", null, "这件事是怎样一步步发生的");
      const focusedEvents = focusedCausalEvents(traceEvents, primary);
      const chainNote = create(
        "p",
        "evidence-note",
        `当前视角的完整因果图有 ${traceEvents.length} 条相关事件和 ${edges.length} 条因果连接；下面聚焦当前这一轮的 ${focusedEvents.length} 个步骤。每一步都用当前视角允许的真实载荷说明，未记录的主观动机不会被补写。`,
      );
      const chain = create("ol", "causal-chain");
      const shown = focusedEvents.length <= 16 ? focusedEvents : [focusedEvents[0], ...focusedEvents.slice(-15)];
      for (const event of shown) {
        const item = document.createElement("li");
        const label = event?.event_id === state.activeEventId
          ? `当前记录：${eventKindLabel(event?.kind)}`
          : eventKindLabel(event?.kind);
        item.append(
          create("strong", null, label),
          create("span", "causal-chain__meta", eventMetaText(event)),
          create("p", "causal-chain__meaning", describeEvent(event, focusedEvents)),
        );
        chain.append(item);
      }
      if (focusedEvents.length > shown.length) {
        chain.append(create("li", "evidence-note", `当前轮次中间 ${focusedEvents.length - shown.length} 条记录已在简明视图中收起。`));
      }
      if (traceEvents.length > focusedEvents.length) {
        chain.append(create(
          "li",
          "evidence-note",
          `另有 ${traceEvents.length - focusedEvents.length} 条较早或外部前因没有混入当前轮次；可在下方完整技术记录中查看。`,
        ));
      }
      const redaction = value?.redaction || {};
      const hiddenEdges = numeric(redaction.hidden_causal_edge_count);
      if (viewerMode === "subject") {
        chain.append(create(
          "li",
          "causal-chain__boundary",
          hiddenEdges > 0
            ? `信息边界：另有 ${hiddenEdges} 条因果连接对${actorLabel(subjectId)}不可见；本页没有读取它们，也没有嵌入其他人物的私人内容。`
            : `信息边界：本页只使用${actorLabel(subjectId)}可获得的记录，没有嵌入其他人物的私人内容。`,
        ));
      }
      elements.evidenceSummary.append(card, chainHeading, chainNote, chain);
    } else {
      const boundary = viewerMode === "subject"
        ? `${actorLabel(subjectId)}当时只能看到这条记录本身或服务允许的投影。`
        : "这条记录没有可见的更早因果事件。";
      elements.evidenceSummary.append(card, create("p", "evidence-note", boundary));
    }
  }

  function clearEvidenceContents(message = "视角已变化；请按当前视角重新读取这条依据。") {
    delete elements.dialog.dataset.loadedEventId;
    delete elements.dialog.dataset.loadedRunId;
    delete elements.dialog.dataset.loadedViewerMode;
    delete elements.dialog.dataset.loadedSubjectId;
    delete elements.dialog.dataset.loadedKnowledgeAnchorEventId;
    delete elements.dialog.dataset.drilldownAnchorEventId;
    delete elements.dialog.dataset.loadedViewKey;
    for (const container of [elements.evidenceSummary, elements.evidenceOutput]) {
      container.replaceChildren(create("p", "empty-state", message));
      container.setAttribute("aria-busy", "false");
    }
  }

  function currentEvidenceSnapshot() {
    const viewerMode = elements.viewerMode.value;
    return {
      eventId: state.activeEventId,
      runId: state.activeEvidenceRunId,
      viewerMode,
      subjectId: viewerMode === "subject" ? elements.viewerSubject.value.trim() : null,
      knowledgeAnchorEventId: viewerMode === "subject"
        ? state.activeKnowledgeAnchorEventId
        : null,
    };
  }

  function openEvidence(
    eventId,
    viewerMode = "audit",
    subjectId = null,
    runId = null,
    knowledgeAnchorEventId = null,
  ) {
    evidenceLoadCoordinator.invalidate("正在切换到新的证据记录……");
    state.activeEventId = eventId;
    state.activeEvidenceRunId = runId;
    state.activeKnowledgeAnchorEventId = knowledgeAnchorEventId;
    elements.viewerMode.value = viewerMode;
    elements.viewerSubject.value = subjectId || state.selectedActor || "";
    updateViewerControls();
    if (typeof elements.dialog.showModal === "function") {
      if (!elements.dialog.open) elements.dialog.showModal();
    } else {
      elements.dialog.setAttribute("open", "");
    }
    void loadEvidence();
  }

  function updateViewerControls() {
    const subjectMode = elements.viewerMode.value === "subject";
    elements.viewerSubject.disabled = !subjectMode;
    elements.evidenceViewLabel.className = `perspective-note perspective-note--compact${subjectMode ? " perspective-note--subject" : ""}`;
    const icon = create("span", "perspective-icon", subjectMode ? "人" : "◎");
    icon.setAttribute("aria-hidden", "true");
    const copy = document.createElement("div");
    copy.append(
      create("strong", null, subjectMode ? "人物当时所知" : "全局事实"),
      create(
        "p",
        null,
        subjectMode
          ? `只显示${actorLabel(elements.viewerSubject.value.trim())} 当时能够获得的观察、看法和记忆；隐藏事实不会补进来。`
          : "这里显示实际发生并记录的内容，可能包括人物在当时并不知道的事实。",
      ),
    );
    elements.evidenceViewLabel.replaceChildren(icon, copy);
  }

  async function loadEvidence() {
    if (!state.activeEventId) return;
    const snapshot = currentEvidenceSnapshot();
    if (snapshot.viewerMode === "subject" && !snapshot.subjectId) {
      evidenceLoadCoordinator.invalidate("人物视角缺少人物编号，旧内容已撤下。");
      const error = new Error("人物视角必须先指定人物编号。");
      setError(elements.evidenceSummary, error);
      setError(elements.evidenceOutput, error);
      return;
    }
    const token = evidenceLoadCoordinator.begin(
      snapshot,
      "正在按当前视角重新读取证据……",
    );
    const query = snapshot.viewerMode === "audit"
      ? { viewer_mode: "audit" }
      : {
        viewer_mode: "subject",
        subject_id: snapshot.subjectId,
        knowledge_anchor_event_id: snapshot.knowledgeAnchorEventId,
      };
    setLoading(elements.evidenceSummary, "正在确认信息边界并整理这条依据……");
    setLoading(elements.evidenceOutput, "正在读取完整技术记录……");
    try {
      const eventPath = snapshot.runId
        ? `/api/runs/${encodeURIComponent(snapshot.runId)}/events/${encodeURIComponent(snapshot.eventId)}`
        : `/api/events/${encodeURIComponent(snapshot.eventId)}`;
      const payload = await request(
        `${eventPath}${queryString(query)}`,
        { signal: token.controller.signal },
      );
      if (!evidenceLoadCoordinator.canCommit(token, currentEvidenceSnapshot())) return;
      const detail = dataOf(payload);
      const actualMode = payload?.view?.mode || detail?.viewer?.mode || null;
      const actualSubject = payload?.view?.subject_id
        || detail?.viewer?.subject_id
        || null;
      const actualEventId = detail?.requested_event?.event_id || detail?.event_id || null;
      const actualRunId = detail?.run?.run_id || null;
      const actualKnowledgeAnchorEventId = detail?.knowledge_anchor?.event_id
        || detail?.evidence_ref?.knowledge_anchor_event_id
        || null;
      if (
        actualMode !== snapshot.viewerMode
        || actualSubject !== snapshot.subjectId
        || actualEventId !== snapshot.eventId
        || (snapshot.runId !== null && actualRunId !== snapshot.runId)
        || (
          snapshot.knowledgeAnchorEventId !== null
          && actualKnowledgeAnchorEventId !== snapshot.knowledgeAnchorEventId
        )
      ) {
        throw new Error("观察服务返回的事件、运行、视角、人物或知识锚点与当前请求不一致，已拒绝显示。");
      }
      if (!evidenceLoadCoordinator.canCommit(token, currentEvidenceSnapshot())) return;
      const drilldownAnchorEventId = snapshot.viewerMode === "subject"
        ? snapshot.knowledgeAnchorEventId || snapshot.eventId
        : null;
      renderEvidenceSummary(detail, snapshot.viewerMode, snapshot.subjectId);
      renderInspection(
        detail,
        elements.evidenceOutput,
        snapshot.viewerMode,
        snapshot.subjectId,
        drilldownAnchorEventId,
      );
      elements.dialog.dataset.loadedEventId = snapshot.eventId;
      elements.dialog.dataset.loadedViewerMode = snapshot.viewerMode;
      elements.dialog.dataset.loadedViewKey = `${snapshot.viewerMode}:${snapshot.subjectId || ""}`;
      if (snapshot.subjectId) elements.dialog.dataset.loadedSubjectId = snapshot.subjectId;
      else delete elements.dialog.dataset.loadedSubjectId;
      if (snapshot.runId) elements.dialog.dataset.loadedRunId = snapshot.runId;
      else delete elements.dialog.dataset.loadedRunId;
      if (snapshot.knowledgeAnchorEventId) {
        elements.dialog.dataset.loadedKnowledgeAnchorEventId = snapshot.knowledgeAnchorEventId;
      } else {
        delete elements.dialog.dataset.loadedKnowledgeAnchorEventId;
      }
      if (drilldownAnchorEventId) {
        elements.dialog.dataset.drilldownAnchorEventId = drilldownAnchorEventId;
      } else {
        delete elements.dialog.dataset.drilldownAnchorEventId;
      }
    } catch (error) {
      if (
        error?.name === "AbortError"
        || !evidenceLoadCoordinator.canCommit(token, currentEvidenceSnapshot())
      ) return;
      setError(elements.evidenceSummary, error);
      setError(elements.evidenceOutput, error);
    } finally {
      evidenceLoadCoordinator.finish(token);
    }
  }

  function closeEvidence() {
    evidenceLoadCoordinator.invalidate("证据窗口已关闭。");
    state.activeEventId = null;
    state.activeEvidenceRunId = null;
    state.activeKnowledgeAnchorEventId = null;
    if (typeof elements.dialog.close === "function") elements.dialog.close();
    else elements.dialog.removeAttribute("open");
  }

  elements.play.addEventListener("click", play);
  elements.step.addEventListener("click", () => advance(1));
  elements.speed.addEventListener("change", () => {
    state.speed = Number(elements.speed.value);
    showNotification(`运行速度已设为每秒 ${state.speed} 步。继续运行会产生新的事件记录。`);
  });
  elements.latest.addEventListener("click", async () => {
    pause();
    state.selectedTick = null;
    updateClock();
    await refreshDashboard();
  });
  elements.refresh.addEventListener("click", refreshDashboard);
  elements.scrubber.addEventListener("input", () => {
    elements.scrubberOutput.value = tickLabel(Number(elements.scrubber.value));
  });
  elements.scrubber.addEventListener("change", () => observeTick(Number(elements.scrubber.value)));
  elements.personFilter.addEventListener("input", renderPeopleList);

  elements.timelineForm.addEventListener("submit", (event) => {
    event.preventDefault();
    loadTimeline(Number(elements.timelineFrom.value), Number(elements.timelineTo.value));
  });

  for (const radio of document.querySelectorAll('input[name="slice-mode"]')) {
    radio.addEventListener("change", updateSliceMode);
  }
  elements.sliceForm.addEventListener("submit", (event) => {
    event.preventDefault();
    loadSlice();
  });

  elements.compareForm.addEventListener("submit", async (event) => {
    event.preventDefault();
    const formData = new FormData(elements.compareForm);
    const values = Object.fromEntries(
      Array.from(formData.entries()).filter(([, value]) => String(value).trim() !== ""),
    );
    setLoading(elements.compareOutput, "正在读取两侧运行证据并复算差异…");
    try {
      const payload = await request(`/api/compare${queryString(values)}`);
      renderComparison(dataOf(payload));
    } catch (error) {
      setError(elements.compareOutput, error);
    }
  });

  elements.closeDialog.addEventListener("click", closeEvidence);
  elements.dialog.addEventListener("click", (event) => {
    if (event.target === elements.dialog) closeEvidence();
  });
  elements.dialog.addEventListener("close", () => {
    if (state.activeEventId !== null) {
      evidenceLoadCoordinator.invalidate("证据窗口已关闭。");
      state.activeEventId = null;
      state.activeEvidenceRunId = null;
      state.activeKnowledgeAnchorEventId = null;
    }
    if (state.activeEvidenceTrigger?.isConnected) state.activeEvidenceTrigger.focus();
    state.activeEvidenceTrigger = null;
  });
  const handleEvidenceViewerMutation = () => {
    evidenceLoadCoordinator.invalidate("查看视角或人物已变化；旧证据已撤下，请重新读取。");
    updateViewerControls();
  };
  elements.viewerMode.addEventListener("change", handleEvidenceViewerMutation);
  elements.viewerSubject.addEventListener("input", handleEvidenceViewerMutation);
  elements.viewForm.addEventListener("submit", (event) => {
    event.preventDefault();
    evidenceLoadCoordinator.invalidate("正在按当前视角重新读取证据……");
    updateViewerControls();
    void loadEvidence();
  });

  window.addEventListener("beforeunload", pause);

  async function initialize() {
    updateSliceMode();
    updateClock();
    try {
      await request("/api/health");
      elements.connection.dataset.state = "online";
      elements.connection.innerText = "● 本地世界已连接";
    } catch (error) {
      elements.connection.dataset.state = "error";
      elements.connection.innerText = "× 本地世界暂时不可用";
      showNotification(errorMessage(error), "error");
    }
    await refreshDashboard();
    const fromTick = Math.max(0, state.latestTick - 25);
    elements.timelineFrom.value = String(fromTick);
    elements.timelineTo.value = String(state.latestTick);
    await loadTimeline(fromTick, state.latestTick);
  }

  initialize();
})();
