# E13 control variant — no-transmission

Parent experiment verdict: **PASS**

This archive is the independently replayable matched-control or counterfactual input named `no-transmission`. It does not receive a standalone positive verdict; the parent report compares it with the primary run.

## Control identity

- Parent experiment: `E13`
- Variant: `no-transmission`
- Fixed seed: `20260722`
- Tick range: `0..2`
- Event count: `42`
- Journal digest: `20ca49b46d46d00c72bb25e94fd79f27378560063d80fef881dbece65e62842a`
- Final state hash: `644e2d6a398dbb98955a8140f3fb279461e9d75d7c158e4353ce204dc6bc423c`
- Independent audit: **PASS**

## Declared variables

```json
{
  "matched_control": "identical seed, complete initial state and journal, physical conditions, all actor profiles and external schedule; the sole treatment assignment toggles direct source contact",
  "practice_carrier": "object:mine-warning-mark",
  "practice_cue": "space_entry:space:mine-chamber",
  "roles_selected_by_profile_predicate": {
    "critic": "p004",
    "learner": "p005",
    "literal_actor": "p000",
    "profiles": {
      "p000": {
        "ambiguity_tolerance_u64": 6,
        "choice_seed_u64": 8,
        "copy_precision_u64": 5,
        "effort_sensitivity_u64": 5,
        "response_assertiveness_u64": 8,
        "threshold_caution_u64": 8
      },
      "p004": {
        "ambiguity_tolerance_u64": 8,
        "choice_seed_u64": 4,
        "copy_precision_u64": 8,
        "effort_sensitivity_u64": 1,
        "response_assertiveness_u64": 7,
        "threshold_caution_u64": 1
      },
      "p005": {
        "ambiguity_tolerance_u64": 3,
        "choice_seed_u64": 1,
        "copy_precision_u64": 4,
        "effort_sensitivity_u64": 6,
        "response_assertiveness_u64": 7,
        "threshold_caution_u64": 4
      }
    },
    "selection_predicates": {
      "critic": "unique maximum (response_assertiveness plus ambiguity_tolerance, full explicit profile tuple); fail on a full-score tie",
      "learner": "unique minimum (copy_precision, negative effort_sensitivity, full explicit profile tuple); fail on a full-score tie",
      "literal_actor": "copy_precision >= 5, then unique maximum (threshold_caution, full explicit profile tuple); fail on a full-score tie"
    }
  },
  "seed": 20260722,
  "variant": "no-transmission"
}
```

## Key timeline

- tick 2: `candidates_generated` / `e000000037:f42af84d0f96cdb3` / actor `p000`
- tick 2: `action_settled` / `e000000040:450c36f85066b844` / actor `p000`
- tick 2: `signal_emitted` / `e000000041:246ad850cba17885` / actor `p000`

## Whole-world story

第 0 时刻，世界开始记录 8 位人物、5 个公共地点、12 件实体物品和2 个可进入空间。后续社会识别只从实际事件链只读产生。
第 0 时刻，雪松屋门钥匙作为普通物品进入世界时的物理状态为：由居民 08实际携带；实际保管者为 居民 08；质量 1、容量 0。这条物理记录本身不赋予访问权限。
第 0 时刻，住处出入记录作为实物记录进入世界时的物理状态为：位于聚居地；实际保管者为 未指定；质量 0、容量 0；带有 2 个可见痕迹标记。这条物理记录本身不赋予访问权限。
第 0 时刻，手绘保管提示作为实物记录进入世界时的物理状态为：位于雪松屋内内部；实际保管者为 未指定；质量 0、容量 0；带有 2 个可见痕迹标记。这条物理记录本身不赋予访问权限。
第 0 时刻，矿区门槛警示铃作为固定设施进入世界时的物理状态为：位于矿区；实际保管者为 未指定；质量 0、容量 0。这条物理记录本身不赋予访问权限。
第 0 时刻，矿井木门作为出入口进入世界时的物理状态为：位于矿区；实际保管者为 未指定；质量 0、容量 0；处于打开状态；物理锁未锁定。这条物理记录本身不赋予访问权限。
第 0 时刻，矿区红色警示柱作为物理标记进入世界时的物理状态为：位于矿区；实际保管者为 未指定；质量 0、容量 0；带有 2 个可见痕迹标记。这条物理记录本身不赋予访问权限。
第 0 时刻，物品应对炭笔记录作为实物记录进入世界时的物理状态为：位于雪松屋内内部；实际保管者为 未指定；质量 0、容量 0；带有 2 个可见痕迹标记。这条物理记录本身不赋予访问权限。
第 0 时刻，离身存放的铜提灯作为普通物品进入世界时的物理状态为：位于雪松储物箱内部；实际保管者为 居民 08；质量 2、容量 0。这条物理记录本身不赋予访问权限。
第 0 时刻，防水随身袋作为容器进入世界时的物理状态为：由居民 08实际携带；实际保管者为 居民 08；质量 1、容量 5；处于打开状态；物理锁未锁定。这条物理记录本身不赋予访问权限。
第 2 时刻，居民 01对“发出物理信号”的尝试结算为完成，物理原因是执行所需的物理条件满足。结算只判断物理执行结果，不评价社会正当性。
第 2 时刻，居民 01实际作出了“一种可被现场感知的声音、身体或物体信号”这一物理信号，用途记录为询问，接收目标是现场未指定接收者，并携带 2 个可见痕迹标记。此句只确认公开表达发生，不把它扩展为群体共识。

