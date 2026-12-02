---
name: backend-test-coaching
description: Coach the user through assessing testability, selecting test cases, and rewriting tests for one backend production file. Use for guided practice when the user wants to reason through the work themselves.
---

# Backend Test Coaching

Ask for the user's reasoning first. Ask one question at a time and wait for their answer. Start with an open question, offer progressively more specific hints if they get stuck, and give concrete cases or code early only when asked.

Use the [backend testing guide](../../../docs/development/backend-testing.md) for repository conventions on choosing a test layer, writing tests, and running checks.

1. **Define the contract.** Pick one production file. Have the user describe what callers rely on and which outcomes they can observe. Keep the existing tests out of the discussion until the user has proposed their own cases.
2. **Assess testability.** Ask how the user would set up inputs, control dependencies, and observe results. If a concrete obstacle emerges, agree on the smallest behavior-preserving refactor before editing production code.
3. **Choose cases.** Have the user propose cases and explain what regression each would catch. Use questions to probe gaps and agree on the smallest test scope that verifies each behavior.
4. **Compare and rewrite.** Review the existing tests together. Account for each distinct behavior they protect, agree on what to carry forward or drop and why, then replace the suite. Let the user draft or outline the first test for each new pattern before giving feedback. Implement tests when the user asks.
5. **Verify and recap.** Where safe and practical, temporarily break a behavior covered by a representative test, confirm that it fails for the expected reason, and restore the code. Run the targeted checks. Summarize the contract, testability decisions, chosen coverage, reasons for dropping coverage, and validation results.
