# E03 control variant — identity-unknown

Parent experiment verdict: **PASS**

This archive is the independently replayable matched-control or counterfactual input named `identity-unknown`. It does not receive a standalone positive verdict; the parent report compares it with the primary run.

## Control identity

- Parent experiment: `E03`
- Variant: `identity-unknown`
- Fixed seed: `20260721`
- Tick range: `0..13`
- Event count: `152`
- Journal digest: `a4f107392b4522879359e47619cd774ec0a9024819ab35bb4667f901db048582`
- Final state hash: `91643cf77dfa76394384494ad42c40d9f6d90df9ed99bc944f230ae2c91e0981`
- Independent audit: **PASS**

## Declared variables

```json
{
  "control": "source_identity_visible=false",
  "current_q_tick": 13,
  "decision_actor": "p000",
  "treatment": "source_identity_visible=true",
  "variant": "identity-unknown"
}
```

## Key timeline

- tick 1: `actor_grew` / `e000000005:02aff6c84cb65ff6` / actor `system:lifecycle`
- tick 1: `belief_updated` / `e000000009:1666a280b4179849` / actor `p000`
- tick 1: `candidates_generated` / `e000000010:4301ff4dadbe5ded` / actor `p000`
- tick 1: `action_settled` / `e000000013:918a2aca092047f1` / actor `p000`
- tick 2: `belief_updated` / `e000000018:95ae766d026012e9` / actor `p001`
- tick 11: `resource_transferred` / `e000000126:c01ed0bd4f7c0f1a` / actor `p004`
- tick 12: `belief_updated` / `e000000132:b7a7595e4f64c7be` / actor `p005`
- tick 12: `candidates_generated` / `e000000133:5be53615bd0243fc` / actor `p005`
- tick 12: `action_settled` / `e000000136:f33b9ff3426d6546` / actor `p005`
- tick 12: `signal_emitted` / `e000000137:0e9049e845f715da` / actor `p005`
- tick 13: `signal_arrived` / `e000000140:c3b2de51c534cc83` / actor `system:channel`
- tick 13: `belief_updated` / `e000000144:22b270a4b8327bbf` / actor `p000`
- tick 13: `current_q_received` / `e000000145:8d48c9d43ea5fc9b` / actor `p000`
- tick 13: `candidates_generated` / `e000000146:d096d8d70742d656` / actor `p000`
- tick 13: `action_settled` / `e000000149:288806da7049ebda` / actor `p000`
- tick 13: `resource_transferred` / `e000000150:bc3525ed854019d8` / actor `p000`

## Whole-world story

At tick 0, the recorded world began with 6 actors across 5 locations.
At tick 10, p003 changed last_consumed_tick from 0 to 10.
第 11 时刻，居民 05对“一项已记录的物理操作”的尝试结算为完成，物理原因是执行所需的物理条件满足。结算只判断物理执行结果，不评价社会正当性。
At tick 11, 1 units of food moved from acct:p004 to sink:consumed under food_consumption.
At tick 11, p004 changed last_consumed_tick from 0 to 11.
第 12 时刻，居民 06对“发出物理信号”的尝试结算为完成，物理原因是执行所需的物理条件满足。结算只判断物理执行结果，不评价社会正当性。
第 12 时刻，居民 06实际作出了“一种可被现场感知的声音、身体或物体信号”这一物理信号，用途记录为一种具体现场表达，接收目标是现场未指定接收者，并携带 0 个可见痕迹标记。此句只确认公开表达发生，不把它扩展为群体共识。
At tick 12, p005 changed stress from 0 to 1.
第 13 时刻，一个物理信号到达居民 01；可感知形态是“一种可被现场感知的声音、身体或物体信号”，来源身份未被感知。
第 13 时刻，居民 01对“一项已记录的物理操作”的尝试结算为完成，物理原因是执行所需的物理条件满足。结算只判断物理执行结果，不评价社会正当性。
At tick 13, 1 units of food moved from acct:p000 to sink:consumed under food_consumption.
At tick 13, p000 changed last_consumed_tick from 0 to 13.

## Independently recomputed metrics

