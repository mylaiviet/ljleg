"""
Test to verify Blueshift admins have delegation access to all providers.

This test verifies that after running the seed script, each Blueshift admin
has delegation relationships to all providers in the database.
"""

import sys
from pathlib import Path

# Add backend to path
sys.path.insert(0, str(Path(__file__).parent))

from app.core.database import SessionLocal
from app.models.user import User, UserRole
from app.models.delegation import Delegation


def test_admin_provider_access():
    """Test that all Blueshift admins have access to all providers."""
    db = SessionLocal()

    try:
        # Get all admins
        admins = db.query(User).filter(User.role == UserRole.ADMIN).all()
        print(f"\n{'='*70}")
        print(f"TESTING ADMIN-PROVIDER ACCESS")
        print(f"{'='*70}\n")
        print(f"Found {len(admins)} admin users:")
        for admin in admins:
            print(f"  - {admin.email}")

        # Get all providers
        providers = db.query(User).filter(User.role == UserRole.PROVIDER).all()
        print(f"\nFound {len(providers)} provider users")

        # Check delegations for each admin
        all_tests_passed = True
        for admin in admins:
            delegations = db.query(Delegation).filter(
                Delegation.delegate_email == admin.email
            ).all()

            provider_ids_with_access = {d.provider_id for d in delegations}
            all_provider_ids = {p.id for p in providers}

            has_access_to_all = provider_ids_with_access == all_provider_ids

            status = "PASS" if has_access_to_all else "FAIL"
            print(f"\n[{status}] {admin.email}:")
            print(f"  Expected access to: {len(providers)} providers")
            print(f"  Has access to: {len(delegations)} providers")

            if has_access_to_all:
                # Check permissions
                sample_delegation = delegations[0] if delegations else None
                if sample_delegation:
                    print(f"  Permissions: {', '.join(sample_delegation.permissions)}")
            else:
                all_tests_passed = False
                missing_count = len(all_provider_ids - provider_ids_with_access)
                print(f"  WARNING: Missing access to {missing_count} providers!")

        print(f"\n{'='*70}")
        if all_tests_passed:
            print("ALL TESTS PASSED")
            print("All Blueshift admins have access to all providers!")
        else:
            print("TESTS FAILED")
            print("Some admins are missing provider access.")
            print("Run: python -m app.scripts.seed_users_admins")
        print(f"{'='*70}\n")

        return all_tests_passed

    finally:
        db.close()


if __name__ == "__main__":
    success = test_admin_provider_access()
    sys.exit(0 if success else 1)
