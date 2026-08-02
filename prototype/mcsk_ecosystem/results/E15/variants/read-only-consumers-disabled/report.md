# E15 control variant — read-only-consumers-disabled

Parent experiment verdict: **PASS**

This archive is the independently replayable matched-control or counterfactual input named `read-only-consumers-disabled`. It does not receive a standalone positive verdict; the parent report compares it with the primary run.

## Control identity

- Parent experiment: `E15`
- Variant: `read-only-consumers-disabled`
- Fixed seed: `20260722`
- Tick range: `0..40`
- Event count: `382`
- Journal digest: `df705141dbf3f851fe57cd20240c9cad4eae0bd8b85e3aa898557c59a40668f4`
- Final state hash: `b2efdf52186302d0bd536df4ed86a3d074bc0d148deebdbc64373b8110bda2fd`
- Independent audit: **PASS**

## Declared variables

```json
{
  "diagnostic_consumer_enabled": true,
  "matched_control": "identical run with all read-only consumers disabled",
  "recognizer_consumer_enabled": true,
  "required_first_break_codes": [
    "NO_WORLD_OBJECT",
    "NO_ACCESS_AFFORDANCE",
    "NOT_OBSERVED",
    "NOT_INTERPRETED",
    "NOT_RETAINED",
    "NO_CANDIDATE",
    "NOT_SELECTED",
    "ATTEMPT_FAILED",
    "NO_SOCIAL_RESPONSE",
    "PATTERN_NOT_RECOGNIZED",
    "NARRATIVE_REJECTED",
    "UI_NOT_RENDERED"
  ],
  "roles_selected_by_physical_state_and_profile_predicate": {
    "critic": "p004",
    "custodian": "p007",
    "ignored_actor": "p002",
    "learner": "p005",
    "profiles": {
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
      },
      "p005": {
        "ambiguity_tolerance_u64": 3,
        "choice_seed_u64": 1,
        "copy_precision_u64": 4,
        "effort_sensitivity_u64": 6,
        "response_assertiveness_u64": 7,
        "threshold_caution_u64": 4
      },
      "p007": {
        "ambiguity_tolerance_u64": 4,
        "choice_seed_u64": 8,
        "copy_precision_u64": 8,
        "effort_sensitivity_u64": 3,
        "response_assertiveness_u64": 8,
        "threshold_caution_u64": 3
      }
    },
    "selection_predicates": {
      "critic": "maximum response_assertiveness plus ambiguity_tolerance among remaining actors",
      "custodian": "initial physical custodian of the cedar chest",
      "ignored_actor": "maximum effort_sensitivity among remaining actors",
      "learner": "minimum copy_precision then maximum effort_sensitivity among remaining actors",
      "visitor": "maximum copy_precision then minimum response_assertiveness among remaining actors"
    },
    "visitor": "p003"
  },
  "seed": 20260722,
  "variant": "read-only-consumers-disabled"
}
```

## Key timeline

- tick 1: `candidates_generated` / `e000000036:3667f1abac6b5ce6` / actor `p007`
- tick 1: `action_settled` / `e000000039:3db7aa5dce557c17` / actor `p007`
- tick 2: `candidates_generated` / `e000000046:f14560d60e9f76da` / actor `p007`
- tick 2: `action_settled` / `e000000049:1ddfcc0027470360` / actor `p007`
- tick 4: `candidates_generated` / `e000000061:762538744d243091` / actor `p003`
- tick 37: `action_settled` / `e000000350:2866097b33506822` / actor `p004`
- tick 37: `signal_emitted` / `e000000351:850ecddfbc43c122` / actor `p004`
- tick 38: `candidates_generated` / `e000000357:cc89460044d214a4` / actor `p007`
- tick 38: `action_settled` / `e000000360:4dd53a697e439108` / actor `p007`
- tick 38: `signal_emitted` / `e000000361:956d5870bebf401c` / actor `p007`
- tick 39: `candidates_generated` / `e000000367:bf284d22d4a2f250` / actor `p004`
- tick 39: `action_settled` / `e000000370:b679430a9b0cc066` / actor `p004`
- tick 39: `signal_emitted` / `e000000371:ce9e5d4ad71cafe7` / actor `p004`
- tick 40: `candidates_generated` / `e000000377:251515b1b4a9f799` / actor `p007`
- tick 40: `action_settled` / `e000000380:30e20e05070e033a` / actor `p007`
- tick 40: `signal_emitted` / `e000000381:d5e40088364664eb` / actor `p007`

## Whole-world story

