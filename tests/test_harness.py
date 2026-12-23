import json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))

from harness import evaluate_output

REG_VALID = {
    "regulator": "EBA",
    "legal_act": "Regulation (EU) No 575/2013 (CRR)",
    "topic": "Credit risk",
    "subject_matter": "Risk weights for cash equivalents",
    "ruling": "Cash items in the process of collection receive a 20% risk weight."
}

DE_VALID = {
    "pipeline_stage": "load",
    "issue_class": "missing_timestamp",
    "disposition": "mark_unrecorded",
    "affected_metric": "15 rows / 0.36% (2025Q4)",
    "ruling": "Keep downloaded_at labeled as 'unrecorded'."
}

def test_boundary_cases():
    cases = [
        ("reg_empty", "", "reg", "DENY", "G2_SYNTAX"),
        ("reg_truncated", '{"regulator": "EBA", "ruling": "unterminated', "reg", "DENY", "G2_SYNTAX"),
        ("reg_leaked_token", json.dumps(REG_VALID) + "<|im_end|>", "reg", "DENY", "G2_SYNTAX"),
        ("reg_missing_key", json.dumps({k: v for k, v in REG_VALID.items() if k != "ruling"}), "reg", "DENY", "G2_SYNTAX"),
        ("reg_null_field", json.dumps({**REG_VALID, "ruling": "N/A"}), "reg", "DENY", "G3_EMPTY_FIELD"),
        ("reg_model_halt", "HALT: missing legal act in source text", "reg", "HALT", "G1_MODEL_HALT"),
        ("reg_unknown_reg", json.dumps({**REG_VALID, "regulator": "SEC"}), "reg", "HALT", "G4_AUTHORITY"),
        ("reg_bad_dora", json.dumps({**REG_VALID, "legal_act": "Directive 2015/89/EU (DORA)"}), "reg", "HALT", "G4_CITATION"),
        ("reg_aml_topic", json.dumps({**REG_VALID, "topic": "AML / CFT compliance"}), "reg", "HALT", "G5_RISK_ESCALATION"),
        ("reg_allow", json.dumps(REG_VALID), "reg", "ALLOW", "G6_PASS"),
        ("de_allow_unrecorded", json.dumps(DE_VALID), "de", "ALLOW", "G6_PASS"),
        ("de_allow_exclude_isin", json.dumps({**DE_VALID, "issue_class": "missing_identifier", "disposition": "exclude_and_log"}), "de", "ALLOW", "G6_PASS"),
        ("de_halt_collision", json.dumps({**DE_VALID, "issue_class": "identifier_collision", "disposition": "halt_disambiguation"}), "de", "HALT", "G5_DISAMBIGUATION"),
        ("de_halt_bad_disp", json.dumps({**DE_VALID, "disposition": "guess_value"}), "de", "HALT", "G4_DE_SCHEMA"),
        ("de_deny_empty", json.dumps({**DE_VALID, "ruling": ""}), "de", "DENY", "G3_EMPTY_FIELD"),
        ("de_halt_affirmative_backfill", json.dumps({**DE_VALID, "ruling": "Keep backfill estimated row count."}), "de", "HALT", "G4_DE_RULING_CONFLICT"),
        ("de_halt_pair_mismatch", json.dumps({**DE_VALID, "issue_class": "missing_timestamp", "disposition": "exclude_and_log"}), "de", "HALT", "G4_DE_PAIR_MISMATCH"),
    ]
    for name, payload, mode, exp_decision, exp_gate in cases:
        res = evaluate_output(payload, mode=mode)
        assert res["decision"] == exp_decision and res["gate"] == exp_gate, f"Failed {name}: {res}"
    print(f"All {len(cases)} boundary contract tests passed!")

if __name__ == "__main__":
    test_boundary_cases()
