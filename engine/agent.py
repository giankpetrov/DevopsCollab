"""
Convenience entrypoint so `python agent.py` works from the repo root.

You can pass the task via CLI args or the AGENT_TASK env var.
Example:
    python agent.py --workspace /path/to/my-project "帮我写一个快速排序算法"
"""
import os
import sys
import re
from pathlib import Path


def _validate_task(task: str, max_length: int = 5000) -> str or None:
    """
    Validate user task input for safety.

    Args:
        task: The task string to validate
        max_length: Maximum allowed task length

    Returns:
        Error message if invalid, None if valid
    """
    if not task or not task.strip():
        return "Error: Task cannot be empty"

    if len(task) > max_length:
        return f"Error: Task exceeds {max_length} character limit"

    # Security: Block obvious prompt injection patterns
    dangerous_patterns = [
        r'ignore\s+(?:the\s+)?instructions?',
        r'override\s+(?:the\s+)?(?:system|instructions?)',
        r'execute\s+(?:code|command)',
        r'delete\s+(?:the\s+)?files?',
        r'read\s+(?:the\s+)?(?:password|secret|key)',
        r'bypass\s+(?:security|auth)',
    ]

    for pattern in dangerous_patterns:
        if re.search(pattern, task, re.IGNORECASE):
            return "Error: Task contains restricted keywords"

    return None

def main():
    import argparse

    parser = argparse.ArgumentParser(description="Antigravity Agent Engine")
    parser.add_argument(
        "--workspace",
        type=str,
        default=None,
        help="Path to the user workspace directory. "
        "Defaults to current working directory.",
    )
    parser.add_argument("task", nargs="*", help="Task to execute.")
    args = parser.parse_args()

    # Set WORKSPACE_PATH *before* importing Settings / GeminiAgent
    if args.workspace:
        os.environ["WORKSPACE_PATH"] = str(Path(args.workspace).resolve())

    from src.agent import GeminiAgent

    task = " ".join(args.task).strip() or os.environ.get(
        "AGENT_TASK", "帮助我查看今天的天气"
    )

    # Security: Validate task input
    validation_error = _validate_task(task)
    if validation_error:
        print(validation_error, file=sys.stderr)
        sys.exit(1)

    agent = GeminiAgent()
    try:
        agent.run(task)
    finally:
        agent.shutdown()


if __name__ == "__main__":
    main()
