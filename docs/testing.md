# Industrial Energy Modbus Platform Testing

The test suite covers:

- register encoding and decoding
- coherent measurement block generation
- alarm threshold behavior
- device configuration validation and invalid configuration errors
- Modbus connection failure reporting and poll-loop logging
- SQLite storage and CSV export
- FastAPI OpenAPI metadata and communication-test errors

Run locally:

```powershell
pytest -q
```

Compile package and web modules:

```powershell
python -m compileall src web
```

GitHub Actions runs the same checks on push and pull request.
