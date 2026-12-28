# structured-output-doctor — LLM Structured Output Validator & Safe Repair (JSON Schema Checks, No Invented Values)

**Validate LLM structured JSON output against a simple schema — required fields, types, enums, ranges, string lengths — apply only safe repairs, list every repair, and never invent a missing value. VALID / REPAIRED / INVALID verdict with CI exit codes.**

Every production LLM feature eventually parses model output into an app or database, and the model eventually returns a code fence, a trailing comma, `"age": "34"`, `"visit_type": "Cleaning"` — or quietly drops the phone number. This tool fixes the cosmetic damage transparently and refuses to paper over the real damage.

## Features

- **Schema checks** — required fields, types (string / integer / number / boolean / array / object), enums, numeric ranges, string min/max length
- **Safe repairs only, all listed** — strips markdown code fences, removes trailing commas, extracts JSON from surrounding prose, converts numeric/boolean strings, normalises enum case, trims whitespace
- **Never invents data** — a missing required field stays missing and the verdict is INVALID; the model (or a retry prompt) must supply it
- **Three honest verdicts** — `VALID` (clean), `REPAIRED` (usable, but here is exactly what was fixed), `INVALID` (violations named, do not write this to your database)
- **Unknown fields flagged, not dropped** — extra keys are kept with a warning, so schema drift is visible
- **CI / pipeline gate** — exit code 0 valid, 1 repaired, 2 invalid
- **Zero dependencies, no API keys, no network** — Python 3.9+ standard library only; works with output from any LLM or extraction pipeline

## Quickstart

```bash
git clone https://github.com/armanahmed3/structured-output-doctor
cd structured-output-doctor

# Diagnose the bundled fictional clinic-intake extraction
python3 structured_output_doctor.py fixtures/clinic-intake.json

# Machine-readable output for a pipeline
python3 structured_output_doctor.py fixtures/clinic-intake.json --json

# Run the tests (15 tests)
python3 -m unittest -v
```

Live demo (runs in your browser, nothing uploaded): https://huggingface.co/spaces/flexfitfury9/structured-output-doctor

## Example output

```markdown
## Structured output: INVALID

### Safe repairs applied
- stripped markdown code fence
- removed trailing comma(s)
- age: converted numeric string '34' to 34
- visit_type: normalised enum case 'Cleaning' to 'cleaning'
- pain_level: converted numeric string '7' to 7

### Violations (not repaired — would mean inventing data)
- phone: required field is missing — not invented, the model must supply it
```

Five cosmetic faults repaired transparently — and the record is still rejected, because a clinic intake without a phone number is not a record. That line is the whole design.

## Input format

```json
{
  "schema": {
    "patient_name": {"type": "string", "required": true, "min_length": 2},
    "age": {"type": "integer", "required": true, "min": 0, "max": 120},
    "visit_type": {"type": "string", "required": true,
                   "enum": ["cleaning", "checkup", "filling", "emergency"]},
    "phone": {"type": "string", "required": true, "min_length": 7}
  },
  "output": "<raw LLM output — string exactly as the model returned it, or a parsed object>"
}
```

## Limitations (honest)

- The schema dialect is deliberately small (flat fields, no nested schemas or `$ref`). For full JSON Schema, use a real validator — this tool's job is the repair-and-report layer around LLM output.
- Repairs are conservative by design: `"thirty-four"` is not converted to 34, and a missing field is never guessed. Some repairable-by-a-human outputs will come back INVALID; that is the safe direction.
- It validates shape, not truth: a well-formed but hallucinated phone number passes. Grounding checks are a separate layer.

## Roadmap

- Nested object / array-of-object schemas
- Retry-prompt generator: turn violations into a correction message for the model
- Date / email / phone format checks
- Batch mode with a repair-rate report across many extractions

## GitHub topics to set

`structured-output` `llm` `json-schema` `data-validation` `ai-agents` `llmops` `ai-engineering` `python` `data-extraction` `harness-engineering`

## Author

Built by **Arman Ahmed** (Karachi, Pakistan) — AI engineering: AI receptionists, chatbots, voice agents, MCP tooling and automation for clinics and service businesses. Open to remote AI roles and client projects: https://github.com/armanahmed3

## License

MIT — see [LICENSE](LICENSE).
