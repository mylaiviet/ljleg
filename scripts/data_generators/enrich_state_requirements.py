#!/usr/bin/env python3
"""
Enrich the CME state requirement dataset with synthetic reporting metadata.

This utility reads `seed_data/state_requirements/cme_requirements.json`, applies
deterministic heuristics to add additional compliance fields (reporting,
audits, carry-over rules, etc.), and writes both an updated base file and a
derived detail artifact for analytics-heavy tests.

All generated values remain synthetic and should only be used for automated
testing or local development scenarios.
"""

from __future__ import annotations

import argparse
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, Iterable, List, Tuple


REPO_ROOT = Path(__file__).resolve().parents[2]
STATE_DIR = REPO_ROOT / "seed_data" / "state_requirements"
BASE_PATH = STATE_DIR / "cme_requirements.json"
DETAIL_PATH = STATE_DIR / "cme_requirement_details.json"


def _slugify(value: str) -> str:
    slug = "".join(ch.lower() if ch.isalnum() else "_" for ch in value)
    while "__" in slug:
        slug = slug.replace("__", "_")
    return slug.strip("_")


def _hash_int(key: str, salt: str, modulo: int) -> int:
    digest = hashlib.sha1(f"{key}:{salt}".encode("utf-8")).hexdigest()
    return int(digest[:8], 16) % modulo


def _deterministic_choice(key: str, salt: str, options: Iterable[Any]) -> Any:
    sequence = list(options)
    if not sequence:
        raise ValueError("Options must not be empty.")
    index = _hash_int(key, salt, len(sequence))
    return sequence[index]


def _split_license_types(raw: str) -> List[str]:
    if not raw:
        return []
    return [part.strip() for part in raw.replace("&", "/").split("/") if part.strip()]


def _has_category(record: Dict[str, Any], keywords: Iterable[str]) -> bool:
    categories = record.get("categories", {})
    lowered = {name.lower(): name for name in categories}
    for keyword in keywords:
        if keyword.lower() in lowered:
            return True
        for name in lowered:
            if keyword.lower() in name:
                return True
    return False


def _build_reporting(state_code: str, record: Dict[str, Any]) -> Dict[str, Any]:
    cycle_years = int(record.get("renewal_cycle_years") or 2)
    submission_method = _deterministic_choice(
        state_code,
        "submission",
        ("online_portal", "email_upload", "postal_mail"),
    )
    if cycle_years <= 1:
        deadlines = ("license_anniversary", "birth_month", "fiscal_year_end")
    elif cycle_years == 2:
        deadlines = ("biennial_birth_month", "renewal_anniversary", "biennial_end_of_month")
    else:
        deadlines = ("renewal_anniversary", "staggered_batch", "fiscal_year_end")
    reporting_deadline = _deterministic_choice(state_code, "deadline", deadlines)

    has_opioid = _has_category(record, ("opioid", "pain"))
    total_hours = int(record.get("total_cme_hours_required") or 40)
    if has_opioid:
        audit_frequency = "high"
    elif total_hours >= 60:
        audit_frequency = "medium"
    else:
        audit_frequency = _deterministic_choice(state_code, "audit", ("low", "medium"))

    documentation_retention = max(4, min(10, cycle_years * 2 + _hash_int(state_code, "retain", 3)))
    attestation_method = _deterministic_choice(
        state_code,
        "attestation",
        ("online_attestation", "signed_affidavit", "board_portal_attestation"),
    )
    contact_email = f"compliance@{state_code.lower()}-board.example.test"

    return {
        "submission_method": submission_method,
        "reporting_deadline": reporting_deadline,
        "reporting_portal_url": f"https://{state_code.lower()}-cme.example.test/{submission_method.replace('_', '-')}",
        "audit_frequency": audit_frequency,
        "documentation_retention_years": documentation_retention,
        "self_reporting_required": bool(_hash_int(state_code, "self_report", 2)),
        "attestation_method": attestation_method,
        "contact_email": contact_email,
    }


