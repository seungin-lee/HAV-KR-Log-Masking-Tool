# Makefile for HAV KR Log Masking Tool
# Supports building executables for multiple Linux distributions using containers

# Project configuration
PROJECT_NAME := HAV-KR-Log-Masking-Tool
VERSION := $(shell python3 -c "import sys; sys.path.insert(0, '.'); from app_info import AppInfo; print(AppInfo.APP_VERSION)")

# Container engine (podman or docker)
CONTAINER_ENGINE := podman

# Supported distributions
SUPPORTED_DISTS := rocky8 ubuntu20.04 ubuntu22.04

# Current distribution (default)
DEFAULT_DIST := rocky8

# Directories
DIST_DIR := dist
BUILD_DIR := build
CONTAINER_DIR := containers

# Default target
.PHONY: all
all: help

# Help target
.PHONY: help
help:
	@echo "HAV KR Log Masking Tool Build System"
	@echo ""
	@echo "Available targets:"
	@echo "  help                    Show this help message"
	@echo "  version                 Show current version"
	@echo "  clean                   Clean all build artifacts except container images and release"
	@echo "  clean-all               Do clean and remove release directory"
	@echo "  setup-venv              Set up Python virtual environment"
	@echo "  install-deps            Install Python dependencies"
	@echo ""
	@echo "Local build targets:"
	@echo "  build-local             Build executable locally"
	@echo ""
	@echo "Container build targets:"
	@echo "  build-container-<dist>  Build container for specific distribution"
	@echo "  build-<dist>            Build executable for specific distribution"
	@echo "  build-all               Build for all supported distributions"
	@echo ""
	@echo "Container management:"
	@echo "  list-containers         List available container images"
	@echo "  clean-containers        Remove all container images"
	@echo ""

	@echo ""
	@echo "Supported distributions: $(SUPPORTED_DISTS)"
	@echo "Default distribution: $(DEFAULT_DIST)"
	@echo "Current version: $(VERSION)"

# Show version
.PHONY: version
version:
	@echo "Current version: $(VERSION)"

# Clean targets
.PHONY: clean
clean:
	@echo "Cleaning build artifacts..."
	rm -rf $(DIST_DIR) $(BUILD_DIR) *.spec output_masking __pycache__
	rm -rf gui/__pycache__ gui/__init__.py
	rm -rf config/__pycache__ config/__init__.py  
	rm -rf logic/__pycache__ logic/__init__.py
	@echo "Clean completed"

.PHONY: clean-all
clean-all: clean
	rm -rf release
	@echo "Full clean completed"

# Python environment setup
.PHONY: setup-venv
setup-venv:
	@echo "Setting up Python virtual environment..."
	python3 -m venv .venv
	@echo "Virtual environment created. Activate with: source .venv/bin/activate"

.PHONY: install-deps
install-deps:
	@echo "Installing Python dependencies..."
	@if [ "$$VIRTUAL_ENV" = "" ]; then \
		echo "Activating virtual environment..."; \
		. .venv/bin/activate && pip install -r requirements.txt; \
	else \
		pip install -r requirements.txt; \
	fi
	@echo "Dependencies installed"

# Local build
.PHONY: build-local
build-local: install-deps
	@echo "Building executable locally..."
	@if [ "$$VIRTUAL_ENV" = "" ]; then \
		echo "Activating virtual environment..."; \
		. .venv/bin/activate && ./build_executable.sh; \
	else \
		./build_executable.sh; \
	fi



# Container management
.PHONY: list-containers
list-containers:
	@echo "Available container images:"
	@$(CONTAINER_ENGINE) images | grep -E "(rocky|ubuntu).*pyqt-builder" || echo "No container images found"

.PHONY: clean-containers
clean-containers:
	@echo "Removing container images..."
	@for dist in $(SUPPORTED_DISTS); do \
		image_name="$${dist}-pyqt-builder"; \
		if $(CONTAINER_ENGINE) image exists $$image_name 2>/dev/null; then \
			echo "Removing $$image_name..."; \
			$(CONTAINER_ENGINE) rmi $$image_name; \
		fi; \
	done
	@echo "Container cleanup completed"

# Container build rules (pattern rule for all distributions)
.PHONY: build-container-%
build-container-%:
	@dist=$*; \
	echo "Building container for $$dist..."; \
	if [ ! -f "$(CONTAINER_DIR)/Containerfile.$$dist" ]; then \
		echo "Error: $(CONTAINER_DIR)/Containerfile.$$dist not found"; \
		echo "Available distributions: $(SUPPORTED_DISTS)"; \
		exit 1; \
	fi; \
	$(CONTAINER_ENGINE) build -t "$${dist}-pyqt-builder" -f "$(CONTAINER_DIR)/Containerfile.$$dist" .; \
	echo "Container $$dist built successfully"

# Executable build rules (pattern rule for all distributions)  
.PHONY: build-%
build-%: 
	@dist=$*; \
	echo "Building executable for $$dist..."; \
	if ! echo "$(SUPPORTED_DISTS)" | grep -q "$$dist"; then \
		echo "Error: Unsupported distribution '$$dist'"; \
		echo "Supported distributions: $(SUPPORTED_DISTS)"; \
		exit 1; \
	fi; \
	$(MAKE) build-container-$$dist; \
	echo "Running build in $$dist container..."; \
	$(CONTAINER_ENGINE) run --rm \
		-v "$$(pwd):/workspace" \
		--workdir /workspace \
		"$${dist}-pyqt-builder" \
		bash -c "./build_executable.sh"; \
	if [ -f "$(DIST_DIR)/$(PROJECT_NAME)" ]; then \
		echo "Build completed for $$dist"; \
		ls -lh $(DIST_DIR)/$(PROJECT_NAME); \
	else \
		echo "Build failed for $$dist"; \
		exit 1; \
	fi

# Build all distributions
.PHONY: build-all
build-all:
	@echo "Building for all supported distributions..."
	@for dist in $(SUPPORTED_DISTS); do \
		echo "Building for $$dist..."; \
		$(MAKE) build-$$dist || { echo "Failed to build for $$dist"; exit 1; }; \
	done
	@echo "All builds completed"
	@echo "Release packages created in release/ directory"

# Quick build for default distribution
.PHONY: build
build: build-$(DEFAULT_DIST)

# Development shortcuts
.PHONY: dev-setup
dev-setup: setup-venv install-deps
	@echo "Development environment setup completed"



# Check if required tools are available
.PHONY: check-tools
check-tools:
	@echo "Checking required tools..."
	@command -v python3 >/dev/null 2>&1 || { echo "python3 is required but not installed."; exit 1; }
	@command -v $(CONTAINER_ENGINE) >/dev/null 2>&1 || { echo "$(CONTAINER_ENGINE) is required but not installed."; exit 1; }
	@echo "All required tools are available"