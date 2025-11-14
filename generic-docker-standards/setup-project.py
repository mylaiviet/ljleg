#!/usr/bin/env python3
"""
Generic Docker Standards - Project Setup Script

This script configures the Docker build toolkit for a new project by:
1. Reading docker-build-config.yaml
2. Generating documentation from templates
3. Copying scripts to project scripts/ folder
4. Validating the configuration

Usage:
    python setup-project.py
    python setup-project.py --config custom-config.yaml
    python setup-project.py --dry-run  # Preview changes without making them
"""

import argparse
import os
import re
import shutil
import sys
from datetime import datetime
from pathlib import Path
from typing import Dict, Any

try:
    import yaml
except ImportError:
    print("ERROR: PyYAML is required. Install with: pip install pyyaml")
    sys.exit(1)

# ANSI colors
GREEN = "\033[0;32m"
BLUE = "\033[0;34m"
YELLOW = "\033[1;33m"
RED = "\033[0;31m"
NC = "\033[0m"  # No Color


class ProjectSetup:
    """Setup Docker build toolkit for a project."""

    def __init__(self, config_path: Path, dry_run: bool = False):
        self.config_path = config_path
        self.dry_run = dry_run
        self.toolkit_dir = Path(__file__).parent
        self.project_root = self.config_path.parent

        # Load configuration
        with open(config_path, "r") as f:
            self.config = yaml.safe_load(f)

    def print_header(self, message: str):
        """Print a section header."""
        print(f"\n{BLUE}{'=' * 60}{NC}")
        print(f"{BLUE}{message}{NC}")
        print(f"{BLUE}{'=' * 60}{NC}\n")

    def print_success(self, message: str):
        """Print success message."""
        print(f"{GREEN}✅ {message}{NC}")

    def print_warning(self, message: str):
        """Print warning message."""
        print(f"{YELLOW}⚠️  {message}{NC}")

    def print_error(self, message: str):
        """Print error message."""
        print(f"{RED}❌ {message}{NC}")

    def replace_variables(self, content: str, extra_vars: Dict[str, str] = None) -> str:
        """Replace template variables with values from config."""
        variables = {
            "project_name": self.config["project"]["name"],
            "production_url": self.config["project"]["production_url"],
            "staging_url": self.config["project"].get("staging_url", ""),
            "backend_port": self.config["project"]["ports"]["backend"],
            "frontend_port": self.config["project"]["ports"]["frontend"],
            "backend_image": self.config["images"]["backend"]["name"],
            "frontend_image": self.config["images"]["frontend"]["name"],
            "timestamp": datetime.now().strftime("%Y%m%d-%H%M%S"),
        }

        if extra_vars:
            variables.update(extra_vars)

        # Replace {{ variable }} patterns
        for key, value in variables.items():
            content = content.replace(f"{{{{ {key} }}}}", str(value))

        return content

    def validate_config(self) -> bool:
        """Validate the configuration file."""
        self.print_header("Validating Configuration")

        errors = []
        warnings = []

        # Check required top-level keys
        required_keys = ["project", "images", "validation", "build"]
        for key in required_keys:
            if key not in self.config:
                errors.append(f"Missing required key: {key}")

        # Validate project section
        if "project" in self.config:
            if "name" not in self.config["project"]:
                errors.append("Missing project.name")
            if "production_url" not in self.config["project"]:
                errors.append("Missing project.production_url")

        # Validate images
        if "images" in self.config:
            for image_name, image_config in self.config["images"].items():
                if not image_config.get("enabled", True):
                    continue

                required_image_keys = ["name", "dockerfile", "context"]
                for key in required_image_keys:
                    if key not in image_config:
                        errors.append(f"Missing {image_name}.{key}")

                # Check Dockerfile exists
                dockerfile_path = self.project_root / image_config.get("dockerfile", "")
                if not dockerfile_path.exists():
                    warnings.append(f"Dockerfile not found: {dockerfile_path}")

        # Print results
        if errors:
            for error in errors:
                self.print_error(error)
            return False

        if warnings:
            for warning in warnings:
                self.print_warning(warning)

        self.print_success("Configuration validated successfully")
        return True

    def copy_scripts(self):
        """Copy build scripts to project scripts/ folder."""
        self.print_header("Copying Build Scripts")

        scripts_dir = self.project_root / "scripts"
        scripts_dir.mkdir(exist_ok=True)

        script_files = [
            "scripts/validate-docker-build.py",
            "scripts/build-from-config.sh",
            "scripts/verify-docker-image.py",
        ]

        for script_file in script_files:
            source = self.toolkit_dir / script_file
            if not source.exists():
                self.print_warning(f"Script not found: {source}")
                continue

            dest = scripts_dir / source.name

            if self.dry_run:
                self.print_success(f"Would copy: {source.name} → {dest}")
            else:
                shutil.copy2(source, dest)
                # Make executable on Unix
                if os.name != "nt":
                    os.chmod(dest, 0o755)
                self.print_success(f"Copied: {source.name} → {dest}")

    def generate_documentation(self):
        """Generate documentation from templates."""
        self.print_header("Generating Documentation")

        if "documentation" not in self.config:
            self.print_warning("No documentation config found, skipping")
            return

        doc_config = self.config["documentation"]
        if not doc_config.get("auto_generate", {}).get("enabled", False):
            self.print_warning("Documentation auto-generation disabled")
            return

        templates = doc_config.get("auto_generate", {}).get("templates", [])

        for template_config in templates:
            template_path = self.toolkit_dir / template_config["template"]
            output_path = self.project_root / template_config["output"]

            if not template_path.exists():
                self.print_warning(f"Template not found: {template_path}")
                continue

            # Read template
            with open(template_path, "r", encoding="utf-8") as f:
                content = f.read()

            # Replace variables
            content = self.replace_variables(content)

            # Write output
            if self.dry_run:
                self.print_success(
                    f"Would generate: {template_config['name']} → {output_path}"
                )
            else:
                output_path.parent.mkdir(parents=True, exist_ok=True)
                with open(output_path, "w", encoding="utf-8") as f:
                    f.write(content)
                self.print_success(
                    f"Generated: {template_config['name']} → {output_path}"
                )

    def create_dockerignore(self):
        """Create .dockerignore files if they don't exist."""
        self.print_header("Checking .dockerignore Files")

        # Backend .dockerignore
        if self.config["images"]["backend"].get("enabled", True):
            backend_context = (
                self.project_root / self.config["images"]["backend"]["context"]
            )
            backend_dockerignore = backend_context / ".dockerignore"

            if not backend_dockerignore.exists():
                template = self.toolkit_dir / "templates" / "dockerignore.backend.template"
                if template.exists():
                    if self.dry_run:
                        self.print_success(
                            f"Would create: {backend_dockerignore.relative_to(self.project_root)}"
                        )
                    else:
                        shutil.copy2(template, backend_dockerignore)
                        self.print_success(
                            f"Created: {backend_dockerignore.relative_to(self.project_root)}"
                        )
            else:
                self.print_success(
                    f"Exists: {backend_dockerignore.relative_to(self.project_root)}"
                )

        # Frontend .dockerignore
        if self.config["images"]["frontend"].get("enabled", True):
            frontend_context = (
                self.project_root / self.config["images"]["frontend"]["context"]
            )
            frontend_dockerignore = frontend_context / ".dockerignore"

            if not frontend_dockerignore.exists():
                template = (
                    self.toolkit_dir / "templates" / "dockerignore.frontend.template"
                )
                if template.exists():
                    if self.dry_run:
                        self.print_success(
                            f"Would create: {frontend_dockerignore.relative_to(self.project_root)}"
                        )
                    else:
                        shutil.copy2(template, frontend_dockerignore)
                        self.print_success(
                            f"Created: {frontend_dockerignore.relative_to(self.project_root)}"
                        )
            else:
                self.print_success(
                    f"Exists: {frontend_dockerignore.relative_to(self.project_root)}"
                )

    def print_next_steps(self):
        """Print next steps for the user."""
        self.print_header("Setup Complete!")

        print("Next steps:\n")
        print("1. Review generated documentation:")
        if "documentation" in self.config:
            for template in (
                self.config["documentation"].get("auto_generate", {}).get("templates", [])
            ):
                output_path = self.project_root / template["output"]
                print(f"   - {output_path.relative_to(self.project_root)}")

        print("\n2. Validate your Docker setup:")
        print(
            f"   python scripts/validate-docker-build.py --config {self.config_path.name} --env local"
        )

        print("\n3. Build your first image:")
        print(f"   ./scripts/build-from-config.sh {self.config_path.name} local")

        print("\n4. Review and customize:")
        print("   - Dockerfiles (add project-specific dependencies)")
        print("   - docker-compose.prod.yml (configure services)")
        print("   - CI/CD workflows (integrate validation scripts)")

        print(f"\n{GREEN}🎉 Docker build toolkit configured successfully!{NC}\n")

    def run(self):
        """Run the full setup process."""
        print(f"\n{BLUE}{'=' * 60}{NC}")
        print(f"{BLUE}Docker Build Toolkit - Project Setup{NC}")
        print(f"{BLUE}Project: {self.config['project']['name']}{NC}")
        if self.dry_run:
            print(f"{YELLOW}DRY RUN MODE - No changes will be made{NC}")
        print(f"{BLUE}{'=' * 60}{NC}\n")

        # Validate configuration
        if not self.validate_config():
            self.print_error("Configuration validation failed!")
            return 1

        # Copy scripts
        self.copy_scripts()

        # Generate documentation
        self.generate_documentation()

        # Create .dockerignore files
        self.create_dockerignore()

        # Print next steps
        if not self.dry_run:
            self.print_next_steps()
        else:
            print(f"\n{YELLOW}DRY RUN - Review changes above, then run without --dry-run{NC}\n")

        return 0


def main():
    parser = argparse.ArgumentParser(
        description="Setup Docker build toolkit for a project"
    )
    parser.add_argument(
        "--config",
        type=Path,
        default="docker-build-config.yaml",
        help="Path to configuration file (default: docker-build-config.yaml)",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Preview changes without making them",
    )

    args = parser.parse_args()

    # Validate config file exists
    if not args.config.exists():
        print(f"{RED}❌ Configuration file not found: {args.config}{NC}")
        print(f"\nCreate one by copying the template:")
        print(
            f"  cp generic-docker-standards/docker-build-config.yaml {args.config}"
        )
        return 1

    # Run setup
    setup = ProjectSetup(args.config, dry_run=args.dry_run)
    return setup.run()


if __name__ == "__main__":
    sys.exit(main())
