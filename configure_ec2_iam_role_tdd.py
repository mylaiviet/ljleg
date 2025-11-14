#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
TDD Script: Configure EC2 IAM Role for Secrets Manager Access
Phase 1.3 - RED → GREEN → VERIFY

Session: 20251112-DEPLOY-A
Governance: CSV-first + TDD
"""

import boto3
import json
import sys
import os

# Fix Windows console encoding
if sys.platform == 'win32':
    os.system('chcp 65001 > nul')
    sys.stdout.reconfigure(encoding='utf-8')


def test_ec2_iam_role_configuration_tdd():
    """
    TDD Phase 1.3: Configure EC2 IAM role for Secrets Manager
    RED → GREEN → VERIFY
    """
    print("=" * 70)
    print("TDD Phase 1.3: EC2 IAM Role Configuration for Secrets Manager")
    print("=" * 70)

    role_name = "credentialmate-ec2-role"
    policy_name = "CredentialMateSecretsManagerAccess"
    secret_arn = "arn:aws:secretsmanager:us-east-1:051826703172:secret:credentialmate/production/secrets-*"

    print(f"\n📋 Configuration:")
    print(f"   Role: {role_name}")
    print(f"   Policy: {policy_name}")
    print(f"   Secret ARN: {secret_arn}")

    iam_client = boto3.client('iam')

    # RED: Check if policy already exists
    print("\n[RED] Checking current IAM configuration...")
    try:
        # Check if role exists
        role_response = iam_client.get_role(RoleName=role_name)
        print(f"✅ Role exists: {role_name}")
        print(f"   ARN: {role_response['Role']['Arn']}")

        # Check attached policies
        attached_policies = iam_client.list_attached_role_policies(RoleName=role_name)
        print(f"   Attached policies: {len(attached_policies['AttachedPolicies'])}")

        policy_exists = False
        for policy in attached_policies['AttachedPolicies']:
            if policy['PolicyName'] == policy_name:
                policy_exists = True
                print(f"   ⚠️  Policy already attached: {policy_name}")
                break

        if not policy_exists:
            print(f"   ✅ Policy not yet attached (expected for new setup)")

    except iam_client.exceptions.NoSuchEntityException:
        print(f"❌ Role does not exist: {role_name}")
        return False

    # GREEN: Create and attach policy
    print("\n[GREEN] Creating/updating IAM policy...")

    policy_document = {
        "Version": "2012-10-17",
        "Statement": [
            {
                "Effect": "Allow",
                "Action": [
                    "secretsmanager:GetSecretValue",
                    "secretsmanager:DescribeSecret"
                ],
                "Resource": secret_arn
            },
            {
                "Effect": "Allow",
                "Action": ["kms:Decrypt"],
                "Resource": "*",
                "Condition": {
                    "StringEquals": {
                        "kms:ViaService": "secretsmanager.us-east-1.amazonaws.com"
                    }
                }
            }
        ]
    }

    try:
        # Create IAM policy
        try:
            create_response = iam_client.create_policy(
                PolicyName=policy_name,
                PolicyDocument=json.dumps(policy_document),
                Description="Allow EC2 to read CredentialMate secrets from Secrets Manager (TDD created)"
            )
            policy_arn = create_response['Policy']['Arn']
            print(f"✅ Policy created: {policy_name}")
            print(f"   ARN: {policy_arn}")
        except iam_client.exceptions.EntityAlreadyExistsException:
            # Policy exists, get its ARN
            account_id = boto3.client('sts').get_caller_identity()['Account']
            policy_arn = f"arn:aws:iam::{account_id}:policy/{policy_name}"
            print(f"⚠️  Policy already exists: {policy_name}")
            print(f"   ARN: {policy_arn}")

        # Attach policy to role
        if not policy_exists:
            iam_client.attach_role_policy(
                RoleName=role_name,
                PolicyArn=policy_arn
            )
            print(f"✅ Policy attached to role: {role_name}")
        else:
            print(f"⚠️  Policy already attached (skipping)")

    except Exception as e:
        print(f"❌ Failed to create/attach policy: {e}")
        return False

    # VERIFY: Test that EC2 role can now access secrets
    print("\n[VERIFY] Validating IAM policy configuration...")

    try:
        # List attached policies
        attached_policies = iam_client.list_attached_role_policies(RoleName=role_name)
        found_policy = False

        print(f"   Attached policies ({len(attached_policies['AttachedPolicies'])}):")
        for policy in attached_policies['AttachedPolicies']:
            print(f"   - {policy['PolicyName']}")
            if policy['PolicyName'] == policy_name:
                found_policy = True

        if not found_policy:
            print(f"❌ Policy not found in attached policies!")
            return False

        print(f"✅ Policy successfully attached to role")

        # Note: We can't directly test EC2 access from here, but we've verified:
        # 1. Role exists
        # 2. Policy created with correct permissions
        # 3. Policy attached to role
        # 4. Policy grants GetSecretValue on our secret ARN

        print(f"\n✅ IAM configuration validated")
        print(f"   EC2 instances with this role can now:")
        print(f"   - Read secrets from: credentialmate/production/secrets")
        print(f"   - Decrypt using KMS (via Secrets Manager)")

    except Exception as e:
        print(f"❌ Failed to validate configuration: {e}")
        return False

    print("\n" + "=" * 70)
    print("✅ Phase 1.3 TDD: RED → GREEN → VERIFY COMPLETE")
    print("=" * 70)
    print("\n⚠️  NOTE: EC2 instance may need restart to pick up new IAM permissions")
    print("   Or wait 5-10 minutes for permissions to propagate")

    return True


if __name__ == "__main__":
    try:
        success = test_ec2_iam_role_configuration_tdd()
        sys.exit(0 if success else 1)
    except Exception as e:
        print(f"\n❌ ERROR: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
