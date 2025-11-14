#!/usr/bin/env python3
"""
Environment File Validation Utility for CredentialMate
This script validates environment files to ensure they're correctly configured
and don't contain common mistakes like localhost URLs in production configs.

Usage:
    python scripts/validate-env-files.py --env production
    python scripts/validate-env-files.py --env local
    python scripts/validate-env-files.py --check-all
"""

import argparse
import os
import re
import sys
from pathlib import Path
from typing import Dict, List, Set, Tuple
from urllib.parse import urlparse

# ANSI color codes
RED = "\033[0;31m"
GREEN = "\033[0;32m"
YELLOW = "\033[1;33m"
BLUE = "\033[0;34m"
CYAN = "\033[0;36m"
NC = "\033[0m"  # No Color


class ValidationResult:
    """Stores validation results."""

    def __init__(self):
        self.errors: List[str] = []
        self.warnings: List[str] = []
        self.info: List[str] = []

    def add_error(self, message: str):
        """Add a critical error."""
        self.errors.append(message)

    def add_warning(self, message: str):
        """Add a warning."""
        self.warnings.append(message)

    def add_info(self, message: str):
        """Add informational message."""
        self.info.append(message)

    def has_errors(self) -> bool:
        """Check if there are any errors."""
        return len(self.errors) > 0

    def has_warnings(self) -> bool:
        """Check if there are any warnings."""
        return len(self.warnings) > 0


