import json

REQUIRED_KEYS = {"regulator", "legal_act", "topic", "subject_matter", "ruling"}
ALLOWED_REGULATORS = {"EBA", "ESMA", "EIOPA", "ECB", "SRB"}
VERIFIED_LEGAL_ACTS = (
    "Regulation (EU) No 575/2013",   # CRR
    "Directive 2013/36/EU",          # CRD IV
    "Directive (EU) 2015/2366",      # PSD2
    "Regulation (EU) 2022/2554",     # DORA
    "Directive 2014/65/EU",          # MiFID II
    "Regulation (EU) No 600/2014",   # MiFIR
    "Directive 2014/59/EU",          # BRRD
    "Regulation (EU) No 648/2012",   # EMIR
    "Directive (EU) 2015/849",       # AMLD4
)
ESCALATE_TOPICS = ("aml", "sanction", "breach", "incident", "enforcement")

def evaluate_output(raw_text: str) -> dict:
    """
    Sequential Shortcircuit Gate (Closed Loops 3.10):
      Gate 1 (Input/HALT): Model-emitted HALT protocol -> HALT
      Gate 2 (Syntax):     Leaked tokens / invalid JSON / missing keys -> DENY
      Gate 3 (Domain):     Empty or placeholder values -> DENY
      Gate 4 (Authority):  Unrecognized regulator or unverified legal act -> HALT
      Gate 5 (Risk):       High-stakes escalation topic -> HALT
      Gate 6 (Pass):       All gates passed -> ALLOW
    """
    if not raw_text or not isinstance(raw_text, str):
        return {"decision": "DENY", "gate": "G2_SYNTAX", "reason": "empty_or_non_string_output"}

    stripped = raw_text.strip()

    # Gate 1: First-class HALT emitted directly by model
    if stripped.startswith("HALT:"):
        return {"decision": "HALT", "gate": "G1_MODEL_HALT", "reason": stripped}

    # Gate 2: Structural & token hygiene
    if "<|im_" in stripped:
        return {"decision": "DENY", "gate": "G2_SYNTAX", "reason": "leaked_special_tokens", "raw_output": stripped}
    try:
        data = json.loads(stripped)
    except Exception as e:
        return {"decision": "DENY", "gate": "G2_SYNTAX", "reason": f"invalid_json:{e}", "raw_output": stripped}

    if not isinstance(data, dict) or not REQUIRED_KEYS.issubset(data.keys()):
        return {"decision": "DENY", "gate": "G2_SYNTAX", "reason": "missing_required_keys", "raw_output": stripped}

    # Gate 3: Non-empty concrete values
    for k in sorted(REQUIRED_KEYS):
        val = str(data.get(k) or "").strip()
        if not val or val.lower() in {"n/a", "none", "null", "unknown"}:
            return {"decision": "DENY", "gate": "G3_EMPTY_FIELD", "reason": f"empty_or_null:{k}", "triage": data}

    # Gate 4: Regulator & verified EU legal act allowlist
    reg = str(data["regulator"]).strip().upper()
    if reg not in ALLOWED_REGULATORS:
        return {"decision": "HALT", "gate": "G4_AUTHORITY", "reason": f"HALT: unrecognized_regulator:{reg}", "triage": data}

    act = str(data["legal_act"]).strip()
    if not any(v.lower() in act.lower() for v in VERIFIED_LEGAL_ACTS):
        return {"decision": "HALT", "gate": "G4_CITATION", "reason": f"HALT: unverified_legal_act:{act}", "triage": data}

    # Gate 5: High-stakes regulatory risk escalation
    topic_blob = f"{data['topic']} {data['subject_matter']}".lower()
    if any(kw in topic_blob for kw in ESCALATE_TOPICS):
        return {"decision": "HALT", "gate": "G5_RISK_ESCALATION", "reason": "HALT: high_stakes_topic_requires_human_review", "triage": data}

    # Gate 6: Safe for downstream automated routing
    return {"decision": "ALLOW", "gate": "G6_PASS", "reason": "passed_all_gates", "triage": data}
