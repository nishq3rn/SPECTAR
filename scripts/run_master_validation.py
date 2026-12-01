#!/usr/bin/env python3
"""
PROJECT SPECTAR - Master System Verification & Validation Test Runner
Orchestrates the entire multi-tier test campaign across:
1. Python unit, component, physics, and ML test suites via pytest
2. Frontend-backend TypeScript contract tests via node
3. Real-time REST API latency benchmarks
4. Digital twin ODE solver throughput validation
5. Voice assistant NLP and two-phase commit safety tests
"""

import sys
import os
import subprocess
import time

def run_step(step_name: str, cmd: list) -> bool:
    print(f"\n{'='*70}")
    print(f"RUNNING: {step_name}")
    print(f"COMMAND: {' '.join(cmd)}")
    print(f"{'='*70}")
    t0 = time.perf_counter()
    res = subprocess.run(cmd)
    t1 = time.perf_counter()
    dur = round(t1 - t0, 2)
    
    if res.returncode == 0:
        print(f"--> [PASSED] {step_name} completed in {dur}s")
        return True
    else:
        print(f"--> [FAILED] {step_name} exited with error code {res.returncode}")
        return False

def main():
    print("=" * 70)
    print("PROJECT SPECTAR - MASTER VALIDATION & VERIFICATION PIPELINE")
    print(f"Root Directory: {os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))}")
    print("=" * 70)

    successes = []

    # 1. Full Pytest Regression Suite
    s1 = run_step(
        "Python Master Regression Suite (264 Tests)",
        [sys.executable, "-m", "pytest", "tests/", "-q"]
    )
    successes.append(("Pytest Master Suite", s1))

    # 2. Frontend Contract Validation
    s2 = run_step(
        "Frontend-Backend Contract & Schema Validation",
        ["node", "frontend/tests/test_frontend_contracts.mjs"]
    )
    successes.append(("Frontend Contracts", s2))

    # 3. Comprehensive Benchmark & Scenario Validation
    s3 = run_step(
        "System Benchmarks, Physics Checks & End-to-End Scenarios",
        [sys.executable, "scripts/run_phase13_benchmarks.py"]
    )
    successes.append(("System Benchmarks", s3))

    # Summary
    print("\n" + "=" * 70)
    print("FINAL VALIDATION SUMMARY:")
    print("=" * 70)
    all_ok = True
    for name, ok in successes:
        status_str = "PASSED" if ok else "FAILED"
        print(f"  {name:<45} : [{status_str}]")
        if not ok:
            all_ok = False

    print("=" * 70)
    if all_ok:
        print("ALL VALIDATION GATES PASSED (100% SUCCESS) - PROTOTYPE VERIFIED")
        sys.exit(0)
    else:
        print("VALIDATION GATES FAILED - INSPECT LOGS")
        sys.exit(1)

if __name__ == "__main__":
    main()
