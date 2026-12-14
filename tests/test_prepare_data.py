import unittest

from scripts.prepare_data import (
    build_institution_dimension,
    validate_financials,
    validate_institutions,
)


class PrepareDataValidationTests(unittest.TestCase):
    def test_accepts_unique_quarterly_financial_grain(self):
        validate_financials(
            [
                {"CERT": 1, "REPDTE": "20250331"},
                {"CERT": 1, "REPDTE": "20250630"},
                {"CERT": 2, "REPDTE": "20250331"},
            ]
        )

    def test_rejects_duplicate_financial_grain(self):
        rows = [
            {"CERT": 1, "REPDTE": "20250331"},
            {"CERT": 1, "REPDTE": "20250331"},
        ]
        with self.assertRaisesRegex(ValueError, "duplicate financial grain"):
            validate_financials(rows)

    def test_rejects_non_quarter_end_report_date(self):
        with self.assertRaisesRegex(ValueError, "not a quarter end"):
            validate_financials([{"CERT": 1, "REPDTE": "20250330"}])

    def test_rejects_duplicate_institution_key(self):
        rows = [{"CERT": 1}, {"CERT": 1}]
        with self.assertRaisesRegex(ValueError, "duplicate institution key"):
            validate_institutions(rows)

    def test_preserves_financial_certificates_missing_reference_data(self):
        dimension = build_institution_dimension(
            [{"CERT": 1, "NAME": "Bank A"}],
            [{"CERT": 1}, {"CERT": 2}],
        )
        self.assertEqual(len(dimension), 2)
        self.assertEqual(dimension[0]["REFERENCE_MATCH_STATUS"], "Matched")
        self.assertEqual(dimension[1]["CERT"], "2")
        self.assertEqual(
            dimension[1]["REFERENCE_MATCH_STATUS"],
            "Financial history only",
        )
        self.assertEqual(dimension[1]["NAME"], "")


if __name__ == "__main__":
    unittest.main()
