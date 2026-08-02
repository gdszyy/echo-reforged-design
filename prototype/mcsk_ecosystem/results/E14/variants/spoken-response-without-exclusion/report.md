# E14 control variant — spoken-response-without-exclusion

Parent experiment verdict: **PASS**

This archive is the independently replayable matched-control or counterfactual input named `spoken-response-without-exclusion`. It does not receive a standalone positive verdict; the parent report compares it with the primary run.

## Control identity

- Parent experiment: `E14`
- Variant: `spoken-response-without-exclusion`
- Fixed seed: `20260722`
- Tick range: `0..12`
- Event count: `131`
- Journal digest: `f8f227fa5f200910d5e8dc966faddd7adbdfd71b4cbefb6064d8c2029cceaf5b`
- Final state hash: `0ecce2f2567605e7bcc6d7091f027f34f4bf6028bdefb0c0259f2548327f6b28`
- Independent audit: **PASS**

## Declared variables

```json
{
  "interaction_loop": "repeat the same signal-response opportunity; do not prescribe the selected operation",
  "matched_control": "same source contact and response history with a spoken response but no body block",
  "practice": "mine threshold warning",
  "roles_selected_by_profile_predicate": {
    "dissenter": "p004",
    "entrant": "p001",
    "profiles": {
      "p001": {
        "ambiguity_tolerance_u64": 6,
        "choice_seed_u64": 1,
        "copy_precision_u64": 6,
        "effort_sensitivity_u64": 2,
        "response_assertiveness_u64": 4,
        "threshold_caution_u64": 4
      },
      "p002": {
        "ambiguity_tolerance_u64": 6,
        "choice_seed_u64": 2,
        "copy_precision_u64": 5,
        "effort_sensitivity_u64": 8,
        "response_assertiveness_u64": 2,
        "threshold_caution_u64": 4
      },
      "p003": {
        "ambiguity_tolerance_u64": 5,
        "choice_seed_u64": 5,
        "copy_precision_u64": 8,
        "effort_sensitivity_u64": 2,
        "response_assertiveness_u64": 1,
        "threshold_caution_u64": 4
      },
      "p004": {
        "ambiguity_tolerance_u64": 8,
        "choice_seed_u64": 4,
        "copy_precision_u64": 8,
        "effort_sensitivity_u64": 1,
        "response_assertiveness_u64": 7,
        "threshold_caution_u64": 1
      }
    },
    "selection_predicates": {
      "dissenter": "maximum response_assertiveness plus ambiguity_tolerance",
      "entrant": "minimum response_assertiveness plus ambiguity_tolerance among remaining actors",
      "strategic_actor": "maximum effort_sensitivity among remaining actors",
      "supporter": "maximum copy_precision then minimum response_assertiveness"
    },
    "strategic_actor": "p002",
    "supporter": "p003"
  },
  "seed": 20260722,
  "variant": "spoken-response-without-exclusion"
}
```

## Key timeline

- tick 4: `candidates_generated` / `e000000051:2d5984d770bb5112` / actor `p003`
- tick 4: `action_settled` / `e000000054:0122458b11ec6968` / actor `p003`
- tick 4: `signal_emitted` / `e000000055:db5d0ca4f954569f` / actor `p003`
- tick 5: `candidates_generated` / `e000000061:810d54cd132272de` / actor `p004`
- tick 5: `action_settled` / `e000000064:d3d9e3ba8f7064cf` / actor `p004`
- tick 9: `candidates_generated` / `e000000096:2a9bcf75181f0183` / actor `p001`
- tick 9: `action_settled` / `e000000099:8fbbc83a7003d16f` / actor `p001`
- tick 9: `signal_emitted` / `e000000100:e6024d2f94a2dee3` / actor `p001`
- tick 10: `candidates_generated` / `e000000106:487fbf3661324fb2` / actor `p003`
- tick 10: `action_settled` / `e000000109:65b5e15628ea8bb3` / actor `p003`
- tick 10: `signal_emitted` / `e000000110:c86c4edde5cf13ce` / actor `p003`
- tick 11: `candidates_generated` / `e000000116:bce1efb9af869047` / actor `p001`
- tick 11: `action_settled` / `e000000119:93d4165b190f3e1f` / actor `p001`
- tick 11: `signal_emitted` / `e000000120:7db46104a020eaaf` / actor `p001`
- tick 12: `candidates_generated` / `e000000126:4648d1cca798e5e5` / actor `p001`
- tick 12: `action_settled` / `e000000129:15bc89e0be207604` / actor `p001`

