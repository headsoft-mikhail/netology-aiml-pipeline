set shell := ["bash", "-euo", "pipefail", "-c"]

MLFLOW_DIR := ".dev"
MLFLOW_LOG_FILE := ".dev/.mlflow.log"
MLFLOW_DB_PATH := "sqlite:///./.dev/mlflow.db"
MLFLOW_PORT := "5001"
JUPYTER_DIR := ".dev"
JUPYTER_LOG_FILE := ".dev/.jupyter.log"
JUPYTER_PORT := "5002"

setup:
    brew update
    brew install pyenv uv
    brew upgrade pyenv uv

python version:
    if ! pyenv versions --bare | grep -qx "{{version}}"; then \
        pyenv install {{version}}; \
    fi
    pyenv local {{version}}
    pyenv rehash

    uv python pin {{version}}
    uv venv --python {{version}} --clear
    uv sync

lock:
    uv lock --upgrade

install:
    uv sync --frozen
    . ./.venv/bin/activate

lint:
    uv run ruff format
    uv run ruff check --fix
    uv run ty check
    uv run auto-typing-final .


mlflow-start:
    mkdir -p {{MLFLOW_DIR}}

    if [ ! -f .dev/mlflow.db ]; then \
        uv run mlflow db upgrade {{MLFLOW_DB_PATH}}; \
    fi

    uv run mlflow server --backend-store-uri {{MLFLOW_DB_PATH}} --host localhost --port {{MLFLOW_PORT}} > {{MLFLOW_LOG_FILE}} 2>&1 &

    sleep 5
    open http://localhost:{{MLFLOW_PORT}}

mlflow-logs:
    tail -f {{MLFLOW_LOG_FILE}}

mlflow-stop:
    lsof -ti:{{MLFLOW_PORT}} | xargs kill 2>/dev/null || true

jupyter-start:
    mkdir -p {{JUPYTER_DIR}}
    uv run jupyter lab  --port {{JUPYTER_PORT}} > {{JUPYTER_LOG_FILE}} 2>&1 &

jupyter-stop:
    lsof -ti:{{JUPYTER_PORT}} | xargs kill 2>/dev/null || true