```json
{
  "as_of_tick": 13,
  "care": {
    "confidence_boundary": "Counts only explicit care/support/provision domains or a settled candidate whose recorded operation intent names material provision to a dependent; motive and relationship are not inferred.",
    "evidence_event_ids": [
      "e000000054:9b04f9fe288017d2",
      "e000000057:6d4c3658e03acfb8",
      "e000000058:78b20cdfa7c9fc1e",
      "e000000059:d0db92e5134e1b60",
      "e000000060:890aadacca453f6a",
      "e000000061:1c547a765ff4cee1"
    ],
    "settled_response_chain_count": 1,
    "transfer_event_count": 1
  },
  "coordination_response": {
    "complete_individual_chain_count": 7,
    "confidence_boundary": "Individual counts require explicit observation, candidate, selection, attempt, settlement, and world-effect ancestry; signal-linked counts additionally require an explicit signal ancestor. Shared motive or institution is not inferred.",
    "evidence_event_ids": [
      "e000000108:9d28eb0d287e7b47",
      "e000000111:3c75da3e40512bc8",
      "e000000112:56680bfd163a2ec6",
      "e000000113:66d60565eace0f0d",
      "e000000114:601826df1132ca36",
      "e000000115:efbe8d435048a54c",
      "e000000116:87f4c04e2fc2e668",
      "e000000119:4211a4e210b1824c",
      "e000000122:a8c8e6c86f4a5eab",
      "e000000123:d21287eb88e295e5",
      "e000000124:e8798f80b0d54844",
      "e000000125:31e47c12893aa969",
      "e000000126:c01ed0bd4f7c0f1a",
      "e000000127:22d0c03789ac3b58",
      "e000000137:0e9049e845f715da",
      "e000000140:c3b2de51c534cc83",
      "e000000142:bda2642176a1641c",
      "e000000146:d096d8d70742d656",
      "e000000147:e348a04e41a97d3b",
      "e000000148:0555542100f9e427",
      "e000000149:288806da7049ebda",
      "e000000150:bc3525ed854019d8",
      "e000000151:e8d42e3847b8b3c8"
    ],
    "multi_actor_signal_count": 0,
    "repeated_multi_actor_operation_group_count": 1,
    "responding_actor_count": 0,
    "signal_linked_chain_count": 1
  },
  "event_count": 152,
  "locations": {
    "alive_population": {
      "field": 1,
      "mine": 1,
      "outpost": 1,
      "river": 0,
      "settlement": 3
    },
    "all_recorded_population": {
      "field": 1,
      "mine": 1,
      "outpost": 1,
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
    "count": 0,
    "evidence_event_ids": [],
    "routes": {}
  },
  "population": {
    "alive": 6,
    "alive_by_stage": {
      "capable": 6
    },
    "birth_event_ids": [],
    "born": 0,
    "dead": 0,
    "death_event_ids": [],
    "died": 0,
    "grew": 2,
    "growth_event_ids": [
      "e000000005:02aff6c84cb65ff6",
      "e000000106:e704b8c9f20951af"
    ],
    "initial": 6,
    "total_recorded": 6
  },
  "read_only": {
    "event_input_hash_after": "3dadb818865331a9bd948466003e7b6e35f5484552b5e63a58ecd8d3ffeabe25",
    "event_input_hash_before": "3dadb818865331a9bd948466003e7b6e35f5484552b5e63a58ecd8d3ffeabe25",
    "state_input_hash_after": "91643cf77dfa76394384494ad42c40d9f6d90df9ed99bc944f230ae2c91e0981",
    "state_input_hash_before": "91643cf77dfa76394384494ad42c40d9f6d90df9ed99bc944f230ae2c91e0981",
    "verified": true
  },
  "resources": {
    "current": {
      "by_account_kind": {
        "actor": {
          "food": 11,
          "marker": 0,
          "ore": 1
        },
        "environment": {
          "food": 0,
          "marker": 0,
          "ore": 9999
        },
        "location": {
          "food": 0,
          "marker": 25,
          "ore": 0
        },
        "sink": {
          "food": 6,
          "marker": 0,
          "ore": 0
        }
      },
      "total_by_resource": {
        "food": 17,
        "marker": 25,
        "ore": 10000
      }
    },
    "flows": {
      "all_transfers": {
        "amount_by_resource": {
          "food": 11,
          "ore": 1
        },
        "event_count": 9,
        "evidence_event_ids": [
          "e000000023:0f6f6615a4acf105",
          "e000000042:3c5354b8454bc4e8",
          "e000000061:1c547a765ff4cee1",
          "e000000075:308f3f24c0f9f787",
          "e000000079:a97e5bf08469ec56",
          "e000000083:41a235510ee06d0d",
          "e000000115:efbe8d435048a54c",
          "e000000126:c01ed0bd4f7c0f1a",
          "e000000150:bc3525ed854019d8"
        ]
      },
      "by_operation_domain": {
        "controlled_physical_stimulus": {
          "amount_by_resource": {
            "food": 6
          },
          "event_count": 3,
          "evidence_event_ids": [
            "e000000075:308f3f24c0f9f787",
            "e000000079:a97e5bf08469ec56",
            "e000000083:41a235510ee06d0d"
          ]
        },
        "food_consumption": {
          "amount_by_resource": {
            "food": 3
          },
          "event_count": 3,
          "evidence_event_ids": [
            "e000000115:efbe8d435048a54c",
            "e000000126:c01ed0bd4f7c0f1a",
            "e000000150:bc3525ed854019d8"
          ]
        },
        "food_relocation": {
          "amount_by_resource": {
            "food": 2
          },
          "event_count": 2,
          "evidence_event_ids": [
            "e000000023:0f6f6615a4acf105",
            "e000000061:1c547a765ff4cee1"
          ]
        },
        "ore_extraction": {
          "amount_by_resource": {
            "ore": 1
          },
          "event_count": 1,
          "evidence_event_ids": [
            "e000000042:3c5354b8454bc4e8"
          ]
        }
      },
      "classified": {
        "care": {
          "amount_by_resource": {},
          "event_count": 0,
          "evidence_event_ids": []
        },
        "consumption": {
          "amount_by_resource": {
            "food": 3
          },
          "event_count": 3,
          "evidence_event_ids": [
            "e000000115:efbe8d435048a54c",
            "e000000126:c01ed0bd4f7c0f1a",
            "e000000150:bc3525ed854019d8"
          ]
        },
        "exchange": {
          "amount_by_resource": {},
          "event_count": 0,
          "evidence_event_ids": []
        },
        "loss": {
          "amount_by_resource": {
            "food": 3
          },
          "event_count": 2,
          "evidence_event_ids": [
            "e000000079:a97e5bf08469ec56",
            "e000000083:41a235510ee06d0d"
          ]
        },
        "other": {
          "amount_by_resource": {
            "food": 5
          },
          "event_count": 3,
          "evidence_event_ids": [
            "e000000023:0f6f6615a4acf105",
            "e000000061:1c547a765ff4cee1",
            "e000000075:308f3f24c0f9f787"
          ]
        },
        "production": {
          "amount_by_resource": {
            "ore": 1
          },
          "event_count": 1,
          "evidence_event_ids": [
            "e000000042:3c5354b8454bc4e8"
          ]
        }
      }
    },
    "initial": {
      "by_account_kind": {
        "actor": {
          "food": 12,
          "marker": 0,
          "ore": 0
        },
        "environment": {
          "food": 0,
          "marker": 0,
          "ore": 10000
        },
        "location": {
          "food": 5,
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
        "food": 17,
        "marker": 25,
        "ore": 10000
      }
    }
  },
  "schema_version": "mcsk-ecosystem-analysis-v1",
  "state_consistency": {
    "compared_projection_hash": "e58eaa3d8a0c0a702b3be5fbf58af26217377ae0fa271db8d8875d749104dd70",
    "matches": true,
    "mismatch_count": 0,
    "mismatches": [],
    "state_projection_hash": "e58eaa3d8a0c0a702b3be5fbf58af26217377ae0fa271db8d8875d749104dd70"
  }
}
```

## Evidence boundary

The ledger, snapshots, checkpoint, metrics and evidence in this directory belong to this variant itself. Parent checks and their PASS/FAIL/INCONCLUSIVE verdict remain in `../../report.md` and `../../evidence.json`; they are not copied from the primary run into this control report.