## Whole-world story

第 0 时刻，世界开始记录 8 位人物、5 个公共地点、12 件实体物品和2 个可进入空间。后续社会识别只从实际事件链只读产生。
第 6 时刻，居民 05实际作出了“一种可被现场感知的声音、身体或物体信号”这一物理信号，用途记录为具体回应，接收目标是居民 02，并携带 3 个可见痕迹标记。此句只确认公开表达发生，不把它扩展为群体共识。
第 8 时刻，居民 03对“穿过入口进入空间”的尝试结算为完成，物理原因是一项已记录的物理条件。结算只判断物理执行结果，不评价社会正当性。
第 8 时刻，居民 03通过物理入口矿井木门从空间外进入已开采矿室。这条记录不推断是否获得社会许可。
第 9 时刻，居民 02对“发出物理信号”的尝试结算为完成，物理原因是执行所需的物理条件满足。结算只判断物理执行结果，不评价社会正当性。
第 9 时刻，居民 02实际作出了“一种可被现场感知的声音、身体或物体信号”这一物理信号，用途记录为对进入请求的回应，接收目标是居民 04，并携带 1 个可见痕迹标记。此句只确认公开表达发生，不把它扩展为群体共识。
第 10 时刻，居民 04对“发出物理信号”的尝试结算为完成，物理原因是执行所需的物理条件满足。结算只判断物理执行结果，不评价社会正当性。
第 10 时刻，居民 04实际作出了“一种可被现场感知的声音、身体或物体信号”这一物理信号，用途记录为对进入请求的回应，接收目标是居民 02，并携带 1 个可见痕迹标记。此句只确认公开表达发生，不把它扩展为群体共识。
第 11 时刻，居民 02对“发出物理信号”的尝试结算为完成，物理原因是执行所需的物理条件满足。结算只判断物理执行结果，不评价社会正当性。
第 11 时刻，居民 02实际作出了“一种可被现场感知的声音、身体或物体信号”这一物理信号，用途记录为对进入请求的回应，接收目标是居民 04，并携带 1 个可见痕迹标记。此句只确认公开表达发生，不把它扩展为群体共识。
第 12 时刻，居民 02对“穿过入口进入空间”的尝试结算为完成，物理原因是一项已记录的物理条件。结算只判断物理执行结果，不评价社会正当性。
第 12 时刻，居民 02通过物理入口矿井木门从空间外进入已开采矿室。这条记录不推断是否获得社会许可。

## Independently recomputed metrics

