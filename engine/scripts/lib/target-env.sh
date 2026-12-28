# Sourced by the gates and install-target-deps.sh: the environment nl-shell's tests run in.
#
# It is separate from the instance's .venv (the nl-shell-pdca CLI), so two bashwalker
# versions can sit side by side. BASHWALKER replaces the version nl-shell's pyproject.toml
# pins: it is ahead of that pin until nl-shell#321 merges. pdca.toml names the same path.
# TARGET_ROOT must be set to the instance root.
BASHWALKER="0.3.0"
TARGET_VENV="$TARGET_ROOT/.venv-bashwalker-$BASHWALKER"
TARGET_PY="$TARGET_VENV/bin/python3"
