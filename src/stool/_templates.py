"""Shared templates for bootstrapping a consumer project."""

TASKS_PY_CONTENT = (
    "from stool.tasks import init as namespace\nnamespace = namespace(__file__)\n"
)
