import argparse
import sys

from .app import build_explore, build_explorer
from .domain.models import Clause


def main() -> None:
    parser = argparse.ArgumentParser(description="Explore the risks in a contract clause.")
    parser.add_argument("clause", nargs="?", help="Clause text (defaults to stdin)")
    parser.add_argument("--model", help="Send this clause to the named LiteLLM model")
    args = parser.parse_args()
    if args.clause is None and sys.stdin.isatty():
        parser.error("Pass a quoted clause or pipe it through stdin.")

    text = args.clause if args.clause is not None else sys.stdin.read()
    if args.model:  # route generations to Langfuse when configured
        from .infrastructure.observability import enable_langfuse
        from .infrastructure.settings import Settings

        enable_langfuse(Settings.from_env())
    explore = build_explore(build_explorer(args.model))
    try:
        report = explore.run(Clause(text=text))
    except Exception as exc:  # noqa: BLE001 - provider errors may carry private clause text
        parser.exit(
            1,
            f"Analysis failed ({type(exc).__name__}). "
            "Check the model, credentials and provider response.\n",
        )
    print(report.model_dump_json(indent=2))


if __name__ == "__main__":
    main()
