# NeMo Guardrails configuration

Install the optional runtime dependency with:

```powershell
venv\Scripts\python.exe -m pip install nemoguardrails
```

Set `NEMO_GUARDRAILS_CONFIG` to the absolute path of this directory before
starting the application. The included rails use NeMo's jailbreak-detection and
sensitive-data masking flows. Add a model provider to `config.yml` if you also
enable LLM self-check rails. The application always masks PII and blocks known
prompt-injection patterns even when NeMo is unavailable.
