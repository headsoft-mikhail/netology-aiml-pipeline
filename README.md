# ML project dev environment (uv + just)

Local development stack for ML workflows with:
- Python management via `uv` + `pyenv`
- Experiment tracking via `mlflow`
- Notebooks via `jupyter lab`
- One-command automation via `just`

---

## Setup

Install/update required tools (uv + pyenv):

```bash
just setup
```

## Python environment

Create and activate project Python environment:
```bash
just python 3.14.5
```

What it does:
* installs Python via pyenv if missing
* sets local Python version (.python-version)
* pins Python version for uv
* creates fresh virtual environment (.venv)
* installs dependencies from lock file

## Dependencies
```bash
just lock
just install
```

## MLFlow
Start MLflow UI server:
```bash
just mlflow-start
```

View MLflow logs:
```bash
just mlflow-logs
```

Stop MLflow:
```bash
just mlflow-stop
```

## Jupyter Lab
Start Jupyter Lab:
```bash
just jupyter-start
```

Stop Jupyter Lab:
```bash
just jupyter-stop
```

## Typical workflow:
Run everything:
```bash
just setup
just python version 3.13
just install
just mlflow-start
just jupyter-start
```

Stop everything:
```bash
just mlflow-stop
just jupyter-stop
```

## Notes

* MLflow uses SQLite backend stored locally in .dev/mlflow.db
* Jupyter and MLflow run on fixed ports:
    * MLflow: 5001
    * Jupyter: 5002
* Environment is fully reproducible via uv.lock
* Designed for local development only