"""Test runner script for SCRUM-107 handshake implementation tests."""

import subprocess
import sys


def run_all_tests():
    """Run all tests with coverage report."""
    print("=" * 70)
    print("SCRUM-107 HANDSHAKE IMPLEMENTATION - TEST SUITE")
    print("=" * 70)
    print()
    
    # Run with coverage
    cmd = [
        sys.executable,
        "-m",
        "pytest",
        "tests/",
        "-v",
        "--cov=utilities",
        "--cov=ws_client",
        "--cov-report=term-missing",
        "--cov-report=html",
        "--tb=short",
    ]
    
    result = subprocess.run(cmd, cwd=".")
    return result.returncode


def run_unit_tests():
    """Run unit tests only."""
    print("Running unit tests...")
    cmd = [
        sys.executable,
        "-m",
        "pytest",
        "tests/test_utilities.py",
        "tests/test_ws_client.py",
        "-v",
        "--tb=short",
    ]
    result = subprocess.run(cmd, cwd=".")
    return result.returncode


def run_integration_tests():
    """Run integration tests only."""
    print("Running integration tests...")
    cmd = [
        sys.executable,
        "-m",
        "pytest",
        "tests/test_integration.py",
        "-v",
        "--tb=short",
    ]
    result = subprocess.run(cmd, cwd=".")
    return result.returncode


def run_ui_tests():
    """Run UI tests only."""
    print("Running UI tests...")
    cmd = [
        sys.executable,
        "-m",
        "pytest",
        "tests/test_ui.py",
        "-v",
        "--tb=short",
    ]
    result = subprocess.run(cmd, cwd=".")
    return result.returncode


if __name__ == "__main__":
    if len(sys.argv) > 1:
        test_type = sys.argv[1].lower()
        if test_type == "unit":
            sys.exit(run_unit_tests())
        elif test_type == "integration":
            sys.exit(run_integration_tests())
        elif test_type == "ui":
            sys.exit(run_ui_tests())
        elif test_type == "all":
            sys.exit(run_all_tests())
        else:
            print("Usage: python run_tests.py [unit|integration|ui|all]")
            sys.exit(1)
    else:
        sys.exit(run_all_tests())