## Independently recomputed metrics

```json
{
  "as_of_tick": 2,
  "care": {
    "confidence_boundary": "Counts only explicit care/support/provision domains or a settled candidate whose recorded operation intent names material provision to a dependent; motive and relationship are not inferred.",
    "evidence_event_ids": [],
    "settled_response_chain_count": 0,
    "transfer_event_count": 0
  },
  "coordination_response": {
    "complete_individual_chain_count": 1,
    "confidence_boundary": "Individual counts require explicit observation, candidate, selection, attempt, settlement, and world-effect ancestry; signal-linked counts additionally require an explicit signal ancestor. Shared motive or institution is not inferred.",
    "evidence_event_ids": [],
    "multi_actor_signal_count": 0,
    "repeated_multi_actor_operation_group_count": 0,
    "responding_actor_count": 0,
    "signal_linked_chain_count": 0
  },
  "event_count": 42,
  "locations": {
    "alive_population": {
      "field": 0,
      "mine": 3,
      "outpost": 0,
      "river": 0,
      "settlement": 5
    },
    "all_recorded_population": {
      "field": 0,
      "mine": 3,
      "outpost": 0,
      "river": 0,
      "settlement": 5
    },
    "known_location_ids": [
      "field",
      "mine",
      "outpost",
      "river",
      "settlement"
    ],
    "location_count": 5
  },
  "movement": {
    "count": 0,
    "evidence_event_ids": [],
    "routes": {}
  },
  "population": {
    "alive": 8,
    "alive_by_stage": {
      "capable": 6,
      "dependent": 2
    },
    "birth_event_ids": [],
    "born": 0,
    "dead": 0,
    "death_event_ids": [],
    "died": 0,
    "grew": 0,
    "growth_event_ids": [],
    "initial": 8,
    "total_recorded": 8
  },
  "read_only": {
    "event_input_hash_after": "a393c3454e8d408cfd501c7e624f2e8f3f504edd41ca5d4d08340bc36d009d0c",
    "event_input_hash_before": "a393c3454e8d408cfd501c7e624f2e8f3f504edd41ca5d4d08340bc36d009d0c",
    "state_input_hash_after": "644e2d6a398dbb98955a8140f3fb279461e9d75d7c158e4353ce204dc6bc423c",
    "state_input_hash_before": "644e2d6a398dbb98955a8140f3fb279461e9d75d7c158e4353ce204dc6bc423c",
    "verified": true
  },
  "resources": {
    "current": {
      "by_account_kind": {
        "actor": {
          "food": 20,
          "marker": 0,
          "ore": 0
        },
        "environment": {
          "food": 28000,
          "marker": 0,
          "ore": 10000
        },
        "location": {
          "food": 420,
          "marker": 25,
          "ore": 0
        },
        "sink": {
          "food": 0,
          "marker": 0,
          "ore": 0
        }
      },
      "total_by_resource": {
        "food": 28440,
        "marker": 25,
        "ore": 10000
      }
    },
    "flows": {
      "all_transfers": {
        "amount_by_resource": {},
        "event_count": 0,
        "evidence_event_ids": []
      },
      "by_operation_domain": {},
      "classified": {
        "care": {
          "amount_by_resource": {},
          "event_count": 0,
          "evidence_event_ids": []
        },
        "consumption": {
          "amount_by_resource": {},
          "event_count": 0,
          "evidence_event_ids": []
        },
        "exchange": {
          "amount_by_resource": {},
          "event_count": 0,
          "evidence_event_ids": []
        },
        "loss": {
          "amount_by_resource": {},
          "event_count": 0,
          "evidence_event_ids": []
        },
        "other": {
          "amount_by_resource": {},
          "event_count": 0,
          "evidence_event_ids": []
        },
        "production": {
          "amount_by_resource": {},
          "event_count": 0,
          "evidence_event_ids": []
        }
      }
    },
    "initial": {
      "by_account_kind": {
        "actor": {
          "food": 20,
          "marker": 0,
          "ore": 0
        },
        "environment": {
          "food": 28000,
          "marker": 0,
          "ore": 10000
        },
        "location": {
          "food": 420,
          "marker": 25,
          "ore": 0
        },
        "sink": {
          "food": 0,
          "marker": 0,
          "ore": 0
        }
      },
      "total_by_resource": {
        "food": 28440,
        "marker": 25,
        "ore": 10000
      }
    }
  },
  "schema_version": "mcsk-ecosystem-analysis-v1",
  "state_consistency": {
    "compared_projection_hash": "50a81b5ac58c3a55ac7b691af8efa0aef4e54a9bdab8aeb6cbf1100fcb0f9b2c",
    "matches": true,
    "mismatch_count": 0,
    "mismatches": [],
    "state_projection_hash": "50a81b5ac58c3a55ac7b691af8efa0aef4e54a9bdab8aeb6cbf1100fcb0f9b2c"
  }
}
```

## Evidence boundary

The ledger, snapshots, checkpoint, metrics and evidence in this directory belong to this variant itself. Parent checks and their PASS/FAIL/INCONCLUSIVE verdict remain in `../../report.md` and `../../evidence.json`; they are not copied from the primary run into this control report.
