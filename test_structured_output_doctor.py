import json
import os
import unittest

from structured_output_doctor import main, parse_output, validate

FIXTURE = os.path.join(os.path.dirname(__file__), "fixtures", "clinic-intake.json")
SCHEMA = {
    "patient_name": {"type": "string", "required": True, "min_length": 2},
    "age": {"type": "integer", "required": True, "min": 0, "max": 120},
    "visit_type": {"type": "string", "required": True,
                   "enum": ["cleaning", "checkup"]},
    "phone": {"type": "string", "required": True, "min_length": 7},
}
GOOD = {"patient_name": "Fictional Patient", "age": 34,
        "visit_type": "cleaning", "phone": "0300-0000000"}


class StructuredOutputDoctorTests(unittest.TestCase):
    def test_fixture_invalid_missing_phone_never_invented(self):
        with open(FIXTURE, encoding="utf-8") as fh:
            payload = json.load(fh)
        result = validate(payload["schema"], payload["output"])
        self.assertEqual(result["verdict"], "INVALID")
        self.assertNotIn("phone", result["value"])
        self.assertEqual(result["value"]["age"], 34)
        self.assertEqual(result["value"]["visit_type"], "cleaning")
        self.assertGreaterEqual(len(result["repairs"]), 4)

    def test_clean_output_is_valid(self):
        result = validate(SCHEMA, json.dumps(GOOD))
        self.assertEqual((result["verdict"], result["repairs"]), ("VALID", []))

    def test_code_fence_and_trailing_comma_repaired(self):
        raw = "```json\n" + json.dumps(GOOD)[:-1] + ",}\n```"
        result = validate(SCHEMA, raw)
        self.assertEqual(result["verdict"], "REPAIRED")
        self.assertTrue(any("fence" in r for r in result["repairs"]))
        self.assertTrue(any("trailing comma" in r for r in result["repairs"]))

    def test_numeric_string_converted(self):
        result = validate(SCHEMA, dict(GOOD, age="34"))
        self.assertEqual(result["value"]["age"], 34)
        self.assertEqual(result["verdict"], "REPAIRED")

    def test_non_numeric_string_not_repaired(self):
        result = validate(SCHEMA, dict(GOOD, age="thirty-four"))
        self.assertEqual(result["verdict"], "INVALID")

    def test_enum_case_normalised_but_unknown_enum_invalid(self):
        self.assertEqual(validate(SCHEMA, dict(GOOD, visit_type="Cleaning"))["verdict"],
                         "REPAIRED")
        self.assertEqual(validate(SCHEMA, dict(GOOD, visit_type="surgery"))["verdict"],
                         "INVALID")

    def test_range_violation(self):
        result = validate(SCHEMA, dict(GOOD, age=340))
        self.assertEqual(result["verdict"], "INVALID")
        self.assertTrue(any("above maximum" in v for v in result["violations"]))

    def test_string_length_violation(self):
        result = validate(SCHEMA, dict(GOOD, phone="123"))
        self.assertEqual(result["verdict"], "INVALID")

    def test_wrong_type_violation(self):
        result = validate(SCHEMA, dict(GOOD, patient_name=42))
        self.assertEqual(result["verdict"], "INVALID")

    def test_boolean_is_not_an_integer(self):
        result = validate(SCHEMA, dict(GOOD, age=True))
        self.assertEqual(result["verdict"], "INVALID")

    def test_boolean_string_repaired(self):
        schema = {"consent": {"type": "boolean", "required": True}}
        result = validate(schema, {"consent": "true"})
        self.assertEqual((result["verdict"], result["value"]["consent"]),
                         ("REPAIRED", True))

    def test_unknown_field_warns_but_passes(self):
        result = validate(SCHEMA, dict(GOOD, nickname="FP"))
        self.assertEqual(result["verdict"], "VALID")
        self.assertTrue(result["warnings"])

    def test_unparseable_output_invalid(self):
        value, _, error = parse_output("Sorry, I cannot help with that.")
        self.assertIsNone(value)
        self.assertIsNotNone(error)
        self.assertEqual(validate(SCHEMA, "not json at all")["verdict"], "INVALID")

    def test_json_inside_prose_extracted(self):
        raw = "Here is the intake: " + json.dumps(GOOD) + " Hope that helps!"
        result = validate(SCHEMA, raw)
        self.assertEqual(result["verdict"], "REPAIRED")

    def test_cli_exit_code_matches_verdict(self):
        self.assertEqual(main([FIXTURE]), 2)


if __name__ == "__main__":
    unittest.main()
