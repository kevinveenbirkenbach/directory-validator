.PHONY: test install help

help:
	@echo "Available targets:"
	@echo "  make test     - Run unit tests"
	@echo "  make install  - Show installation instructions"

test:
	@echo ">> Running tests"
	@PYTHONPATH=src python3 -m unittest -v

install:
	@echo ">> Installation instructions:"
	@echo "   Local install (editable):"
	@echo "     python3 -m pip install -e ."
	@echo "   Then run:"
	@echo "     dirval --help"
	@echo ""
	@echo "   Or install via pkgmgr (if available in your ecosystem):"
	@echo "     pkgmgr install dirval"