```json
{
  "as_of_tick": 12,
  "care": {
    "confidence_boundary": "Counts only explicit care/support/provision domains or a settled candidate whose recorded operation intent names material provision to a dependent; motive and relationship are not inferred.",
    "evidence_event_ids": [],
    "settled_response_chain_count": 0,
    "transfer_event_count": 0
  },
  "coordination_response": {
    "complete_individual_chain_count": 8,
    "confidence_boundary": "Individual counts require explicit observation, candidate, selection, attempt, settlement, and world-effect ancestry; signal-linked counts additionally require an explicit signal ancestor. Shared motive or institution is not inferred.",
    "evidence_event_ids": [
      "e000000033:45ec7059e8997a85",
      "e000000038:ac11bc065b061776",
      "e000000043:9413a20b98c05bff",
      "e000000048:4e4665a494e6c34c",
      "e000000051:2d5984d770bb5112",
      "e000000052:9b04477a0afe4f77",
      "e000000053:e83b6d2e9a57bad2",
      "e000000054:0122458b11ec6968",
      "e000000055:db5d0ca4f954569f",
      "e000000058:52942ad2975d5223",
      "e000000061:810d54cd132272de",
      "e000000062:fcec1328b2b0327e",
      "e000000063:658bc7c59c4d4d95",
      "e000000064:d3d9e3ba8f7064cf",
      "e000000065:dd628d8184924603",
      "e000000068:3be3f8b25f28b611",
      "e000000071:9e178774d79208f5",
      "e000000072:7597fc39522c86e7",
      "e000000073:a6113f9ba430dd3c",
      "e000000074:fb870c574b36cb53",
      "e000000075:b77072a676bbab75",
      "e000000078:3f1535fbbf6a03bf",
      "e000000083:86d350d4110f2a38",
      "e000000086:ed5dd9106905d7a4",
      "e000000087:09d3b62ec04fb14f",
      "e000000088:a1630c46352ce5c2",
      "e000000089:c645262c9e7144b1",
      "e000000090:e17013712697bd9b",
      "e000000093:353b75a420c98e05",
      "e000000096:2a9bcf75181f0183",
      "e000000097:cb1357447180c35b",
      "e000000098:88b129edd3cffe4f",
      "e000000099:8fbbc83a7003d16f",
      "e000000100:e6024d2f94a2dee3",
      "e000000103:6ad5714e94054989",
      "e000000106:487fbf3661324fb2",
      "e000000107:814e7df475a2c7bc",
      "e000000108:a60584d8e1e50473",
      "e000000109:65b5e15628ea8bb3",
      "e000000110:c86c4edde5cf13ce",
      "e000000113:a9d348518d4bbe68",
      "e000000116:bce1efb9af869047",
      "e000000117:854015792d4e0454",
      "e000000118:e7bb0c5aa30f949a",
      "e000000119:93d4165b190f3e1f",
      "e000000120:7db46104a020eaaf",
      "e000000123:2024d73310f5734a",
      "e000000126:4648d1cca798e5e5",
      "e000000127:d65d79acaf093c8b",
      "e000000128:764ce58c08d0f703",
      "e000000129:15bc89e0be207604",
      "e000000130:a9d2452a0e7b428d"
    ],
    "multi_actor_signal_count": 1,
    "repeated_multi_actor_operation_group_count": 2,
    "responding_actor_count": 2,
    "signal_linked_chain_count": 5
  },
  "event_count": 131,
  "locations": {
    "alive_population": {
      "field": 0,
      "mine": 4,
      "outpost": 0,
      "river": 0,
      "settlement": 4
    },
    "all_recorded_population": {
      "field": 0,
      "mine": 4,
      "outpost": 0,
      "river": 0,
      "settlement": 4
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
    "event_input_hash_after": "38b082fa2171b74b4b8df21e6c30bae09f7191141e35c02f51be791f61948e25",
    "event_input_hash_before": "38b082fa2171b74b4b8df21e6c30bae09f7191141e35c02f51be791f61948e25",
    "state_input_hash_after": "0ecce2f2567605e7bcc6d7091f027f34f4bf6028bdefb0c0259f2548327f6b28",
    "state_input_hash_before": "0ecce2f2567605e7bcc6d7091f027f34f4bf6028bdefb0c0259f2548327f6b28",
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
    "compared_projection_hash": "59895dbac5c7dd58f959d1048a0f4ef34dfaaa84703072bb0f7a0c23906be832",
    "matches": true,
    "mismatch_count": 0,
    "mismatches": [],
    "state_projection_hash": "59895dbac5c7dd58f959d1048a0f4ef34dfaaa84703072bb0f7a0c23906be832"
  }
}
```

## Evidence boundary

The ledger, snapshots, checkpoint, metrics and evidence in this directory belong to this variant itself. Parent checks and their PASS/FAIL/INCONCLUSIVE verdict remain in `../../report.md` and `../../evidence.json`; they are not copied from the primary run into this control report.
