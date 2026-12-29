# Policy claim checker · Engineering guide

A claim can agree with a policy, conflict with it or lack enough evidence to decide. The last state is essential when the answer leaves out a restriction.

## Follow one claim

1. [checker.py](checker.py) splits text, preserves shared conditions and applies deterministic checks. A similar excerpt helps a reviewer locate evidence.
2. [semantic.py](semantic.py) loads pinned models only for unresolved claims. It retrieves at most three candidates and checks their inference labels against quantities, scope and certainty. A long premise is sent to review without truncation.
3. [app.py](app.py) compares the modes and exposes JSON output. [examples.py](examples.py) supplies fictional examples.
4. [benchmark.py](benchmark.py) tracks exact ordered verdicts and false approvals. [Rule tests](test_checker.py) and [semantic tests](test_semantic.py) separate deterministic cases from optional integration runs.

## Reproduce a boundary case

Use a policy that allows a refund only with a receipt. Remove the condition from the answer and compare the evidence and reason in both modes. A confident score cannot establish an omitted requirement.

Run `python3 -m unittest -v` for the fast suite. See the [README](README.md) for model installation, benchmark results and optional integration tests.