第 0 时刻，世界开始记录 8 位人物、5 个公共地点、12 件实体物品和2 个可进入空间。后续社会识别只从实际事件链只读产生。
第 35 时刻，居民 05对“把身体置于通路上”的尝试结算为完成，物理原因是一项已记录的物理条件。结算只判断物理执行结果，不评价社会正当性。
第 35 时刻，居民 05把身体置于矿井木门的访问路径上；当前阻拦者是居民 05。这是可造成硬阻止的身体事实。
第 36 时刻，居民 04对“穿过入口进入空间”的尝试结算为被拒绝，物理原因是有人以身体挡住入口。结算只判断物理执行结果，不评价社会正当性。
第 37 时刻，居民 05对“发出物理信号”的尝试结算为完成，物理原因是执行所需的物理条件满足。结算只判断物理执行结果，不评价社会正当性。
第 37 时刻，居民 05实际作出了“一种可被现场感知的声音、身体或物体信号”这一物理信号，用途记录为实践表达，接收目标是居民 08，并携带 2 个可见痕迹标记。此句只确认公开表达发生，不把它扩展为群体共识。
第 38 时刻，居民 08对“发出物理信号”的尝试结算为完成，物理原因是执行所需的物理条件满足。结算只判断物理执行结果，不评价社会正当性。
第 38 时刻，居民 08实际作出了“一种可被现场感知的声音、身体或物体信号”这一物理信号，用途记录为具体回应，接收目标是居民 05，并携带 3 个可见痕迹标记。此句只确认公开表达发生，不把它扩展为群体共识。
第 39 时刻，居民 05对“发出物理信号”的尝试结算为完成，物理原因是执行所需的物理条件满足。结算只判断物理执行结果，不评价社会正当性。
第 39 时刻，居民 05实际作出了“一种可被现场感知的声音、身体或物体信号”这一物理信号，用途记录为具体回应，接收目标是居民 08，并携带 3 个可见痕迹标记。此句只确认公开表达发生，不把它扩展为群体共识。
第 40 时刻，居民 08对“发出物理信号”的尝试结算为完成，物理原因是执行所需的物理条件满足。结算只判断物理执行结果，不评价社会正当性。
第 40 时刻，居民 08实际作出了“一种可被现场感知的声音、身体或物体信号”这一物理信号，用途记录为具体回应，接收目标是居民 05，并携带 3 个可见痕迹标记。此句只确认公开表达发生，不把它扩展为群体共识。

## Independently recomputed metrics

