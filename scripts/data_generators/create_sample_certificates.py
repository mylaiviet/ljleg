#!/usr/bin/env python3
"""
Generate synthetic CME certificate PDFs for testing document ingestion.

The PDFs are intentionally lightweight and rely only on standard Type 1 fonts
to keep dependencies minimal. They are suitable for automated parsing tests
because their layout is consistent and fields are clearly labelled.
"""

from __future__ import annotations

import argparse
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable, List


@dataclass(frozen=True)
class CertificateTemplate:
    filename: str
    title: str
    provider: str
    activity: str
    credits: str
    completion_date: str
    state: str
    certificate_id: str
    learner: str


SAMPLES: List[CertificateTemplate] = [
    CertificateTemplate(
        filename="cme_certificate_ca_pain_management.pdf",
        title="California Board Pain Management CME Certificate",
        provider="Pacific Medical Learning Institute",
        activity="Opioid Stewardship and Pain Management Strategies",
        credits="4.0 AMA PRA Category 1 Credits™",
        completion_date="Completed: 2025-01-05",
        state="Applies to: California (CA)",
        certificate_id="Certificate ID: CA-PM-2025-001",
        learner="Awarded to: Dr. Alice Provider",
    ),
    CertificateTemplate(
        filename="cme_certificate_tx_ethics.pdf",
        title="Texas Medical Ethics CME Certificate",
        provider="Lone Star CME Alliance",
        activity="Professional Responsibility and Ethics Refresher",
        credits="2.0 AMA PRA Category 1 Credits™",
        completion_date="Completed: 2024-12-12",
        state="Applies to: Texas (TX)",
        certificate_id="Certificate ID: TX-ETH-2024-118",
        learner="Awarded to: Dr. Bob Pending",
    ),
    CertificateTemplate(
        filename="cme_certificate_ny_cultural_competency.pdf",
        title="New York Cultural Competency CME Certificate",
        provider="Empire State CME Collaborative",
        activity="Culturally Responsive Care for Diverse Populations",
        credits="3.5 AMA PRA Category 1 Credits™",
        completion_date="Completed: 2025-01-09",
        state="Applies to: New York (NY)",
        certificate_id="Certificate ID: NY-CC-2025-042",
        learner="Awarded to: Dr. Alice Provider",
    ),
    CertificateTemplate(
        filename="cme_certificate_fl_telehealth.pdf",
        title="Florida Telehealth CME Certificate",
        provider="Sunshine State Medical Education",
        activity="Telehealth Compliance and Best Practices",
        credits="3.0 AMA PRA Category 1 Credits™",
        completion_date="Completed: 2024-11-22",
        state="Applies to: Florida (FL)",
        certificate_id="Certificate ID: FL-TH-2024-215",
        learner="Awarded to: Dr. Bob Pending",
    ),
    CertificateTemplate(
        filename="cme_certificate_wa_leadership.pdf",
        title="Washington Medical Leadership CME Certificate",
        provider="Cascade Leadership Institute",
        activity="Leadership Skills for Medical Directors",
        credits="6.0 AMA PRA Category 1 Credits™",
        completion_date="Completed: 2024-10-02",
        state="Applies to: Washington (WA)",
        certificate_id="Certificate ID: WA-LDR-2024-077",
        learner="Awarded to: Dr. Casey Admin",
    ),
]


def escape_pdf_text(text: str) -> str:
    """Escape parentheses inside PDF string literals."""
    return text.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")


def build_content_stream(lines: Iterable[str]) -> bytes:
    """Construct a simple PDF content stream for the provided lines."""
    instructions = ["BT", "/F1 16 Tf", "72 720 Td"]
    for index, line in enumerate(lines):
        if index > 0:
            instructions.append("0 -24 Td")
        instructions.append(f"({escape_pdf_text(line)}) Tj")
    instructions.append("ET")
    stream_text = "\n".join(instructions)
    return stream_text.encode("utf-8")


def serialise_objects(objects: List[bytes]) -> bytes:
    """Serialise PDF objects and generate cross-reference table."""
    output = bytearray(b"%PDF-1.4\n")
    offsets = [0]  # Object 0 is the free object at offset 0

    for obj in objects:
        offsets.append(len(output))
        output.extend(obj)

    xref_offset = len(output)
    output.extend(f"xref\n0 {len(offsets)}\n".encode("ascii"))
    output.extend(b"0000000000 65535 f \n")
    for offset in offsets[1:]:
        output.extend(f"{offset:010d} 00000 n \n".encode("ascii"))

    trailer = f"trailer << /Size {len(offsets)} /Root 1 0 R >>\nstartxref\n{xref_offset}\n%%EOF\n"
    output.extend(trailer.encode("ascii"))
    return bytes(output)


def generate_certificate(template: CertificateTemplate, output_dir: Path) -> Path:
    """Generate a single PDF using the minimal object model."""
    content_lines = [
        "CredentialMate Continuing Medical Education Certificate",
        "",
        template.title,
        template.activity,
        template.provider,
        template.credits,
        template.completion_date,
        template.state,
        template.certificate_id,
        template.learner,
        "",
        "This certificate verifies the learner has completed the activity listed above.",
        "For testing and development use only.",
    ]
    content_stream = build_content_stream(content_lines)

    objects = [
        b"1 0 obj << /Type /Catalog /Pages 2 0 R >> endobj\n",
        b"2 0 obj << /Type /Pages /Count 1 /Kids [3 0 R] >> endobj\n",
        b"3 0 obj << /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Contents 4 0 R /Resources << /Font << /F1 5 0 R >> >> >> endobj\n",
        f"4 0 obj << /Length {len(content_stream)} >> stream\n".encode("ascii")
        + content_stream
        + b"\nendstream\nendobj\n",
        b"5 0 obj << /Type /Font /Subtype /Type1 /BaseFont /Helvetica >> endobj\n",
    ]

    pdf_bytes = serialise_objects(objects)
    output_dir.mkdir(parents=True, exist_ok=True)
    output_path = output_dir / template.filename
    output_path.write_bytes(pdf_bytes)
    return output_path


def generate_all(output_dir: Path) -> List[Path]:
    return [generate_certificate(template, output_dir) for template in SAMPLES]


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Generate synthetic CME certificate PDFs.")
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=Path("seed_data/sample_documents/cme_certificates"),
        help="Directory to write certificates (default: seed_data/sample_documents/cme_certificates).",
    )
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    paths = generate_all(args.output_dir)
    for path in paths:
        print(f"✅ Generated {path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
