"""Generate the reduced grid in execution order."""
import json
from pathlib import Path

CONFIG_DIR = Path(__file__).resolve().parent / "task4b"
INSTANCES = tuple(f"10_0_{i}_w" for i in range(1, 6))
MULTIPLIERS = [1, 8, 64, 512, 4096]
PENALTIES = ["slack", "unbalanced"]


def configs():
    for chunk, depths, solver, seeds in (
        ("c1", [4], "SA", 10),
        ("c2", [2, 6, 3, 5], "SA", 10),
        ("c3", [4], "SB", 3),
    ):
        for depth in depths:
            for name in INSTANCES:
                yield f"{chunk}_{name}_B{depth}.json", {
                    "instances": [name],
                    "B": [depth],
                    "penalty_types": PENALTIES,
                    "lambda2_multipliers": MULTIPLIERS,
                    "lambda1": None,
                    "pipelines": ["raw", "+ED"],
                    "exact_limit": 1200,
                    "solvers": [solver],
                    "seeds": {solver: list(range(seeds))},
                }


if __name__ == "__main__":
    CONFIG_DIR.mkdir(exist_ok=True)
    for filename, config in configs():
        (CONFIG_DIR / filename).write_text(json.dumps(config, indent=2) + "\n")
