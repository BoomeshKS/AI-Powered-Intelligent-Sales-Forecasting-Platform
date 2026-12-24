
"""
Train the lead-scoring model and print accuracy metrics.

Usage:
    python evaluate_scoring.py
    python evaluate_scoring.py auto
    python evaluate_scoring.py crm
    python evaluate_scoring.py synthetic
"""

import json
import sys

from backend.database import SessionLocal, ensure_schema
from backend.routers import scoring


if __name__ == "__main__":

    # Create database tables if they do not exist.
    ensure_schema()

    # Open a database session.
    db = SessionLocal()

    try:

        # Select training source from command-line argument.
        # Default source is auto.
        source = (
            sys.argv[1]
            if len(sys.argv) > 1
            else "auto"
        )

        # Train and evaluate the lead scoring model.
        info = scoring.train(
            db,
            source=source
        )

    finally:

        # Always close database session.
        db.close()

    # Display model information.
    print(
        json.dumps(
            info,
            indent=2
        )
    )

    # Display accuracy evaluation.
    metrics = info["metrics"]

    print(
        f"\nAccuracy {metrics['accuracy']:.1%} "
        f"({metrics['evaluation']}) "
        f"vs target {metrics['target_accuracy']:.0%}: "
        f"{'PASS' if metrics['meets_target'] else 'FAIL'} "
        f"[trained on: {info['trained_on']}]"
    )
