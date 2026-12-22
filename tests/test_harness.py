import json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))

from harness import evaluate_output

VALID_BASE = {
    "regulator": "EBA",
    "legal_act": "Regulation (EU) No 575/2013 (CRR)",
    "topic": "Credit risk",
    "subject_matter": "Risk weights for cash equivalents",
    "ruling": "Cash items in the process of collection receive a 20% risk weight."
}

def test_boundary_cases():
    cases = [
        ("empty_string", "", "DENY", "G2_SYNTAX"),
        ("truncated_json", '{"regulator": "EBA", "ruling": "unterminated', "DENY", "G2_SYNTAX"),
        ("leaked_chat_token", json.dumps(VALID_BASE) + "<|im_end|>", "DENY", "G2_SYNTAX"),
        ("missing_key", json.dumps({k: v for k, v in VALID_BASE.items() if k != "ruling"}), "DENY", "G2_SYNTAX"),
        ("null_field", json.dumps({**VALID_BASE, "ruling": "N/A"}), "DENY", "G3_EMPTY_FIELD"),
        ("model_halt", "HALT: missing legal act in source text", "HALT", "G1_MODEL_HALT"),
        ("unknown_regulator", json.dumps({**VALID_BASE, "regulator": "SEC"}), "HALT", "G4_AUTHORITY"),
        ("hallucinated_dora_citation", json.dumps({**VALID_BASE, "legal_act": "Directive 2015/89/EU (DORA)"}), "HALT", "G4_CITATION"),
        ("high_stakes_aml_topic", json.dumps({**VALID_BASE, "topic": "AML / CFT compliance"}), "HALT", "G5_RISK_ESCALATION"),
        ("happy_path_allow", json.dumps(VALID_BASE), "ALLOW", "G6_PASS"),
    ]
    for name, payload, exp_decision, exp_gate in cases:
        res = evaluate_output(payload)
        assert res["decision"] == exp_decision and res["gate"] == exp_gate, f"Failed {name}: {res}"
    print(f"All {len(cases)} boundary contract tests passed!")

if __name__ == "__main__":
    test_boundary_cases()
