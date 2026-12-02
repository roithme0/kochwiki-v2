---
name: test-spec
description: Derive regression test cases from an approved production spec. Use for Test Spec assignments or direct requests to specify tests for an approved change.
---

# Test Spec

## Derive the cases

- Use the approved production spec, assigned scope, and repository guidance. Check existing contracts for expected behavior and supported interfaces for feasibility.
- Apply the [shared test design rules](../../references/test-design.md). Cover material outcomes, including failure, recovery, and compatibility where specified.
- Cite existing tests as candidates when they appear to exercise the same condition and verify the same outcome. Flag partial coverage or changed expectations. Test Delivery verifies coverage against the finished implementation and decides which tests to keep or change.
- Route unresolved behavior questions to the orchestrator, or to the user on a direct request. Record any affected criteria as gaps until resolved.

## Write and hand off

- Write the test spec in the target repository's `specs/` directory using the [template](assets/test-spec-template.md).
- Use stable case IDs for planning. Leave fixtures and test code to Test Delivery.
- End the assignment by returning the spec path and any unresolved coverage gaps or decisions.
