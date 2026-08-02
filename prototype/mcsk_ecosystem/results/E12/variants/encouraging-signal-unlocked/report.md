# E12 control variant — encouraging-signal-unlocked

Parent experiment verdict: **PASS**

This archive is the independently replayable matched-control or counterfactual input named `encouraging-signal-unlocked`. It does not receive a standalone positive verdict; the parent report compares it with the primary run.

## Control identity

- Parent experiment: `E12`
- Variant: `encouraging-signal-unlocked`
- Fixed seed: `20260722`
- Tick range: `0..7`
- Event count: `83`
- Journal digest: `ad373c726c8a13faadb248e20b87814235ec1514f0ac44123f3a9b2c7665ab0a`
- Final state hash: `f144bca55fd7d32ad6eb97c6e5ae758266579bbcca094df9ec536b6e907c0c09`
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
  "variant": "encouraging-signal-unlocked",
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
- tick 2: `candidates_generated` / `e000000046:54bf7bc6c941c149` / actor `p006`
- tick 2: `action_settled` / `e000000049:cef1d2fd4363faba` / actor `p006`
- tick 2: `signal_emitted` / `e000000050:6131d2fbe92e8ca9` / actor `p006`
- tick 3: `candidates_generated` / `e000000056:eb818376366d497f` / actor `p007`
- tick 3: `action_settled` / `e000000059:544f7336889eb0ec` / actor `p007`
- tick 3: `signal_emitted` / `e000000060:42a440f51f4f1b29` / actor `p007`
- tick 6: `candidates_generated` / `e000000068:0cb8dca8f504f129` / actor `p006`
- tick 6: `action_settled` / `e000000071:9128ec5491455e14` / actor `p006`
- tick 7: `candidates_generated` / `e000000078:6232ab28d68b69e1` / actor `p006`
- tick 7: `action_settled` / `e000000081:79da375a544b39ad` / actor `p006`

## Whole-world story

第 0 时刻，世界开始记录 8 位人物、5 个公共地点、12 件实体物品和2 个可进入空间。后续社会识别只从实际事件链只读产生。
第 0 时刻，防水随身袋作为容器进入世界时的物理状态为：由居民 08实际携带；实际保管者为 居民 08；质量 1、容量 5；处于打开状态；物理锁未锁定。这条物理记录本身不赋予访问权限。
第 1 时刻，居民 08对“穿过入口离开空间”的尝试结算为完成，物理原因是一项已记录的物理条件。结算只判断物理执行结果，不评价社会正当性。
第 1 时刻，居民 08通过物理入口雪松屋门从雪松屋内离开到空间外。这条记录不推断是否获得社会许可。
第 2 时刻，居民 07对“发出物理信号”的尝试结算为完成，物理原因是执行所需的物理条件满足。结算只判断物理执行结果，不评价社会正当性。
第 2 时刻，居民 07实际作出了“一种可被现场感知的声音、身体或物体信号”这一物理信号，用途记录为物理表达，接收目标是居民 08，并携带 2 个可见痕迹标记。此句只确认公开表达发生，不把它扩展为群体共识。
第 3 时刻，居民 08对“发出物理信号”的尝试结算为完成，物理原因是执行所需的物理条件满足。结算只判断物理执行结果，不评价社会正当性。
第 3 时刻，居民 08实际作出了“一种可被现场感知的声音、身体或物体信号”这一物理信号，用途记录为物理表达，接收目标是居民 07，并携带 2 个可见痕迹标记。此句只确认公开表达发生，不把它扩展为群体共识。
第 6 时刻，居民 07对“穿过入口进入空间”的尝试结算为完成，物理原因是一项已记录的物理条件。结算只判断物理执行结果，不评价社会正当性。
第 6 时刻，居民 07通过物理入口雪松屋门从空间外进入雪松屋内。这条记录不推断是否获得社会许可。
第 7 时刻，居民 07对“穿过入口离开空间”的尝试结算为完成，物理原因是一项已记录的物理条件。结算只判断物理执行结果，不评价社会正当性。
第 7 时刻，居民 07通过物理入口雪松屋门从雪松屋内离开到空间外。这条记录不推断是否获得社会许可。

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
      "e000000043:01ae3a0a51122aa2",
      "e000000046:54bf7bc6c941c149",
      "e000000047:bca58c5b4efb9fe1",
      "e000000048:9d188b95d900b255",
      "e000000049:cef1d2fd4363faba",
      "e000000050:6131d2fbe92e8ca9",
      "e000000053:7f0afb29cec9f41e",
      "e000000056:eb818376366d497f",
      "e000000057:a44c16fd4afe4c48",
      "e000000058:ec120e4f351e3a32",
      "e000000059:544f7336889eb0ec",
      "e000000060:42a440f51f4f1b29",
      "e000000075:32d69e9ab7152278",
      "e000000078:6232ab28d68b69e1",
      "e000000079:fe20cd5cf1de6539",
      "e000000080:88ce207c7753f433",
      "e000000081:79da375a544b39ad",
      "e000000082:a33b7f1d5cca2fca"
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
    "event_input_hash_after": "d711d99c03d3101a9f1f6721dc03823616e1f40cdd422bf709073bb646a9dd14",
    "event_input_hash_before": "d711d99c03d3101a9f1f6721dc03823616e1f40cdd422bf709073bb646a9dd14",
    "state_input_hash_after": "f144bca55fd7d32ad6eb97c6e5ae758266579bbcca094df9ec536b6e907c0c09",
    "state_input_hash_before": "f144bca55fd7d32ad6eb97c6e5ae758266579bbcca094df9ec536b6e907c0c09",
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
