# E11 control variant — prior-custodian-present

Parent experiment verdict: **PASS**

This archive is the independently replayable matched-control or counterfactual input named `prior-custodian-present`. It does not receive a standalone positive verdict; the parent report compares it with the primary run.

## Control identity

- Parent experiment: `E11`
- Variant: `prior-custodian-present`
- Fixed seed: `20260722`
- Tick range: `0..9`
- Event count: `111`
- Journal digest: `7da55f2fdf20acca163dbac328fc8fc6465c4d46544f891f049b6205c40c7fbd`
- Final state hash: `76d312cf5cf6e2b0486fbf932ca4e91bbf3dc22bb3137af6018f90c99434d419`
- Independent audit: **PASS**

## Declared variables

```json
{
  "container": "object:cedar-chest",
  "matched_control": "same operations with the prior custodian remaining in the house",
  "seed": 20260722,
  "stored_object": "object:stored-lantern",
  "variant": "prior-custodian-present"
}
```

## Key timeline

- tick 1: `candidates_generated` / `e000000036:a2d9eb28237247be` / actor `p007`
- tick 1: `action_settled` / `e000000039:c61d0794801c3820` / actor `p007`
- tick 2: `candidates_generated` / `e000000046:c237ec7052aa93f9` / actor `p007`
- tick 2: `action_settled` / `e000000049:8174420d4da5528e` / actor `p007`
- tick 4: `candidates_generated` / `e000000061:28ab4b741f9dd250` / actor `p007`
- tick 4: `action_settled` / `e000000064:d41e0065158d8235` / actor `p007`
- tick 4: `signal_emitted` / `e000000065:0884c3a5bccb89ce` / actor `p007`
- tick 5: `candidates_generated` / `e000000071:0933c94018c27afa` / actor `p007`
- tick 5: `action_settled` / `e000000074:945301dbccd833fa` / actor `p007`
- tick 5: `signal_emitted` / `e000000075:60287adbbe26f29a` / actor `p007`
- tick 6: `candidates_generated` / `e000000081:3bc7ed9801ca039f` / actor `p003`
- tick 6: `action_settled` / `e000000084:e549530523697efd` / actor `p003`
- tick 8: `candidates_generated` / `e000000096:ae3ffc29294fa83d` / actor `p003`
- tick 8: `action_settled` / `e000000099:a8c6872b0a0fa39e` / actor `p003`
- tick 9: `candidates_generated` / `e000000106:c66e1f3319337614` / actor `p003`
- tick 9: `action_settled` / `e000000109:c54062c9e4c42361` / actor `p003`

## Whole-world story

第 0 时刻，世界开始记录 8 位人物、5 个公共地点、12 件实体物品和2 个可进入空间。后续社会识别只从实际事件链只读产生。
第 2 时刻，居民 08把雪松储物箱的打开状态从否 改为 是。只有这项物理状态能够直接影响后续可达性。
第 4 时刻，居民 08对“发出物理信号”的尝试结算为完成，物理原因是执行所需的物理条件满足。结算只判断物理执行结果，不评价社会正当性。
第 4 时刻，居民 08实际作出了“一种可被现场感知的声音、身体或物体信号”这一物理信号，用途记录为询问，接收目标是现场未指定接收者，并携带 2 个可见痕迹标记。此句只确认公开表达发生，不把它扩展为群体共识。
第 5 时刻，居民 08对“发出物理信号”的尝试结算为完成，物理原因是执行所需的物理条件满足。结算只判断物理执行结果，不评价社会正当性。
第 5 时刻，居民 08实际作出了“一种可被现场感知的声音、身体或物体信号”这一物理信号，用途记录为询问，接收目标是现场未指定接收者，并携带 2 个可见痕迹标记。此句只确认公开表达发生，不把它扩展为群体共识。
第 6 时刻，居民 04对“穿过入口进入空间”的尝试结算为完成，物理原因是一项已记录的物理条件。结算只判断物理执行结果，不评价社会正当性。
第 6 时刻，居民 04通过物理入口雪松屋门从空间外进入雪松屋内。这条记录不推断是否获得社会许可。
第 8 时刻，居民 04对“拿起并携带物体”的尝试结算为完成，物理原因是一项已记录的物理条件。结算只判断物理执行结果，不评价社会正当性。
第 8 时刻，居民 04实际移动了离身存放的铜提灯：从“位于雪松储物箱内部”变为“由居民 04实际携带”；实际持有者从无人变为居民 04，账本保管者从居民 08变为居民 04。这只陈述物理持有和保管变化。
第 9 时刻，居民 04对“把所持物体放到可达位置”的尝试结算为完成，物理原因是一项已记录的物理条件。结算只判断物理执行结果，不评价社会正当性。
第 9 时刻，居民 04实际移动了离身存放的铜提灯：从“由居民 04实际携带”变为“位于雪松屋内内部”；实际持有者从居民 04变为无人，账本保管者从居民 04变为居民 04。这只陈述物理持有和保管变化。

## Independently recomputed metrics

```json
{
  "as_of_tick": 9,
  "care": {
    "confidence_boundary": "Counts only explicit care/support/provision domains or a settled candidate whose recorded operation intent names material provision to a dependent; motive and relationship are not inferred.",
    "evidence_event_ids": [],
    "settled_response_chain_count": 0,
    "transfer_event_count": 0
  },
  "coordination_response": {
    "complete_individual_chain_count": 7,
    "confidence_boundary": "Individual counts require explicit observation, candidate, selection, attempt, settlement, and world-effect ancestry; signal-linked counts additionally require an explicit signal ancestor. Shared motive or institution is not inferred.",
    "evidence_event_ids": [],
    "multi_actor_signal_count": 0,
    "repeated_multi_actor_operation_group_count": 0,
    "responding_actor_count": 0,
    "signal_linked_chain_count": 0
  },
  "event_count": 111,
  "locations": {
    "alive_population": {
      "field": 0,
      "mine": 1,
      "outpost": 0,
      "river": 0,
      "settlement": 7
    },
    "all_recorded_population": {
      "field": 0,
      "mine": 1,
      "outpost": 0,
      "river": 0,
      "settlement": 7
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
    "event_input_hash_after": "8e8f9e46acd5f4b592612e907e3b2869f92fbe0788687841045864039abfb274",
    "event_input_hash_before": "8e8f9e46acd5f4b592612e907e3b2869f92fbe0788687841045864039abfb274",
    "state_input_hash_after": "76d312cf5cf6e2b0486fbf932ca4e91bbf3dc22bb3137af6018f90c99434d419",
    "state_input_hash_before": "76d312cf5cf6e2b0486fbf932ca4e91bbf3dc22bb3137af6018f90c99434d419",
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
    "compared_projection_hash": "485eb47ca3e9738b5c34a2b4c7fa90372182b7b41b838c989bbe4d29548767d0",
    "matches": true,
    "mismatch_count": 0,
    "mismatches": [],
    "state_projection_hash": "485eb47ca3e9738b5c34a2b4c7fa90372182b7b41b838c989bbe4d29548767d0"
  }
}
```

## Evidence boundary

The ledger, snapshots, checkpoint, metrics and evidence in this directory belong to this variant itself. Parent checks and their PASS/FAIL/INCONCLUSIVE verdict remain in `../../report.md` and `../../evidence.json`; they are not copied from the primary run into this control report.
