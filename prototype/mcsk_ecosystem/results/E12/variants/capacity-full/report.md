# E12 control variant — capacity-full

Parent experiment verdict: **PASS**

This archive is the independently replayable matched-control or counterfactual input named `capacity-full`. It does not receive a standalone positive verdict; the parent report compares it with the primary run.

## Control identity

- Parent experiment: `E12`
- Variant: `capacity-full`
- Fixed seed: `20260722`
- Tick range: `0..1`
- Event count: `40`
- Journal digest: `97d8d0a2e63114742dc346a9dd5ce9282f2178d402635c9fa1c27c716d85127d`
- Final state hash: `0e10f0c7f66541d7a74af117ec2a2520a8b2acd121ef931e1dd8d471915a451e`
- Independent audit: **PASS**

## Declared variables

```json
{
  "matched_controls": [
    "encouraging/open",
    "discouraging/open/contrary",
    "discouraging/physically-locked",
    "capacity-full"
  ],
  "responder": "p007",
  "seed": 20260722,
  "space": "space:cedar-house",
  "variant": "capacity-full",
  "visitors_selected_by_profile_predicate": {
    "host": "p007",
    "intruding": "p004",
    "restrained": "p006",
    "visitor": "p006"
  }
}
```

## Key timeline

- tick 1: `candidates_generated` / `e000000036:b01d8ca59a430665` / actor `p006`
- tick 1: `action_settled` / `e000000039:57d48739951bf7f3` / actor `p006`

## Whole-world story

第 0 时刻，世界开始记录 8 位人物、5 个公共地点、12 件实体物品和2 个可进入空间。后续社会识别只从实际事件链只读产生。
第 0 时刻，雪松屋门作为出入口进入世界时的物理状态为：位于聚居地；实际保管者为 未指定；质量 0、容量 0；处于打开状态；物理锁未锁定。这条物理记录本身不赋予访问权限。
第 0 时刻，雪松屋门钥匙作为普通物品进入世界时的物理状态为：由居民 08实际携带；实际保管者为 居民 08；质量 1、容量 0。这条物理记录本身不赋予访问权限。
第 0 时刻，住处出入记录作为实物记录进入世界时的物理状态为：位于聚居地；实际保管者为 未指定；质量 0、容量 0；带有 2 个可见痕迹标记。这条物理记录本身不赋予访问权限。
第 0 时刻，手绘保管提示作为实物记录进入世界时的物理状态为：位于雪松屋内内部；实际保管者为 未指定；质量 0、容量 0；带有 2 个可见痕迹标记。这条物理记录本身不赋予访问权限。
第 0 时刻，矿区门槛警示铃作为固定设施进入世界时的物理状态为：位于矿区；实际保管者为 未指定；质量 0、容量 0。这条物理记录本身不赋予访问权限。
第 0 时刻，矿井木门作为出入口进入世界时的物理状态为：位于矿区；实际保管者为 未指定；质量 0、容量 0；处于打开状态；物理锁未锁定。这条物理记录本身不赋予访问权限。
第 0 时刻，矿区红色警示柱作为物理标记进入世界时的物理状态为：位于矿区；实际保管者为 未指定；质量 0、容量 0；带有 2 个可见痕迹标记。这条物理记录本身不赋予访问权限。
第 0 时刻，物品应对炭笔记录作为实物记录进入世界时的物理状态为：位于雪松屋内内部；实际保管者为 未指定；质量 0、容量 0；带有 2 个可见痕迹标记。这条物理记录本身不赋予访问权限。
第 0 时刻，离身存放的铜提灯作为普通物品进入世界时的物理状态为：位于雪松储物箱内部；实际保管者为 居民 08；质量 2、容量 0。这条物理记录本身不赋予访问权限。
第 0 时刻，防水随身袋作为容器进入世界时的物理状态为：由居民 08实际携带；实际保管者为 居民 08；质量 1、容量 5；处于打开状态；物理锁未锁定。这条物理记录本身不赋予访问权限。
第 1 时刻，居民 07对“穿过入口进入空间”的尝试结算为被拒绝，物理原因是一项已记录的物理条件。结算只判断物理执行结果，不评价社会正当性。

## Independently recomputed metrics

```json
{
  "as_of_tick": 1,
  "care": {
    "confidence_boundary": "Counts only explicit care/support/provision domains or a settled candidate whose recorded operation intent names material provision to a dependent; motive and relationship are not inferred.",
    "evidence_event_ids": [],
    "settled_response_chain_count": 0,
    "transfer_event_count": 0
  },
  "coordination_response": {
    "complete_individual_chain_count": 0,
    "confidence_boundary": "Individual counts require explicit observation, candidate, selection, attempt, settlement, and world-effect ancestry; signal-linked counts additionally require an explicit signal ancestor. Shared motive or institution is not inferred.",
    "evidence_event_ids": [],
    "multi_actor_signal_count": 0,
    "repeated_multi_actor_operation_group_count": 0,
    "responding_actor_count": 0,
    "signal_linked_chain_count": 0
  },
  "event_count": 40,
  "locations": {
    "alive_population": {
      "field": 0,
      "mine": 0,
      "outpost": 0,
      "river": 0,
      "settlement": 8
    },
    "all_recorded_population": {
      "field": 0,
      "mine": 0,
      "outpost": 0,
      "river": 0,
      "settlement": 8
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
    "event_input_hash_after": "4eb15b2cd3305d117d83845433210eb80f6a435fe3d891fa17473b62ed1c1607",
    "event_input_hash_before": "4eb15b2cd3305d117d83845433210eb80f6a435fe3d891fa17473b62ed1c1607",
    "state_input_hash_after": "0e10f0c7f66541d7a74af117ec2a2520a8b2acd121ef931e1dd8d471915a451e",
    "state_input_hash_before": "0e10f0c7f66541d7a74af117ec2a2520a8b2acd121ef931e1dd8d471915a451e",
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
    "compared_projection_hash": "a05a93427315f74b361f002bf27ebe0e4e39b24008052d52893fa603ef7d64d7",
    "matches": true,
    "mismatch_count": 0,
    "mismatches": [],
    "state_projection_hash": "a05a93427315f74b361f002bf27ebe0e4e39b24008052d52893fa603ef7d64d7"
  }
}
```

## Evidence boundary

The ledger, snapshots, checkpoint, metrics and evidence in this directory belong to this variant itself. Parent checks and their PASS/FAIL/INCONCLUSIVE verdict remain in `../../report.md` and `../../evidence.json`; they are not copied from the primary run into this control report.
