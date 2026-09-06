# prompt-eval-runner

A small prompt evaluation runner for local experiments. It reads cases from an INI file, sends each prompt to a deterministic stub, and records exact-match results in SQLite.

Run a suite with:

```bash
python -m evalrun.cli cases.ini --scorer exact
```

Results are printed as a short summary and stored in `evalrun.sqlite3` unless `--db` points elsewhere.
