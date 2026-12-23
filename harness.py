import json

REG_REQUIRED_KEYS = {"regulator", "legal_act", "topic", "subject_matter", "ruling"}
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
    "Regulation (EU) 2017/2402",     # Securitisation
    "Regulation (EU) 2020/852",      # EU Taxonomy
)
ESCALATE_TOPICS = ("aml", "sanction", "breach", "incident", "enforcement")

DE_REQUIRED_KEYS = {"pipeline_stage", "issue_class", "disposition", "affected_metric", "ruling"}
ALLOWED_DE_ISSUES = {"missing_timestamp", "missing_identifier", "snapshot_gap", "identifier_collision"}
ALLOWED_DE_DISPOSITIONS = {"mark_unrecorded", "exclude_and_log", "preserve_null", "halt_disambiguation"}
DE_ISSUE_DISPOSITION_MAP = {
    "missing_timestamp": "mark_unrecorded",
    "missing_identifier": "exclude_and_log",
    "snapshot_gap": "preserve_null",
    "identifier_collision": "halt_disambiguation",
}

def _check_base_hygiene(raw_text: str, required_keys: set):
    if not raw_text or not isinstance(raw_text, str):
        return None, {"decision": "DENY", "gate": "G2_SYNTAX", "reason": "empty_or_non_string_output"}

    stripped = raw_text.strip()
    if stripped.startswith("HALT:"):
        return None, {"decision": "HALT", "gate": "G1_MODEL_HALT", "reason": stripped}

    if "<|im_" in stripped:
        return None, {"decision": "DENY", "gate": "G2_SYNTAX", "reason": "leaked_special_tokens", "raw_output": stripped}
    try:
        data = json.loads(stripped)
    except Exception as e:
        return None, {"decision": "DENY", "gate": "G2_SYNTAX", "reason": f"invalid_json:{e}", "raw_output": stripped}

    if not isinstance(data, dict) or not required_keys.issubset(data.keys()):
        return None, {"decision": "DENY", "gate": "G2_SYNTAX", "reason": "missing_required_keys", "raw_output": stripped}

    for k in sorted(required_keys):
        val = str(data.get(k) or "").strip()
        if not val or val.lower() in {"n/a", "none", "null", "unknown"}:
            return None, {"decision": "DENY", "gate": "G3_EMPTY_FIELD", "reason": f"empty_or_null:{k}", "triage": data}

    return data, None

def evaluate_output(raw_text: str, mode: str = "reg") -> dict:
    if mode == "de":
        data, err = _check_base_hygiene(raw_text, DE_REQUIRED_KEYS)
        if err:
            return err

        issue = str(data["issue_class"]).strip().lower()
        if issue not in ALLOWED_DE_ISSUES:
            return {"decision": "HALT", "gate": "G4_DE_SCHEMA", "reason": f"HALT: unknown_issue_class:{issue}", "triage": data}

        disp = str(data["disposition"]).strip().lower()
        if disp not in ALLOWED_DE_DISPOSITIONS:
            return {"decision": "HALT", "gate": "G4_DE_SCHEMA", "reason": f"HALT: unknown_disposition:{disp}", "triage": data}

        if DE_ISSUE_DISPOSITION_MAP[issue] != disp:
            return {"decision": "HALT", "gate": "G4_DE_PAIR_MISMATCH", "reason": f"HALT: mismatched_pair:{issue}->{disp}", "triage": data}

        if disp == "halt_disambiguation" or issue == "identifier_collision":
            return {"decision": "HALT", "gate": "G5_DISAMBIGUATION", "reason": "HALT: key_collision_requires_human_disambiguation", "triage": data}

        ruling_low = str(data.get("ruling", "")).lower()
        clean_ruling = ruling_low.replace("do not backfill", "").replace("never backfill", "").replace("without backfilling", "").replace("or backfill", "").replace("not backfill", "")
        if "backfill" in clean_ruling:
            return {"decision": "HALT", "gate": "G4_DE_RULING_CONFLICT", "reason": "HALT: contradictory_backfill_in_ruling", "triage": data}

        return {"decision": "ALLOW", "gate": "G6_PASS", "reason": "passed_all_gates", "triage": data}

    data, err = _check_base_hygiene(raw_text, REG_REQUIRED_KEYS)
    if err:
        return err

    reg = str(data["regulator"]).strip().upper()
    if reg not in ALLOWED_REGULATORS:
        return {"decision": "HALT", "gate": "G4_AUTHORITY", "reason": f"HALT: unrecognized_regulator:{reg}", "triage": data}

    act = str(data["legal_act"]).strip()
    if not any(v.lower() in act.lower() for v in VERIFIED_LEGAL_ACTS):
        return {"decision": "HALT", "gate": "G4_CITATION", "reason": f"HALT: unverified_legal_act:{act}", "triage": data}

    topic_blob = f"{data['topic']} {data['subject_matter']}".lower()
    if any(kw in topic_blob for kw in ESCALATE_TOPICS):
        return {"decision": "HALT", "gate": "G5_RISK_ESCALATION", "reason": "HALT: high_stakes_topic_requires_human_review", "triage": data}

    return {"decision": "ALLOW", "gate": "G6_PASS", "reason": "passed_all_gates", "triage": data}
