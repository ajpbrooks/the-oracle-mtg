# Oracle MTG — Pre-merge verification targets
#
# Run `make verify` before any phase --no-ff merge to master.
# This is the unskippable gate from Phase 10b-A (D-1).
#
# Usage:
#   make verify           # check committed HEAD (standard pre-merge gate)
#   make verify REF=abc123   # check a specific ref
#   make verify-teeth     # teeth test: run against pre-remediation ref to confirm FAIL
#   make verify-gitignore # gitignore guard test
#
# Exit codes: 0 = all checks pass, 1 = any check failed.
# The --no-ff merge should only proceed if `make verify` exits 0.

REF ?= HEAD
TEETH_REF ?= 8f6daea

.PHONY: verify verify-teeth verify-gitignore

verify:
	@echo "=== Pre-merge acceptance check against committed ref '$(REF)' ==="
	python -m profiler.validate_acceptance --committed $(REF)

verify-teeth:
	@echo "=== Teeth test: expect FAIL at pre-remediation ref '$(TEETH_REF)' ==="
	python -m profiler.validate_acceptance --committed $(TEETH_REF); \
	  if [ $$? -eq 0 ]; then \
	    echo "TEETH TEST FAILED: checker returned PASS on broken ref — gate has no teeth"; \
	    exit 1; \
	  else \
	    echo "TEETH TEST PASS: checker correctly returned FAIL on broken ref"; \
	  fi

verify-gitignore:
	@echo "=== Gitignore guard test ==="
	python tests/test_gitignore_guard.py