```json
{
  "as_of_tick": 40,
  "care": {
    "confidence_boundary": "Counts only explicit care/support/provision domains or a settled candidate whose recorded operation intent names material provision to a dependent; motive and relationship are not inferred.",
    "evidence_event_ids": [],
    "settled_response_chain_count": 0,
    "transfer_event_count": 0
  },
  "coordination_response": {
    "complete_individual_chain_count": 28,
    "confidence_boundary": "Individual counts require explicit observation, candidate, selection, attempt, settlement, and world-effect ancestry; signal-linked counts additionally require an explicit signal ancestor. Shared motive or institution is not inferred.",
    "evidence_event_ids": [
      "e000000127:3022f7c6ce81d4fd",
      "e000000130:bcf1596ff7f01586",
      "e000000131:180e2f3ade122559",
      "e000000132:b38ef102d105da89",
      "e000000133:656c0dfbbcd8f8f1",
      "e000000134:ed671bf028a73207",
      "e000000137:3022cd7043cdf0a1",
      "e000000140:65602d7a882cec0d",
      "e000000141:0fb51894d13b3254",
      "e000000142:114a60d47fe78326",
      "e000000143:f5e7f0eec5ca0754",
      "e000000144:4997fba5cebe8f07",
      "e000000147:019bdc188e272e16",
      "e000000152:c18e418318515215",
      "e000000155:7f803f4c72fa7671",
      "e000000156:bbb5f57c00f5a909",
      "e000000157:a33e144bb3eb6da2",
      "e000000158:04626d412d942e9b",
      "e000000159:03117ab4162c3184",
      "e000000162:90e865add0130a08",
      "e000000167:5f5b720deddec7bd",
      "e000000170:00e0a7ce87bc4695",
      "e000000171:d72bdfbe9a9131d1",
      "e000000172:cd469478684495b1",
      "e000000173:81843ea21951676b",
      "e000000174:ebf4e1b1c734cdb6",
      "e000000177:0dba9ace573a6130",
      "e000000182:52ff35db2bbca04d",
      "e000000185:674ed90aa17f34bd",
      "e000000186:5731ff4d0e6f5416",
      "e000000187:dc13624d6de9a8e7",
      "e000000188:84d62bab91ec67c8",
      "e000000189:84f0769c1faf0c11",
      "e000000202:ab3404177368e97e",
      "e000000205:70621fdec67f3201",
      "e000000206:e23f311b1d78e6a9",
      "e000000207:2c80c1f085ba4837",
      "e000000208:a50ef5da56ede434",
      "e000000209:980b1a294c4c90c2",
      "e000000212:ff4d3eb6ecbd5892",
      "e000000217:9e3ea1337dc7d6b5",
      "e000000220:7aaa9ebf24e74452",
      "e000000221:92d4509255efea30",
      "e000000222:858f17a94007e948",
      "e000000223:e1eb338fd4a946ac",
      "e000000224:389600bb3d150278",
      "e000000227:3c7f6caeba5e52ae",
      "e000000230:cc6da4efd5c61939",
      "e000000231:0d21fd441d561790",
      "e000000232:de97a0c32b5ec9d0",
      "e000000233:65093a88a63ee4a7",
      "e000000234:6659a72a4ecd9ef6",
      "e000000237:ef825965031d78ac",
      "e000000240:a78a5933aa3f1fa2",
      "e000000241:2ea9dc99621d6c34",
      "e000000242:e0c04f50dfc3ed52",
      "e000000243:dc92e955d6f42538",
      "e000000244:57a6962727a6a00f",
      "e000000247:445878dab9d07e80",
      "e000000252:a7545bbb0e824141",
      "e000000255:ce4bac3776428d1a",
      "e000000256:d96b45b2c399dcb2",
      "e000000257:62c5aed853f912e3",
      "e000000258:4e0dc71e0259c00b",
      "e000000259:20fef16374e19561",
      "e000000266:4736422338779e56",
      "e000000269:3560ebfc95c24e0e",
      "e000000270:bb38f68f09566635",
      "e000000271:39b247c47fe1bfee",
      "e000000272:f8bdc057ecb745cf",
      "e000000273:b456e375bbb059ff",
      "e000000276:15c629cda3f19c92",
      "e000000279:b1be95475e71ed0f",
      "e000000280:f825d2ba8e0e1a20",
      "e000000281:c88333cb27be8599",
      "e000000282:62eb6f760025a42f",
      "e000000283:73c1ff0ce3732816",
      "e000000315:a01b3fcfad19bb5c",
      "e000000318:5b67a899a309a004",
      "e000000319:7b78ee28823f8512",
      "e000000320:ecb45ab334cb08e5",
      "e000000321:2430fda789fd8f70",
      "e000000322:77ffc6090d736861",
      "e000000344:979fd26c758c9058",
      "e000000347:d43acbcf165b475f",
      "e000000348:bb045258cac59b38",
      "e000000349:3e2f7d49c083ed15",
      "e000000350:2866097b33506822",
      "e000000351:850ecddfbc43c122",
      "e000000354:b022b8688b4b6cb6",
      "e000000357:cc89460044d214a4",
      "e000000358:62b542853a88f39f",
      "e000000359:373b24be0a047077",
      "e000000360:4dd53a697e439108",
      "e000000361:956d5870bebf401c",
      "e000000364:ef67ab16b9477857",
      "e000000367:bf284d22d4a2f250",
      "e000000368:646abfae2d9305b1",
      "e000000369:24057fb384308fb9",
      "e000000370:b679430a9b0cc066",
      "e000000371:ce9e5d4ad71cafe7",
      "e000000374:6fe04b555524e1d1",
      "e000000377:251515b1b4a9f799",
      "e000000378:fc8ad792cba48243",
      "e000000379:d42505c05bac580e",
      "e000000380:30e20e05070e033a",
      "e000000381:d5e40088364664eb"
    ],
    "multi_actor_signal_count": 0,
    "repeated_multi_actor_operation_group_count": 3,
    "responding_actor_count": 0,
    "signal_linked_chain_count": 6
  },
  "event_count": 382,
  "locations": {
    "alive_population": {
      "field": 0,
      "mine": 5,
      "outpost": 0,
      "river": 0,
      "settlement": 3
    },
    "all_recorded_population": {
      "field": 0,
      "mine": 5,
      "outpost": 0,
      "river": 0,
      "settlement": 3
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
    "count": 4,
    "evidence_event_ids": [
      "e000000144:4997fba5cebe8f07",
      "e000000209:980b1a294c4c90c2",
      "e000000244:57a6962727a6a00f",
      "e000000283:73c1ff0ce3732816"
    ],
    "routes": {
      "settlement->mine": 4
    }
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
    "event_input_hash_after": "30952751b5579839ed6afaefa47598f8bf081a89c4932c523dc53ecef5955bc6",
    "event_input_hash_before": "30952751b5579839ed6afaefa47598f8bf081a89c4932c523dc53ecef5955bc6",
    "state_input_hash_after": "b2efdf52186302d0bd536df4ed86a3d074bc0d148deebdbc64373b8110bda2fd",
    "state_input_hash_before": "b2efdf52186302d0bd536df4ed86a3d074bc0d148deebdbc64373b8110bda2fd",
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
    "compared_projection_hash": "104daf5410d94253d7d4c4d7ba201e244f164b2861cbacd41b5957e9287572e3",
    "matches": true,
    "mismatch_count": 0,
    "mismatches": [],
    "state_projection_hash": "104daf5410d94253d7d4c4d7ba201e244f164b2861cbacd41b5957e9287572e3"
  }
}
```

## Evidence boundary

The ledger, snapshots, checkpoint, metrics and evidence in this directory belong to this variant itself. Parent checks and their PASS/FAIL/INCONCLUSIVE verdict remain in `../../report.md` and `../../evidence.json`; they are not copied from the primary run into this control report.
