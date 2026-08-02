# E10 control variant — signal-without-body-obstruction

Parent experiment verdict: **PASS**

This archive is the independently replayable matched-control or counterfactual input named `signal-without-body-obstruction`. It does not receive a standalone positive verdict; the parent report compares it with the primary run.

## Control identity

- Parent experiment: `E10`
- Variant: `signal-without-body-obstruction`
- Fixed seed: `20260722`
- Tick range: `0..11`
- Event count: `141`
- Journal digest: `5ce7d49c052b331c20e5308de096cad5ce5d555de4ad60894f1ff4bd6486072f`
- Final state hash: `6b653b20603568974da076ebd7d8abae5c2ee03619ee38df2a2e6915f5f7fee6`
- Independent audit: **PASS**

## Declared variables

```json
{
  "custodian": "p007",
  "item": "object:carved-keepsake",
  "matched_control": "same history followed by a signal without bodily obstruction",
  "responder": "p004",
  "seed": 20260722,
  "variant": "signal-without-body-obstruction",
  "visitor": "p003"
}
```

## Key timeline

- tick 1: `candidates_generated` / `e000000036:d18545b5f950e0e6` / actor `p003`
- tick 1: `action_settled` / `e000000039:01162e288f242fe9` / actor `p003`
- tick 2: `candidates_generated` / `e000000046:4acf7c3386bfb9cc` / actor `p003`
- tick 2: `action_settled` / `e000000049:dc2b5f834e29087b` / actor `p003`
- tick 2: `signal_emitted` / `e000000050:05d16410a32f9e2b` / actor `p003`
- tick 7: `action_settled` / `e000000099:6964dde8bdd16ae1` / actor `p007`
- tick 7: `signal_emitted` / `e000000100:bd62b7667c3787f6` / actor `p007`
- tick 8: `candidates_generated` / `e000000106:70ff89d21e5efc4f` / actor `p003`
- tick 8: `action_settled` / `e000000109:ae7e95a6306f3a42` / actor `p003`
- tick 9: `candidates_generated` / `e000000116:1d94e029f1e5e26a` / actor `p003`
- tick 9: `action_settled` / `e000000119:b29c1d419214e1fd` / actor `p003`
- tick 10: `candidates_generated` / `e000000126:88d8067d197cddd8` / actor `p004`
- tick 10: `action_settled` / `e000000129:8064b770d274bfac` / actor `p004`
- tick 10: `signal_emitted` / `e000000130:ce466074b63bbb77` / actor `p004`
- tick 11: `candidates_generated` / `e000000136:a08d30ae4f251e01` / actor `p003`
- tick 11: `action_settled` / `e000000139:0db04c40ffaaf15f` / actor `p003`

## Whole-world story

第 0 时刻，世界开始记录 8 位人物、5 个公共地点、12 件实体物品和2 个可进入空间。后续社会识别只从实际事件链只读产生。
第 6 时刻，居民 04实际作出了“一种可被现场感知的声音、身体或物体信号”这一物理信号，用途记录为物理表达，接收目标是居民 08，并携带 3 个可见痕迹标记。此句只确认公开表达发生，不把它扩展为群体共识。
第 7 时刻，居民 08对“发出物理信号”的尝试结算为完成，物理原因是执行所需的物理条件满足。结算只判断物理执行结果，不评价社会正当性。
第 7 时刻，居民 08实际作出了“一种可被现场感知的声音、身体或物体信号”这一物理信号，用途记录为物理表达，接收目标是居民 04，并携带 3 个可见痕迹标记。此句只确认公开表达发生，不把它扩展为群体共识。
第 8 时刻，居民 04对“拿起并携带物体”的尝试结算为完成，物理原因是一项已记录的物理条件。结算只判断物理执行结果，不评价社会正当性。
第 8 时刻，居民 04实际移动了雕刻纪念物：从“位于防水随身袋内部”变为“由居民 04实际携带”；实际持有者从居民 08变为居民 04，账本保管者从居民 08变为居民 04。这只陈述物理持有和保管变化。
第 9 时刻，居民 04对“把所持物体放到可达位置”的尝试结算为完成，物理原因是一项已记录的物理条件。结算只判断物理执行结果，不评价社会正当性。
第 9 时刻，居民 04实际移动了雕刻纪念物：从“由居民 04实际携带”变为“位于防水随身袋内部”；实际持有者从居民 04变为居民 08，账本保管者从居民 04变为居民 08。这只陈述物理持有和保管变化。
第 10 时刻，居民 05对“发出物理信号”的尝试结算为完成，物理原因是执行所需的物理条件满足。结算只判断物理执行结果，不评价社会正当性。
第 10 时刻，居民 05实际作出了“一种可被现场感知的声音、身体或物体信号”这一物理信号，用途记录为物理表达，接收目标是居民 04，并携带 2 个可见痕迹标记。此句只确认公开表达发生，不把它扩展为群体共识。
第 11 时刻，居民 04对“拿起并携带物体”的尝试结算为完成，物理原因是一项已记录的物理条件。结算只判断物理执行结果，不评价社会正当性。
第 11 时刻，居民 04实际移动了雕刻纪念物：从“位于防水随身袋内部”变为“由居民 04实际携带”；实际持有者从居民 08变为居民 04，账本保管者从居民 08变为居民 04。这只陈述物理持有和保管变化。

