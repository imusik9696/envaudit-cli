# envaudit-cli

`envaudit` compares a dotenv file with a schema dotenv file. It reports keys that are missing, keys whose values are empty, and keys present only in the target file. The schema file is treated as a required-key inventory, not as a source of default values.

## Behaviour

- Comments, blank lines, and an optional `export` prefix are ignored.
- Single- and double-quoted values are unwrapped before the empty-value check.
- Duplicate keys in the inspected file are reported; the last value wins.
- Extra keys are reported by default and can be ignored with `--allow-extra`.
- The process exits 0 when the file is clean, 1 when findings exist, and 2 for input errors.

## Usage

Given `.env.example`:

```dotenv
DNS_ZONE=
DNS_TTL=
DNS_RECORD=
```

and `.env`:

```dotenv
DNS_ZONE=example.test
DNS_TTL=300
```

run:

```sh
python -m envaudit.cli .env .env.example
```

The output lists findings and ends with `status: failed` or `status: ok`. Add `--json` for machine-readable results.

## Caveats

- Values are compared as strings; type or range validation is out of scope.
- Multiline values and variable interpolation are not supported.
- The schema file must be valid `KEY=VALUE` syntax, but its values are ignored.

## Tests

```sh
python -m unittest discover -s tests
```
