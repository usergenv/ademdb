"""Phase 2 validation tests for scoring: career_score, job_score, reason, key_requirements, barriers."""

import json
import os
import sys
import unittest
from pathlib import Path

# Ensure src is on path
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))

DB_PATH = Path(__file__).resolve().parents[2] / "data" / "adem_jobs.sqlite3"
os.environ["ADEMDB_DATABASE"] = str(DB_PATH)


class ScoringValidationTests(unittest.TestCase):
    """Validate scoring output structure and content quality."""

    def test_load_candidates_returns_valid_structure(self):
        """load_candidates returns dicts with all required fields."""
        from ademdb.core.database import connect
        from ademdb.scoring.candidates import load_candidates

        conn = connect(str(DB_PATH))
        try:
            candidates = load_candidates(conn, limit=5)
        finally:
            conn.close()

        self.assertGreater(len(candidates), 0, "Expected at least one candidate")

        required_fields = [
            "ref", "title", "url", "commune", "canton", "domain",
            "contract", "duration", "time_type", "experience",
            "languages", "required_languages", "skills", "description"
        ]

        for c in candidates:
            self.assertIsInstance(c, dict)
            for field in required_fields:
                self.assertIn(field, c, f"Missing field: {field}")
            # ref must be a non-empty string
            self.assertTrue(isinstance(c["ref"], str) and len(c["ref"]) > 0)

    def test_candidates_from_diverse_domains(self):
        """Candidates span multiple job domains."""
        from ademdb.core.database import connect
        from ademdb.scoring.candidates import load_candidates

        conn = connect(str(DB_PATH))
        try:
            candidates = load_candidates(conn, limit=20)
        finally:
            conn.close()

        domains = set(c.get("domain", "") for c in candidates if c.get("domain"))
        self.assertGreater(len(domains), 1, "Expected candidates from multiple domains")

    def test_format_batch_produces_readable_output(self):
        """format_batch produces a readable string with all candidate info."""
        from ademdb.scoring.legacy_batch import format_batch

        sample = [
            {
                "ref": "TEST-001",
                "title": "IT Support",
                "commune": "Luxembourg",
                "canton": "Luxembourg",
                "domain": "Support",
                "contract": "CDI",
                "duration": "Temps plein",
                "time_type": "full",
                "experience": "Débutant accepté",
                "languages": ["Français"],
                "required_languages": [],
                "skills": ["troubleshooting"],
                "description": "Test description for validation.",
            }
        ]

        output = format_batch(sample)
        self.assertIn("TEST-001", output)
        self.assertIn("IT Support", output)
        self.assertIn("Luxembourg", output)
        self.assertIn("troubleshooting", output)

    def test_scoring_response_structure(self):
        """Scoring response has correct JSON structure with all required fields."""
        from ademdb.scoring.service import _parse_response

        sample_response = json.dumps([
            {
                "ref": "TEST-001",
                "career_score": 7,
                "job_score": 5,
                "reason": "Test reason explaining scores.",
                "key_requirements": "English, 2 years experience",
                "barriers": "None identified",
            }
        ])

        refs = {"TEST-001"}
        parsed = _parse_response(sample_response, refs)

        self.assertIn("TEST-001", parsed)
        item = parsed["TEST-001"]
        self.assertEqual(item["career_score"], 7)
        self.assertEqual(item["job_score"], 5)
        self.assertIsInstance(item["reason"], str)
        self.assertIsInstance(item["key_requirements"], str)
        self.assertIsInstance(item["barriers"], str)
        # Legacy compatibility: score field should be set
        self.assertIn("score", item)
        self.assertEqual(item["score"], 7)

    def test_scoring_response_validates_scores(self):
        """_parse_response rejects invalid scores."""
        from ademdb.scoring.service import _parse_response

        # Score out of range
        bad_response = json.dumps([
            {
                "ref": "TEST-001",
                "career_score": 15,  # > 10
                "job_score": 5,
                "reason": "Test",
                "key_requirements": "Test",
                "barriers": "Test",
            }
        ])
        with self.assertRaises(ValueError) as ctx:
            _parse_response(bad_response, {"TEST-001"})
        self.assertIn("inválida", str(ctx.exception))

        # Non-integer score
        bad_response2 = json.dumps([
            {
                "ref": "TEST-001",
                "career_score": 7.5,  # float, not int
                "job_score": 5,
                "reason": "Test",
                "key_requirements": "Test",
                "barriers": "Test",
            }
        ])
        with self.assertRaises(ValueError) as ctx:
            _parse_response(bad_response2, {"TEST-001"})
        self.assertIn("inválida", str(ctx.exception))

    def test_scoring_response_validates_missing_refs(self):
        """_parse_response rejects responses missing expected refs."""
        from ademdb.scoring.service import _parse_response

        response = json.dumps([
            {
                "ref": "TEST-002",  # Not in expected set
                "career_score": 7,
                "job_score": 5,
                "reason": "Test",
                "key_requirements": "Test",
                "barriers": "Test",
            }
        ])
        with self.assertRaises(ValueError) as ctx:
            _parse_response(response, {"TEST-001"})
        self.assertIn("inesperada", str(ctx.exception))

    def test_scoring_response_validates_missing_fields(self):
        """_parse_response rejects responses missing required string fields."""
        from ademdb.scoring.service import _parse_response

        response = json.dumps([
            {
                "ref": "TEST-001",
                "career_score": 7,
                "job_score": 5,
                "reason": "Test reason.",
                # Missing key_requirements and barriers
            }
        ])
        with self.assertRaises(ValueError) as ctx:
            _parse_response(response, {"TEST-001"})
        self.assertIn("inválido", str(ctx.exception))


