#!/usr/bin/env bash
# Render.com build script for CircuLytix backend
set -o errexit

pip install --upgrade pip
pip install -r requirements.txt

# Train ML model during build (persisted to disk for runtime)
echo "Training XGBoost model..."
python -m app.ml.train_xgboost
echo "Build complete!"
