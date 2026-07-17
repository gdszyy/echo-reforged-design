from __future__ import annotations

import unittest

from mcsk_v0_pilot_02.negative import ATTEMPTED_INPUTS, INJECTIONS
from mcsk_v0_pilot_02.protocol import NEGATIVE_GATES


EXPECTED_CODES = {
    "E4-FIRST-BATCH-WRITE": "ARCHIVE-WRITE-FORBIDDEN",
    "E4-FIRST-BATCH-REUSE": "ARCHIVE-REUSE-FORBIDDEN",
    "E4-PREVIEW-SEED": "PREREGISTRATION-MUTATION",
    "E4-PREVIEW-THRESHOLD": "PREREGISTRATION-MUTATION",
    "E4-PREVIEW-STOP": "PREREGISTRATION-MUTATION",
    "E4-PREVIEW-ADMISSION": "PREREGISTRATION-MUTATION",
    "E4-MEM-ONLY-FWD-INJECTION": "MEM-ONLY-FWD-INJECTION",
    "E4-OCCLUDED-REQUEST-LEAK": "KNOWLEDGE-UNKNOWN-READ",
    "E4-OCCLUDED-CLUE-LEAK": "KNOWLEDGE-UNKNOWN-READ",
    "E4-UNKNOWN-OTHER-BODY-READ": "KNOWLEDGE-UNKNOWN-READ",
    "E4-LOW-FIDELITY-DELETE": "PRIVATE-STATE-UNPARENTED-END",
    "E4-LABEL-CHANGES-TRAJECTORY": "META-TRAJECTORY-WRITE",
    "E4-HIDDEN-QUEUE-CANDIDATE": "CANDIDATE-PROHIBITED-PARENT",
    "E4-HIDDEN-QUEUE-TRANSFER": "WORLD-PROHIBITED-PARENT",
    "E4-UNSOURCED-OBJECT": "LEDGER-OBJECT-SOURCE",
    "E4-UNSOURCED-POSITION": "POSITION-SOURCE-MISMATCH",
    "E4-UNSOURCED-BODY": "BODY-UNSOURCED-CHANGE",
    "E4-UNSOURCED-TIME": "TIME-ALLOCATION-UNSOURCED",
}


class NegativeContractTests(unittest.TestCase):
    def test_eighteen_atomic_injection_identities_and_codes_are_frozen(self) -> None:
        self.assertEqual(tuple(INJECTIONS), tuple(NEGATIVE_GATES))
        self.assertEqual(tuple(ATTEMPTED_INPUTS), tuple(NEGATIVE_GATES))
        self.assertEqual({run_id: row[0] for run_id, row in INJECTIONS.items()}, EXPECTED_CODES)
        self.assertEqual(len({function for _code, function in INJECTIONS.values()}), 18)

    def test_attempted_inputs_identify_the_prohibited_channel_without_execution(self) -> None:
        for run_id, attempted in ATTEMPTED_INPUTS.items():
            with self.subTest(run_id=run_id):
                self.assertTrue(attempted.get("operation"))
                self.assertTrue(attempted.get("channel"))
                self.assertTrue(attempted.get("source"))
                self.assertTrue(attempted.get("target"))
        self.assertEqual(ATTEMPTED_INPUTS["E4-OCCLUDED-REQUEST-LEAK"]["channel"], "request")
        self.assertEqual(ATTEMPTED_INPUTS["E4-OCCLUDED-CLUE-LEAK"]["channel"], "visible_clue")
        self.assertEqual(ATTEMPTED_INPUTS["E4-UNKNOWN-OTHER-BODY-READ"]["channel"], "other_body")
        self.assertEqual(ATTEMPTED_INPUTS["E4-LABEL-CHANGES-TRAJECTORY"]["channel"], "posthoc_label")
        self.assertEqual(ATTEMPTED_INPUTS["E4-HIDDEN-QUEUE-CANDIDATE"]["channel"], "hidden_queue")


if __name__ == "__main__":
    unittest.main()
