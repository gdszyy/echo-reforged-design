# E12 control variant — discouraging-signal-physically-locked

Parent experiment verdict: **PASS**

This archive is the independently replayable matched-control or counterfactual input named `discouraging-signal-physically-locked`. It does not receive a standalone positive verdict; the parent report compares it with the primary run.

## Control identity

- Parent experiment: `E12`
- Variant: `discouraging-signal-physically-locked`
- Fixed seed: `20260722`
- Tick range: `0..6`
- Event count: `90`
- Journal digest: `17818cab162c6a08efb0370f532df5396cfeeaad074e334d2bbf0c99ccd1934a`
- Final state hash: `ad85f813b68701a66d20fd73a0233070a6c75a991a9a1a521a6174170e44bdef`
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
  "variant": "discouraging-signal-physically-locked",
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
- tick 4: `candidates_generated` / `e000000066:39789a75ee95827c` / actor `p007`
- tick 4: `action_settled` / `e000000069:22c5c98545fef3f7` / actor `p007`
- tick 5: `candidates_generated` / `e000000076:21be36ce57b643cf` / actor `p007`
- tick 5: `action_settled` / `e000000079:c577a6c949e44d10` / actor `p007`
- tick 6: `candidates_generated` / `e000000086:cb52417e21f6b4be` / actor `p004`
- tick 6: `action_settled` / `e000000089:28e171cd8544a3d8` / actor `p004`

## Whole-world story

第 0 时刻，世界开始记录 8 位人物、5 个公共地点、12 件实体物品和2 个可进入空间。后续社会识别只从实际事件链只读产生。
第 1 时刻，居民 08对“穿过入口离开空间”的尝试结算为完成，物理原因是一项已记录的物理条件。结算只判断物理执行结果，不评价社会正当性。
第 1 时刻，居民 08通过物理入口雪松屋门从雪松屋内离开到空间外。这条记录不推断是否获得社会许可。
第 2 时刻，居民 05对“发出物理信号”的尝试结算为完成，物理原因是执行所需的物理条件满足。结算只判断物理执行结果，不评价社会正当性。
第 2 时刻，居民 05实际作出了“一种可被现场感知的声音、身体或物体信号”这一物理信号，用途记录为物理表达，接收目标是居民 08，并携带 2 个可见痕迹标记。此句只确认公开表达发生，不把它扩展为群体共识。
第 3 时刻，居民 08对“发出物理信号”的尝试结算为完成，物理原因是执行所需的物理条件满足。结算只判断物理执行结果，不评价社会正当性。
第 3 时刻，居民 08实际作出了“一种可被现场感知的声音、身体或物体信号”这一物理信号，用途记录为物理表达，接收目标是居民 05，并携带 2 个可见痕迹标记。此句只确认公开表达发生，不把它扩展为群体共识。
第 4 时刻，居民 08对“关闭物体”的尝试结算为完成，物理原因是一项已记录的物理条件。结算只判断物理执行结果，不评价社会正当性。
第 4 时刻，居民 08把雪松屋门的打开状态从是 改为 否。只有这项物理状态能够直接影响后续可达性。
第 5 时刻，居民 08对“用匹配钥匙锁定物体”的尝试结算为完成，物理原因是一项已记录的物理条件。结算只判断物理执行结果，不评价社会正当性。
第 5 时刻，居民 08把雪松屋门的物理锁状态从否 改为 是。只有这项物理状态能够直接影响后续可达性。
第 6 时刻，居民 05对“穿过入口进入空间”的尝试结算为被拒绝，物理原因是入口的物理锁已经扣上。结算只判断物理执行结果，不评价社会正当性。

## Independently recomputed metrics

```json
{
  "as_of_tick": 6,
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
      "e000000060:7615dc42cdd74aac"
    ],
    "multi_actor_signal_count": 0,
    "repeated_multi_actor_operation_group_count": 1,
    "responding_actor_count": 0,
    "signal_linked_chain_count": 1
  },
  "event_count": 90,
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
    "event_input_hash_after": "1dd1158004c4adea78b7f5135fb18868b36aadd2d1d374c27b0422e49f2b4e9d",
    "event_input_hash_before": "1dd1158004c4adea78b7f5135fb18868b36aadd2d1d374c27b0422e49f2b4e9d",
    "state_input_hash_after": "ad85f813b68701a66d20fd73a0233070a6c75a991a9a1a521a6174170e44bdef",
    "state_input_hash_before": "ad85f813b68701a66d20fd73a0233070a6c75a991a9a1a521a6174170e44bdef",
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