class EnvFileValidator:
    """Validates environment configuration files."""

    def __init__(self, project_root: Path):
        self.project_root = project_root
        self.backend_dir = project_root / "backend"
        self.frontend_dir = project_root / "frontend"

    def parse_env_file(self, file_path: Path) -> Dict[str, str]:
        """Parse an environment file and return key-value pairs."""
        env_vars = {}

        if not file_path.exists():
            return env_vars

        with open(file_path, "r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()

                # Skip comments and empty lines
                if not line or line.startswith("#"):
                    continue

                # Handle export statements
                if line.startswith("export "):
                    line = line[7:]

                # Parse key=value
                if "=" in line:
                    key, value = line.split("=", 1)
                    env_vars[key.strip()] = value.strip().strip('"').strip("'")

        return env_vars

    def validate_url(self, url: str, var_name: str, expected_env: str) -> List[str]:
        """Validate a URL for the given environment."""
        issues = []

        try:
            parsed = urlparse(url)

            # Check for localhost in production
            if expected_env == "production":
                if "localhost" in parsed.netloc or "127.0.0.1" in parsed.netloc:
                    issues.append(
                        f"❌ CRITICAL: {var_name} contains localhost in production: {url}"
                    )

            # Check for production URLs in local development
            if expected_env == "local":
                if "credentialmate.com" in parsed.netloc:
                    issues.append(
                        f"⚠️  WARNING: {var_name} contains production URL in local config: {url}"
                    )

            # Validate scheme
            if expected_env == "production" and parsed.scheme != "https":
                issues.append(
                    f"⚠️  WARNING: {var_name} should use HTTPS in production: {url}"
                )

        except Exception as e:
            issues.append(f"❌ ERROR: Invalid URL format for {var_name}: {url} ({e})")

        return issues

    def validate_frontend_env(
        self, env_file: Path, expected_env: str
    ) -> ValidationResult:
        """Validate frontend environment file."""
        result = ValidationResult()

        if not env_file.exists():
            result.add_warning(f"Environment file not found: {env_file}")
            return result

        result.add_info(f"Checking: {env_file}")

        env_vars = self.parse_env_file(env_file)

        # Check required variables
        required_vars = ["NEXT_PUBLIC_API_URL"]

        for var in required_vars:
            if var not in env_vars:
                result.add_error(f"Missing required variable: {var}")
            else:
                value = env_vars[var]
                result.add_info(f"  {var}={value}")

                # Validate URL
                url_issues = self.validate_url(value, var, expected_env)
                for issue in url_issues:
                    if "CRITICAL" in issue:
                        result.add_error(issue)
                    else:
                        result.add_warning(issue)

        # Check for unexpected production URLs in .env.local
        if env_file.name == ".env.local" and "NEXT_PUBLIC_API_URL" in env_vars:
            api_url = env_vars["NEXT_PUBLIC_API_URL"]
            if "credentialmate.com" in api_url:
                result.add_warning(
                    f"⚠️  .env.local contains production URL: {api_url}"
                )
                result.add_warning(
                    "   Note: .env.local should NOT be used in production builds!"
                )

        return result

    def validate_backend_env(
        self, env_file: Path, expected_env: str
    ) -> ValidationResult:
        """Validate backend environment file."""
        result = ValidationResult()

        if not env_file.exists():
            result.add_warning(f"Environment file not found: {env_file}")
            return result

        result.add_info(f"Checking: {env_file}")

        env_vars = self.parse_env_file(env_file)

        # Check required variables
        required_vars = ["DATABASE_URL"]

        for var in required_vars:
            if var not in env_vars:
                result.add_error(f"Missing required variable: {var}")
            else:
                # Don't print full DATABASE_URL (contains credentials)
                result.add_info(f"  {var}=[REDACTED]")

                # Validate database URL
                db_url = env_vars[var]
                if expected_env == "production":
                    if "localhost" in db_url or "127.0.0.1" in db_url:
                        result.add_error(
                            "❌ CRITICAL: DATABASE_URL contains localhost in production"
                        )

        # Check for sensitive data
        sensitive_patterns = {
            "SECRET_KEY": r"^(secret|changeme|test|dev)$",
            "JWT_SECRET_KEY": r"^(secret|changeme|test|dev)$",
        }

        for var, pattern in sensitive_patterns.items():
            if var in env_vars:
                value = env_vars[var]
                if re.match(pattern, value, re.IGNORECASE):
                    if expected_env == "production":
                        result.add_error(
                            f"❌ CRITICAL: {var} uses weak/default value in production"
                        )
                    else:
                        result.add_warning(f"⚠️  {var} uses default value")

        return result

    def check_dockerignore(self) -> ValidationResult:
        """Check that .dockerignore files properly exclude .env files."""
        result = ValidationResult()

        dockerignore_files = [
            self.frontend_dir / ".dockerignore",
            self.backend_dir / ".dockerignore",
        ]

        for dockerignore in dockerignore_files:
            if not dockerignore.exists():
                result.add_warning(f"Missing: {dockerignore}")
                continue

            result.add_info(f"Checking: {dockerignore}")

            with open(dockerignore, "r") as f:
                content = f.read()

            # Check for .env patterns
            if ".env" not in content:
                result.add_error(
                    f"❌ CRITICAL: {dockerignore} does not exclude .env files!"
                )
                result.add_error(
                    "   This can lead to secrets being baked into Docker images!"
                )
            else:
                result.add_info("  ✅ .env files are excluded")

        return result

    def check_dockerfile_env_handling(self) -> ValidationResult:
        """Check that Dockerfiles use build arguments instead of copying .env files."""
        result = ValidationResult()

        # Check frontend Dockerfile
        frontend_dockerfile = self.frontend_dir / "Dockerfile.prod"

        if frontend_dockerfile.exists():
            result.add_info(f"Checking: {frontend_dockerfile}")

            with open(frontend_dockerfile, "r") as f:
                content = f.read()

            # Check for COPY .env
            if re.search(r"COPY.*\.env", content):
                result.add_error(
                    f"❌ CRITICAL: {frontend_dockerfile} copies .env files!"
                )
                result.add_error(
                    "   This will bake localhost URLs into production images!"
                )

            # Check for ARG directives
            if "ARG NEXT_PUBLIC_API_URL" in content:
                result.add_info("  ✅ Uses ARG for NEXT_PUBLIC_API_URL")

                # Extract default value
                match = re.search(r"ARG NEXT_PUBLIC_API_URL=(.+)", content)
                if match:
                    default_value = match.group(1)
                    result.add_info(f"  Default value: {default_value}")

                    if "localhost" in default_value:
                        result.add_error(
                            f"❌ CRITICAL: Default API URL contains localhost: {default_value}"
                        )
            else:
                result.add_warning(
                    "⚠️  Dockerfile doesn't use ARG for NEXT_PUBLIC_API_URL"
                )

        return result

    def validate_all(self, environment: str) -> ValidationResult:
        """Run all validations for the specified environment."""
        combined = ValidationResult()

        print(f"{CYAN}========================================{NC}")
        print(f"{CYAN}Environment File Validation{NC}")
        print(f"{CYAN}Target Environment: {environment}{NC}")
        print(f"{CYAN}========================================{NC}\n")

        # Frontend validation
        print(f"{BLUE}[1/4] Validating frontend environment...{NC}\n")

        if environment == "production":
            # Production should NOT use .env.local
            frontend_result = self.validate_frontend_env(
                self.frontend_dir / ".env.production", "production"
            )
        else:
            # Local development uses .env.local
            frontend_result = self.validate_frontend_env(
                self.frontend_dir / ".env.local", "local"
            )

        self._merge_results(combined, frontend_result)

        # Backend validation
        print(f"\n{BLUE}[2/4] Validating backend environment...{NC}\n")

        if environment == "production":
            backend_result = self.validate_backend_env(
                self.backend_dir / ".env.production", "production"
            )
        else:
            backend_result = self.validate_backend_env(
                self.backend_dir / ".env", "local"
            )

        self._merge_results(combined, backend_result)

        # Check .dockerignore
        print(f"\n{BLUE}[3/4] Checking .dockerignore files...{NC}\n")
        dockerignore_result = self.check_dockerignore()
        self._merge_results(combined, dockerignore_result)

        # Check Dockerfile env handling
        print(f"\n{BLUE}[4/4] Checking Dockerfile environment handling...{NC}\n")
        dockerfile_result = self.check_dockerfile_env_handling()
        self._merge_results(combined, dockerfile_result)

        return combined

    def _merge_results(self, target: ValidationResult, source: ValidationResult):
        """Merge source results into target."""
        target.errors.extend(source.errors)
        target.warnings.extend(source.warnings)
        target.info.extend(source.info)

    def print_results(self, result: ValidationResult):
        """Print validation results with colors."""
        # Print info messages
        for msg in result.info:
            if msg.startswith("✅"):
                print(f"{GREEN}{msg}{NC}")
            else:
                print(msg)

        # Print warnings
        for msg in result.warnings:
            print(f"{YELLOW}{msg}{NC}")

        # Print errors
        for msg in result.errors:
            print(f"{RED}{msg}{NC}")

        # Print summary
        print(f"\n{CYAN}========================================{NC}")
        print(f"{CYAN}Validation Summary{NC}")
        print(f"{CYAN}========================================{NC}")

        if result.has_errors():
            print(f"{RED}❌ Found {len(result.errors)} error(s){NC}")

        if result.has_warnings():
            print(f"{YELLOW}⚠️  Found {len(result.warnings)} warning(s){NC}")

        if not result.has_errors() and not result.has_warnings():
            print(f"{GREEN}✅ All validations passed!{NC}")
            print(f"{GREEN}✅ Environment configuration is correct{NC}")
        elif not result.has_errors():
            print(f"{YELLOW}⚠️  Validation passed with warnings{NC}")
            print(f"{YELLOW}   Review warnings above{NC}")
        else:
            print(f"{RED}❌ Validation failed!{NC}")
            print(f"{RED}   Fix errors before building Docker images{NC}")


def main():
    parser = argparse.ArgumentParser(
        description="Validate CredentialMate environment files"
    )
    parser.add_argument(
        "--env",
        choices=["local", "production"],
        help="Target environment to validate",
    )
    parser.add_argument(
        "--check-all",
        action="store_true",
        help="Check both local and production configurations",
    )

    args = parser.parse_args()

    if not args.env and not args.check_all:
        parser.error("Either --env or --check-all is required")

    # Determine project root (script is in scripts/ directory)
    script_dir = Path(__file__).resolve().parent
    project_root = script_dir.parent

    validator = EnvFileValidator(project_root)

    if args.check_all:
        # Validate both environments
        print(f"{BLUE}Validating LOCAL environment...{NC}\n")
        local_result = validator.validate_all("local")
        validator.print_results(local_result)

        print(f"\n{BLUE}Validating PRODUCTION environment...{NC}\n")
        prod_result = validator.validate_all("production")
        validator.print_results(prod_result)

        # Exit with error if either failed
        if local_result.has_errors() or prod_result.has_errors():
            sys.exit(1)
    else:
        result = validator.validate_all(args.env)
        validator.print_results(result)

        if result.has_errors():
            sys.exit(1)

    sys.exit(0)


if __name__ == "__main__":
    main()
