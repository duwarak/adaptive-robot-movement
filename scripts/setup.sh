#!/usr/bin/env bash
set -eu
python -m pip install -r requirements-tested.txt
python -m pip install --no-deps -e .
python -m adaptive_robot list
