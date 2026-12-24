
"""
SalesGenie AI - Milestone 2
Lead Scoring Model Training Script

This script trains the lead scoring model
using the existing scoring.py module.
"""

import json
import sys
from pathlib import Path

# Add backend folder to Python import path.
BACKEND_DIR = Path(__file__).resolve().parents[1]

sys.path.insert(
    0,
    str(BACKEND_DIR)
)

from backend.database import SessionLocal, ensure_schema
from backend.routers import scoring


def train_model():

    """Train and save the SalesGenie lead scoring model."""

    print("=" * 55)
    print("SALESGenie AI - LEAD SCORING MODEL TRAINING")
    print("=" * 55)

    # Select training source.
    # Options: auto, crm, synthetic
    source = (
        sys.argv[1]
        if len(sys.argv) > 1
        else "auto"
    )

    if source not in ("auto", "crm", "synthetic"):
        raise ValueError(
            "Choose auto, crm or synthetic."
        )

    # Initialize database tables.
    ensure_schema()

    # Create database session.
    db = SessionLocal()

    try:

        print("\nTraining source:", source)

        # Train the model.
        result = scoring.train(
            db,
            source=source
        )

        print("\nMODEL TRAINING COMPLETED")

        print(
            json.dumps(
                result,
                indent=4
            )
        )

        metrics = result["metrics"]

        print("\nMODEL PERFORMANCE")
        print("-" * 40)

        print(
            "Algorithm:",
            result["algorithm"]
        )

        print(
            "Accuracy:",
            f"{metrics['accuracy']:.2%}"
        )

        print(
            "Precision:",
            metrics.get("precision", "N/A")
        )

        print(
            "Recall:",
            metrics.get("recall", "N/A")
        )

        print(
            "F1 Score:",
            metrics.get("f1", "N/A")
        )

        print(
            "ROC AUC:",
            metrics.get("roc_auc", "N/A")
        )

        print(
            "Training source:",
            result["trained_on"]
        )

        print(
            "Meets 85% target:",
            "YES" if metrics["meets_target"] else "NO"
        )

        print("\nModel saved successfully.")

    finally:

        # Close database connection.
        db.close()


if __name__ == "__main__":
    train_model()