def _build_carry_over(state_code: str, record: Dict[str, Any]) -> Dict[str, Any]:
    total_hours = int(record.get("total_cme_hours_required") or 40)
    cycle_years = int(record.get("renewal_cycle_years") or 2)
    allowed = cycle_years > 1 and bool(_hash_int(state_code, "carry", 2))
    max_hours = 0
    if allowed:
        base = max(4, total_hours // 4)
        max_hours = min(24, base + _hash_int(state_code, "carry_hours", 5))

    restrictions = (
        "Only AMA PRA Category 1 credits may be carried over."
        if allowed and total_hours >= 40
        else "Carry-over limited to general CME categories."
    )

    return {
        "allowed": allowed,
        "max_hours": max_hours,
        "window": f"{cycle_years}-year cycle" if cycle_years else "biennial cycle",
        "restrictions": restrictions,
    }


def _build_first_time_requirements(state_code: str, record: Dict[str, Any]) -> Dict[str, Any]:
    additional_options = (0, 10, 15, 20)
    additional_hours = additional_options[_hash_int(state_code, "first_time_hours", len(additional_options))]
    if additional_hours == 0:
        notes = "First-time renewal follows standard CME totals."
    else:
        notes = f"First-time renewal requires {additional_hours} additional general CME hours."
    notes += " Include an attestation of completion with renewal submission."
    return {
        "additional_hours_required": additional_hours,
        "notes": notes,
    }


def _build_category_matrix(
    record: Dict[str, Any],
    license_types: List[str],
    state_code: str,
) -> List[Dict[str, Any]]:
    matrix: List[Dict[str, Any]] = []
    categories = record.get("categories", {})
    if not categories:
        return matrix

    for name, payload in categories.items():
        payload = dict(payload)
        slug = payload.get("slug") or _slugify(name)
        payload["slug"] = slug
        payload.setdefault("mandatory", True)
        payload.setdefault("hours_required", payload.get("hours_required", 0))
        payload.setdefault("description", payload.get("description") or "")

        compliance_tip = (
            "Log credits within 30 days of completion."
            if payload["mandatory"]
            else "Track these hours to support specialty board attestations."
        )
        if "tele" in name.lower():
            compliance_tip = "Document telehealth training focus areas for audits."
        elif "ethic" in name.lower():
            compliance_tip = "Retain course syllabus highlighting ethics competencies."

        matrix.append(
            {
                "key": slug,
                "name": name,
                "hours_required": payload["hours_required"],
                "mandatory": bool(payload.get("mandatory")),
                "description": payload["description"],
                "applies_to": license_types or ["MD"],
                "compliance_tip": compliance_tip,
            }
        )
        categories[name] = payload

    matrix.sort(key=lambda entry: (not entry["mandatory"], entry["name"]))
    return matrix


def _build_opioid_mandate(record: Dict[str, Any]) -> Dict[str, Any]:
    categories = record.get("categories", {})
    for name, payload in categories.items():
        if "opioid" in name.lower() or "pain" in name.lower():
            hours = int(payload.get("hours_required", 0))
            return {
                "required": True,
                "hours": hours,
                "category": name,
                "notes": "Applies to licensees with DEA registration.",
            }
    return {
        "required": False,
        "hours": 0,
        "category": None,
        "notes": "No dedicated opioid prescribing mandate noted.",
    }


def _build_detail_record(
    state_code: str,
    record: Dict[str, Any],
    reporting: Dict[str, Any],
    carry_over: Dict[str, Any],
    first_time: Dict[str, Any],
    category_matrix: List[Dict[str, Any]],
    telehealth_required: bool,
    opioid_mandate: Dict[str, Any],
) -> Dict[str, Any]:
    documentation_checklist = [
        f"Retain CME certificates for at least {reporting['documentation_retention_years']} years.",
        f"Submit credits via {reporting['submission_method'].replace('_', ' ')} prior to {reporting['reporting_deadline'].replace('_', ' ')}.",
    ]
    if telehealth_required:
        documentation_checklist.append("Include telehealth competency statements for each related course.")
    if opioid_mandate["required"]:
        documentation_checklist.append(
            f"Track opioid credits separately (minimum {opioid_mandate['hours']} hours)."
        )
    if carry_over["allowed"]:
        documentation_checklist.append(
            f"Document carry-over credits (maximum {carry_over['max_hours']} hours)."
        )

    compliance_flags = {
        "requires_opioid_training": opioid_mandate["required"],
        "requires_telehealth_training": telehealth_required,
        "high_audit_risk": reporting["audit_frequency"] == "high",
        "supports_carry_over": carry_over["allowed"],
        "first_time_extra_hours": first_time["additional_hours_required"] > 0,
    }

    summary_bits = [
        f"{record.get('state_name', state_code)} requires {record.get('total_cme_hours_required', 0)} hours every {record.get('renewal_cycle_years', 2)} year(s).",
        f"Reporting occurs via {reporting['submission_method'].replace('_', ' ')} with {reporting['audit_frequency']} audit frequency."
    ]
    if opioid_mandate["required"]:
        summary_bits.append(
            f"Includes dedicated {opioid_mandate['category']} ({opioid_mandate['hours']} hrs) mandate."
        )
    if telehealth_required:
        summary_bits.append("Telehealth-specific training is required for maintaining licensure.")

    return {
        "reporting_requirements": reporting,
        "carry_over_policy": carry_over,
        "first_time_renewal": first_time,
        "telehealth_training_required": telehealth_required,
        "opioid_mandate": opioid_mandate,
        "category_matrix": category_matrix,
        "documentation_checklist": documentation_checklist,
        "compliance_flags": compliance_flags,
        "summary": " ".join(summary_bits),
    }


def enrich_state_record(state_code: str, record: Dict[str, Any]) -> Tuple[Dict[str, Any], Dict[str, Any]]:
    enriched = dict(record)
    license_types = _split_license_types(str(enriched.get("license_type", "")))

    reporting = _build_reporting(state_code, enriched)
    carry_over = _build_carry_over(state_code, enriched)
    first_time = _build_first_time_requirements(state_code, enriched)
    telehealth_required = _has_category(enriched, ("telehealth", "telemedicine"))
    opioid_mandate = _build_opioid_mandate(enriched)
    category_matrix = _build_category_matrix(enriched, license_types, state_code)

    enriched["reporting_requirements"] = reporting
    enriched["carry_over_policy"] = carry_over
    enriched["first_time_renewal"] = first_time
    enriched["telehealth_training_required"] = telehealth_required
    enriched["opioid_mandate"] = opioid_mandate
    enriched["category_matrix"] = category_matrix
    enriched["license_types_supported"] = license_types
    enriched["compliance_flags"] = {
        "opioid_required": opioid_mandate["required"],
        "telehealth_required": telehealth_required,
        "carry_over_allowed": carry_over["allowed"],
    }
    enriched["updated_at"] = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

    detail_record = _build_detail_record(
        state_code,
        enriched,
        reporting,
        carry_over,
        first_time,
        category_matrix,
        telehealth_required,
        opioid_mandate,
    )

    return enriched, detail_record


def enrich_dataset(data: Dict[str, Any]) -> Tuple[Dict[str, Any], Dict[str, Any]]:
    enriched_states: Dict[str, Any] = {}
    detail_states: Dict[str, Any] = {}
    for state_code in sorted(data.keys()):
        enriched_state, detail_state = enrich_state_record(state_code, data[state_code])
        enriched_states[state_code] = enriched_state
        detail_states[state_code] = detail_state
    return enriched_states, detail_states


def write_json(path: Path, payload: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    serialized = json.dumps(payload, indent=2, sort_keys=True)
    path.write_text(serialized + "\n", encoding="utf-8")


def build_detail_document(detail_states: Dict[str, Any]) -> Dict[str, Any]:
    timestamp = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    return {
        "metadata": {
            "generated_at": timestamp,
            "note": "FAKE DATA - FOR TESTING ONLY",
            "tool": "scripts/seed_data/enrich_state_requirements.py",
        },
        "states": detail_states,
    }


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Enrich CME requirement dataset with compliance metadata.")
    parser.add_argument(
        "--base-path",
        type=Path,
        default=BASE_PATH,
        help="Path to the base cme_requirements.json file.",
    )
    parser.add_argument(
        "--detail-output",
        type=Path,
        default=DETAIL_PATH,
        help="Destination for the generated detail dataset.",
    )
    parser.add_argument(
        "--no-write-base",
        action="store_true",
        help="Skip rewriting the base file (only emit detail artifact).",
    )
    parser.add_argument(
        "--stdout",
        action="store_true",
        help="Print the detail payload to stdout.",
    )
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    if not args.base_path.exists():
        raise SystemExit(f"Base dataset not found: {args.base_path}")

    raw_data = json.loads(args.base_path.read_text(encoding="utf-8"))
    enriched_states, detail_states = enrich_dataset(raw_data)

    if not args.no_write_base:
        write_json(args.base_path, enriched_states)

    detail_document = build_detail_document(detail_states)
    write_json(args.detail_output, detail_document)

    if args.stdout:
        print(json.dumps(detail_document, indent=2))

    print(
        f"✅ Enriched CME requirement dataset for {len(enriched_states)} states. "
        f"Detail artifact written to {args.detail_output}."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
