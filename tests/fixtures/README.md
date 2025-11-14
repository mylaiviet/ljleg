# Test Fixture Scripts

Scripts for generating synthetic CredentialMate data sets used during development, automated tests, and demos.

⚠️ **ALL OUTPUT IS FAKE – FOR TESTING ONLY**

## Requirements

```bash
pip install faker
```

Each script accepts an optional `--seed` flag for deterministic output and `--verbose` to enable debug logs.

## Scripts

- **Generate Users**

  ```bash
  python generate_users.py --count 100 --output ../../data/users.json
  ```

- **Generate Licenses**

  ```bash
  python generate_licenses.py --count 200 --output ../../data/licenses.json --state-source ../../data/state_requirements/all_states.json
  ```

- **Generate CME Activities**

  ```bash
  python generate_activities.py --count 500 --output ../../data/activities.json --state-source ../../data/state_requirements/all_states.json
  ```

Use relative paths from the `scripts/test_fixtures` directory or absolute paths when running these commands.

## Output Format

All scripts emit JSON with the following top-level structure:

```json
{
  "<resource_key>": [...],
  "metadata": {
    "total_count": 100,
    "generated_at": "2025-11-04T00:00:00Z",
    "note": "FAKE DATA - FOR TESTING ONLY"
  }
}
```

`<resource_key>` is `users`, `licenses`, or `activities` depending on the generator.

## Validation

- JSON output is UTF-8 encoded and suitable for loading into the backend seed loaders.
- State codes align with `data/state_requirements/all_states.json` when `--state-source` is provided.
- Scripts exit with code `0` on success and `1` on validation or I/O errors.

## Safety Checklist

- No real PHI or production credentials are generated.
- Scripts can be run multiple times; existing files are overwritten safely.
- Logging messages include enough detail for troubleshooting without exposing sensitive data.

Refer to `CHANGES_LOG.md` for update history and review backend model contracts before altering the payload structure.