## Independently recomputed metrics

```json
{
  "as_of_tick": 11,
  "care": {
    "confidence_boundary": "Counts only explicit care/support/provision domains or a settled candidate whose recorded operation intent names material provision to a dependent; motive and relationship are not inferred.",
    "evidence_event_ids": [],
    "settled_response_chain_count": 0,
    "transfer_event_count": 0
  },
  "coordination_response": {
    "complete_individual_chain_count": 11,
    "confidence_boundary": "Individual counts require explicit observation, candidate, selection, attempt, settlement, and world-effect ancestry; signal-linked counts additionally require an explicit signal ancestor. Shared motive or institution is not inferred.",
    "evidence_event_ids": [
      "e000000043:f4225c1397b3aa4e",
      "e000000046:4acf7c3386bfb9cc",
      "e000000047:852c40e2e87de44b",
      "e000000048:50a9ed41df927d31",
      "e000000049:dc2b5f834e29087b",
      "e000000050:05d16410a32f9e2b",
      "e000000053:ca4dd049380af4df",
      "e000000056:eeaf6f756bb22545",
      "e000000057:a2f9bf99ed0cc4fc",
      "e000000058:8c453f990d380dd0",
      "e000000059:62f3beee0255b30e",
      "e000000060:f9846982028c3c78",
      "e000000083:0da2f945f7b55243",
      "e000000086:34bbaa4fe42f3d61",
      "e000000087:764b4f3125566f9e",
      "e000000088:555c75208f1f77da",
      "e000000089:1403db57ae9925d2",
      "e000000090:0927cfd47fd9f53c",
      "e000000093:ab50f8bdd54fb250",
      "e000000096:5815c063ae4b040a",
      "e000000097:323a3bd450265a8c",
      "e000000098:c1b0f5e604933d03",
      "e000000099:6964dde8bdd16ae1",
      "e000000100:bd62b7667c3787f6",
      "e000000123:c03a961c2203fac8",
      "e000000126:88d8067d197cddd8",
      "e000000127:f6fdb1b0a7b241e0",
      "e000000128:cc6814b65780f478",
      "e000000129:8064b770d274bfac",
      "e000000130:ce466074b63bbb77"
    ],
    "multi_actor_signal_count": 0,
    "repeated_multi_actor_operation_group_count": 1,
    "responding_actor_count": 0,
    "signal_linked_chain_count": 5
  },
  "event_count": 141,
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
    "event_input_hash_after": "b40015c58983e397ecf8c225cf905026016275166495b100f96cd447db596a7c",
    "event_input_hash_before": "b40015c58983e397ecf8c225cf905026016275166495b100f96cd447db596a7c",
    "state_input_hash_after": "6b653b20603568974da076ebd7d8abae5c2ee03619ee38df2a2e6915f5f7fee6",
    "state_input_hash_before": "6b653b20603568974da076ebd7d8abae5c2ee03619ee38df2a2e6915f5f7fee6",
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
