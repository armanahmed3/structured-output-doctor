# LinkedIn post — structured-output-doctor (attach social-card.png)

Your LLM extraction "works" — until the day it returns a code fence, a trailing comma, "age": "34", "visit_type": "Cleaning"… and quietly drops the phone number.

Cosmetic damage can be repaired. Missing data cannot be invented. Most pipelines treat both the same way, and that is how bad records reach a database.

Built today: structured-output-doctor — validate LLM structured JSON against a simple schema, apply only safe repairs, and get a VALID, REPAIRED or INVALID verdict with every repair listed.

What it does:
• Schema checks: required fields, types, enums, numeric ranges, string lengths
• Safe repairs, all named: strip code fences, remove trailing commas, extract JSON from prose, convert numeric/boolean strings, normalise enum case
• Never invents a missing value — a missing required field stays missing, verdict INVALID
• Unknown fields flagged as warnings, not silently dropped
• Exit codes for pipelines: 0 valid, 1 repaired, 2 invalid

The bundled fictional clinic intake had five cosmetic faults, all repaired transparently — and still comes back INVALID, because there is no phone number and the tool refuses to make one up. A clinic record without a phone number is not a record.

15 tests passing, Python stdlib only, no API keys, works with output from any LLM.

GitHub: https://github.com/armanahmed3/structured-output-doctor
Live demo: https://huggingface.co/spaces/flexfitfury9/structured-output-doctor

I build AI receptionists, chatbots, voice agents and agent tooling for clinics and service businesses, and I'm open to remote AI roles and client projects. If your AI writes straight into your database with no checks, message me.

#StructuredOutput #LLM #DataValidation #AIEngineering #BuildInPublic