class RealScoringIntegrationTests(unittest.TestCase):
    """Integration tests using real offers from the database."""

    def test_real_scoring_produces_valid_output(self):
        """Score 3 real offers from different domains and validate output."""
        from ademdb.core.database import connect
        from ademdb.scoring.candidates import load_candidates
        from ademdb.scoring.legacy_batch import score_batch, format_batch

        conn = connect(str(DB_PATH))
        try:
            candidates = load_candidates(conn, limit=10)
        finally:
            conn.close()

        # Select 3 offers from different domains
        selected = []
        domains_seen = set()
        for c in candidates:
            if len(selected) >= 3:
                break
            d = c.get("domain", "")
            if d not in domains_seen:
                selected.append(c)
                domains_seen.add(d)

        self.assertEqual(len(selected), 3, f"Expected 3 diverse candidates, got {len(selected)}")

        # Load profile
        profile_path = DB_PATH.parent / "private" / "candidate_profile.txt"
        profile = profile_path.read_text(encoding="utf-8").strip()
        self.assertTrue(len(profile) > 100, "Profile should have substantial content")

        # Score the batch
        raw = score_batch(selected, profile=profile, timeout=120.0)

        # Parse and validate
        from ademdb.scoring.service import _parse_response
        refs = {c["ref"] for c in selected}
        parsed = _parse_response(raw, refs)

        self.assertEqual(len(parsed), 3, "Expected exactly 3 scored offers")

        for ref, item in parsed.items():
            # Validate score ranges
            self.assertTrue(0 <= item["career_score"] <= 10, f"career_score out of range for {ref}")
            self.assertTrue(0 <= item["job_score"] <= 10, f"job_score out of range for {ref}")
            # Validate string fields are non-empty
            self.assertTrue(len(item["reason"]) > 10, f"reason too short for {ref}")
            self.assertTrue(len(item["key_requirements"]) > 5, f"key_requirements too short for {ref}")
            self.assertTrue(len(item["barriers"]) > 0, f"barriers empty for {ref}")

    def test_scoring_is_incremental(self):
        """Scoring preserves existing scores and only adds new ones."""
        from ademdb.scoring.service import run_scoring
        import os

        output_path = Path(__file__).resolve().parents[3] / "data" / "qwen_scores.json"

        # Read initial state
        if output_path.exists():
            initial = json.loads(output_path.read_text(encoding="utf-8"))
            if isinstance(initial, dict):
                initial_count = len(initial)
            else:
                initial_count = 0
        else:
            initial_count = 0

        # Run scoring with limit=3 (only 3 new offers)
        run_scoring(batch_size=3, limit=3)

        # Read final state
        if output_path.exists():
            final = json.loads(output_path.read_text(encoding="utf-8"))
            if isinstance(final, dict):
                final_count = len(final)
            else:
                final_count = 0
        else:
            final_count = 0

        # Should have at least as many scores as before
        self.assertGreaterEqual(final_count, initial_count, "Scoring should not reduce existing scores")


if __name__ == "__main__":
    unittest.main()
