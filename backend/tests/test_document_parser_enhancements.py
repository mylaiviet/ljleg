from typing import List

import pytest

from app.services.document_parser import DocumentParserService


class TestDocumentParserEnhancements:
    """Second-pass optional extraction and bundle handling tests."""

    @pytest.fixture(autouse=True)
    def _force_non_mock_mode(self):
        """
        Ensure each test starts with a parser in non-mock mode.

        We instantiate the service inside each test to avoid interference.
        """
        # Fixture acts as documentation; actual setup happens in tests.
        yield

    def test_second_pass_populates_missing_optional_fields(self, monkeypatch):
        service = DocumentParserService(use_mock=True)
        service.use_mock = False
        service.bedrock_runtime = object()  # Truthy sentinel so guard passes

        first_pass_payload = {
            "title": "Pain Management Update",
            "credits": 4.0,
            "completion_date": "2024-06-01",
            "activity_type": "Online Course",
            "category": None,
            "provider": "MedEd Pro",
            "state": None,
            "certificate_number": None,
            "metadata": {},
            "confidence_score": 0.82,
            "field_confidence": {
                "title": 0.9,
                "credits": 0.9,
                "completion_date": 0.8
            }
        }

        second_pass_payload = {
            "state": "ca",
            "certificate_number": "CERT-4455-A",
            "category": "AMA PRA Category 1",
            "field_confidence": {
                "state": 0.78,
                "certificate_number": 0.83,
                "category": 0.9
            },
            "notes": "Located under signature block."
        }

        call_prompts: List[str] = []

        def fake_call(prompt: str, image_bytes: bytes, filename: str):
            call_prompts.append(prompt)
            if "targeted second-pass review" in prompt.lower():
                return second_pass_payload
            return first_pass_payload

        monkeypatch.setattr(service, "_call_bedrock_with_image", fake_call)

        response = service.parse_cme_certificate(b"%PDF-FAKE%", "pain-management.pdf")

        assert response.success is True
        assert response.cme_data is not None
        assert response.cme_data.state == "CA"
        assert response.cme_data.category == "AMA PRA Category 1"
        assert response.cme_data.certificate_number == "CERT-4455-A"
        assert response.cme_data.metadata.get("second_pass", {}).get("updated_fields") == [
            "state",
            "certificate_number",
            "category"
        ]
        assert response.cme_data.field_confidence["state"] == pytest.approx(0.78, rel=1e-3)
        assert any("second-pass review" in prompt.lower() for prompt in call_prompts)

    def test_uptodate_bundle_detects_multiple_activities(self, monkeypatch):
        service = DocumentParserService(use_mock=True)
        service.use_mock = False
        service.bedrock_runtime = object()

        bundle_payload = [
            {
                "title": "UpToDate",
                "credits": 10.0,
                "completion_date": "2024-05-29",
                "activity_type": "Online Course",
                "category": "AMA PRA Category 1",
                "provider": "Wolters Kluwer",
                "state": None,
                "certificate_number": "UTD-2024-01",
                "confidence_score": 0.9,
                "field_confidence": {
                    "title": 0.9,
                    "credits": 0.95,
                    "completion_date": 0.9,
                    "category": 0.85,
                    "provider": 0.9
                },
                "metadata": {}
            },
            {
                "title": "UpToDate",
                "credits": 12.5,
                "completion_date": "2024-06-01",
                "activity_type": "Online Course",
                "category": "AMA PRA Category 1",
                "provider": "Wolters Kluwer",
                "state": None,
                "certificate_number": "UTD-2024-02",
                "confidence_score": 0.91,
                "field_confidence": {
                    "title": 0.9,
                    "credits": 0.95,
                    "completion_date": 0.88,
                    "category": 0.85,
                    "provider": 0.9
                },
                "metadata": {}
            }
        ]

        second_pass_activity_one = {
            "state": "ny",
            "field_confidence": {"state": 0.74},
            "notes": "Found in header."
        }
        second_pass_activity_two = {
            "state": "ca",
            "field_confidence": {"state": 0.76},
            "notes": "Footer text."
        }

        def fake_call(prompt: str, image_bytes: bytes, filename: str):
            prompt_lower = prompt.lower()
            if "targeted second-pass review" in prompt_lower:
                if "activity #1" in prompt_lower:
                    return second_pass_activity_one
                if "activity #2" in prompt_lower:
                    return second_pass_activity_two
            return bundle_payload

        monkeypatch.setattr(service, "_call_bedrock_with_image", fake_call)

        response = service.parse_cme_certificate(b"%PDF-UPTODATE%", "uptodate-bundle.pdf")

        assert response.success is True
        assert response.cme_data is not None
        assert len(response.cme_activities) == 2

        first_activity = response.cme_activities[0]
        second_activity = response.cme_activities[1]

        assert first_activity.state == "NY"
        assert second_activity.state == "CA"

        # Titles should be enhanced for UpToDate bundles
        assert first_activity.title.startswith("UpToDate Activity 1")
        assert second_activity.title.startswith("UpToDate Activity 2")

        bundle_meta = first_activity.metadata.get("bundle", {})
        assert bundle_meta.get("sequence") == 1
        assert bundle_meta.get("total_activities") == 2
        assert bundle_meta.get("title_enhancement", {}).get("reason") == "short_uptodate_title"

        assert "Detected 2 CME activities" in " ".join(response.warnings)
