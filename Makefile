.PHONY: backend backend-dev ios-open

# Backend (local dev)
backend:
	cd backend && uv run uvicorn app.main:app --host 0.0.0.0 --port 8080 --reload

# Install backend deps
backend-install:
	cd backend && uv sync

# Open Xcode project
ios-open:
	open ios/AppleDJing.xcodeproj

# Format Python
fmt:
	cd backend && uv run ruff format .

# Lint Python
lint:
	cd backend && uv run ruff check .
