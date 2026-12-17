# Synthetic policy data for the initial workflow demonstration
policies = {
    "POL-001": {
        "active": True,
        "coverage": ["accident", "theft", "fire"]
    },
    "POL-002": {
        "active": True,
        "coverage": ["third_party"]
    }
}


def lookup_policy(policy_id):
    print("Step 1: Looking up policy")
    return policies.get(policy_id)


def check_coverage(policy, damage_type):
    print("Step 2: Checking coverage")

    if policy is None:
        return "Policy not found"

    if not policy["active"]:
        return "Policy inactive"

    if damage_type in policy["coverage"]:
        return "Covered"

    return "Not covered"


def fixed_workflow(policy_id, damage_type):
    print("\nStarting fixed workflow")

    policy = lookup_policy(policy_id)

    result = check_coverage(policy, damage_type)

    print("Step 3: Returning decision")

    return result