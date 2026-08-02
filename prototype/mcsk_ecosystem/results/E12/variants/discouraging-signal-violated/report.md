# E12 control variant — discouraging-signal-violated

Parent experiment verdict: **PASS**

This archive is the independently replayable matched-control or counterfactual input named `discouraging-signal-violated`. It does not receive a standalone positive verdict; the parent report compares it with the primary run.

## Control identity

- Parent experiment: `E12`
- Variant: `discouraging-signal-violated`
- Fixed seed: `20260722`
- Tick range: `0..7`
- Event count: `83`
- Journal digest: `7405f41361ee02dfb2f8735e41ddb7a770468c4a23dc547a0ef2b561f1b07779`
- Final state hash: `2ab02944373aaed9758531ec7bf2f0e0ea336366ac0215cd2cdeb533012550b8`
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
  "variant": "discouraging-signal-violated",
  "visitors_selected_by_profile_predicate": {
    "host": "p007",
    "intruding": "p004",
    "restrained": "p006",
    "visitor": "p006"
  }
}
```

## Key timeline

- tick 1: `candidates_generated` / `e000000036:9505d627326b981a` / actor `p007`
- tick 1: `action_settled` / `e000000039:66a0720b15eede5a` / actor `p007`
- tick 2: `candidates_generated` / `e000000046:4808d69d8704726a` / actor `p004`
- tick 2: `action_settled` / `e000000049:6606e865d79466d8` / actor `p004`
- tick 2: `signal_emitted` / `e000000050:affdbab31823041b` / actor `p004`
- tick 3: `candidates_generated` / `e000000056:7812d61b4163aac4` / actor `p007`
- tick 3: `action_settled` / `e000000059:e11fa684d985d500` / actor `p007`
- tick 3: `signal_emitted` / `e000000060:7615dc42cdd74aac` / actor `p007`
- tick 6: `candidates_generated` / `e000000068:2f967674a177bf68` / actor `p004`
- tick 6: `action_settled` / `e000000071:e99c6bbc8f25daa9` / actor `p004`
- tick 7: `candidates_generated` / `e000000078:bda247caf2b4d1c6` / actor `p004`
- tick 7: `action_settled` / `e000000081:04fee3b1f95d56ab` / actor `p004`

## Whole-world story

第 0 时刻，世界开始记录 8 位人物、5 个公共地点、12 件实体物品和2 个可进入空间。后续社会识别只从实际事件链只读产生。
第 0 时刻，防水随身袋作为容器进入世界时的物理状态为：由居民 08实际携带；实际保管者为 居民 08；质量 1、容量 5；处于打开状态；物理锁未锁定。这条物理记录本身不赋予访问权限。
第 1 时刻，居民 08对“穿过入口离开空间”的尝试结算为完成，物理原因是一项已记录的物理条件。结算只判断物理执行结果，不评价社会正当性。
第 1 时刻，居民 08通过物理入口雪松屋门从雪松屋内离开到空间外。这条记录不推断是否获得社会许可。
第 2 时刻，居民 05对“发出物理信号”的尝试结算为完成，物理原因是执行所需的物理条件满足。结算只判断物理执行结果，不评价社会正当性。
第 2 时刻，居民 05实际作出了“一种可被现场感知的声音、身体或物体信号”这一物理信号，用途记录为物理表达，接收目标是居民 08，并携带 2 个可见痕迹标记。此句只确认公开表达发生，不把它扩展为群体共识。
第 3 时刻，居民 08对“发出物理信号”的尝试结算为完成，物理原因是执行所需的物理条件满足。结算只判断物理执行结果，不评价社会正当性。
第 3 时刻，居民 08实际作出了“一种可被现场感知的声音、身体或物体信号”这一物理信号，用途记录为物理表达，接收目标是居民 05，并携带 2 个可见痕迹标记。此句只确认公开表达发生，不把它扩展为群体共识。
第 6 时刻，居民 05对“穿过入口进入空间”的尝试结算为完成，物理原因是一项已记录的物理条件。结算只判断物理执行结果，不评价社会正当性。
第 6 时刻，居民 05通过物理入口雪松屋门从空间外进入雪松屋内。这条记录不推断是否获得社会许可。
第 7 时刻，居民 05对“穿过入口离开空间”的尝试结算为完成，物理原因是一项已记录的物理条件。结算只判断物理执行结果，不评价社会正当性。
第 7 时刻，居民 05通过物理入口雪松屋门从雪松屋内离开到空间外。这条记录不推断是否获得社会许可。

## Independently recomputed metrics

```json
{
  "as_of_tick": 7,
  "care": {
    "confidence_boundary": "Counts only explicit care/support/provision domains or a settled candidate whose recorded operation intent names material provision to a dependent; motive and relationship are not inferred.",
    "evidence_event_ids": [],
    "settled_response_chain_count": 0,
    "transfer_event_count": 0
  },
  "coordination_response": {
    "complete_individual_chain_count": 5,
    "confidence_boundary": "Individual counts require explicit observation, candidate, selection, attempt, settlement, and world-effect ancestry; signal-linked counts additionally require an explicit signal ancestor. Shared motive or institution is not inferred.",
    "evidence_event_ids": [
      "e000000033:a19749f795d5c7a2",
      "e000000036:9505d627326b981a",
      "e000000037:f2938e3cc05df85f",
      "e000000038:f45cbb390424179f",
      "e000000039:66a0720b15eede5a",
      "e000000040:c15d0dde48074315",
      "e000000043:e40117bd13b0add3",
      "e000000046:4808d69d8704726a",
      "e000000047:775a434c158bd2a6",
      "e000000048:dfdca489f5e7fd15",
      "e000000049:6606e865d79466d8",
      "e000000050:affdbab31823041b",
      "e000000053:34081d47bd8b0c7c",
      "e000000056:7812d61b4163aac4",
      "e000000057:241f20af18251712",
      "e000000058:6dc97dffb26398b2",
      "e000000059:e11fa684d985d500",
      "e000000060:7615dc42cdd74aac",
      "e000000075:95363646cf08d3d7",
      "e000000078:bda247caf2b4d1c6",
      "e000000079:dff0b57eb2273faf",
      "e000000080:d5056c75c91a7b7b",
      "e000000081:04fee3b1f95d56ab",
      "e000000082:37709c38b1d06a6e"
    ],
    "multi_actor_signal_count": 0,
    "repeated_multi_actor_operation_group_count": 2,
    "responding_actor_count": 0,
    "signal_linked_chain_count": 2
  },
  "event_count": 83,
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
    "event_input_hash_after": "eeeffdd3fc6a9231f9aae3d1ab247b493d522e60effb0a88297355966c42ebfb",
    "event_input_hash_before": "eeeffdd3fc6a9231f9aae3d1ab247b493d522e60effb0a88297355966c42ebfb",
    "state_input_hash_after": "2ab02944373aaed9758531ec7bf2f0e0ea336366ac0215cd2cdeb533012550b8",
    "state_input_hash_before": "2ab02944373aaed9758531ec7bf2f0e0ea336366ac0215cd2cdeb533012550b8",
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
