#!/usr/bin/env python3
"""
Quick test runner for Title Chain Automation System

This script provides an easy way to run different types of tests.
"""

import sys
import subprocess
import argparse
from pathlib import Path


def run_command(cmd, description):
    """Run a command and print results"""
    print(f"\n{'='*70}")
    print(f"  {description}")
    print(f"{'='*70}\n")
    
    result = subprocess.run(cmd, shell=True)
    
    if result.returncode != 0:
        print(f"\n❌ {description} FAILED")
        return False
    else:
        print(f"\n✅ {description} PASSED")
        return True


def run_unit_tests(verbose=False):
    """Run unit tests"""
    cmd = "pytest tests/ -v" if verbose else "pytest tests/"
    return run_command(cmd, "Unit Tests")


def run_integration_tests(verbose=False):
    """Run integration tests"""
    cmd = "pytest tests/ -m integration -v" if verbose else "pytest tests/ -m integration"
    return run_command(cmd, "Integration Tests")


def run_performance_tests():
    """Run performance tests"""
    return run_command("python run_performance_tests.py", "Performance Tests")


def run_with_coverage():
    """Run tests with coverage report"""
    cmd = "pytest tests/ --cov=src --cov-report=html --cov-report=term"
    return run_command(cmd, "Tests with Coverage")


def run_specific_test(test_path, verbose=False):
    """Run a specific test file or test"""
    cmd = f"pytest {test_path} -v" if verbose else f"pytest {test_path}"
    return run_command(cmd, f"Test: {test_path}")


def run_health_check():
    """Run quick health check tests"""
    return run_command("pytest tests/test_health.py -v", "Health Check Tests")


def main():
    parser = argparse.ArgumentParser(
        description="Test runner for Title Chain Automation System",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python run_tests.py --all              # Run all tests
  python run_tests.py --unit             # Run unit tests only
  python run_tests.py --integration      # Run integration tests
  python run_tests.py --performance      # Run performance tests
  python run_tests.py --coverage         # Run with coverage report
  python run_tests.py --health           # Quick health check
  python run_tests.py --test tests/test_health.py  # Run specific test
        """
    )
    
    parser.add_argument('--all', action='store_true', help='Run all tests')
    parser.add_argument('--unit', action='store_true', help='Run unit tests')
    parser.add_argument('--integration', action='store_true', help='Run integration tests')
    parser.add_argument('--performance', action='store_true', help='Run performance tests')
    parser.add_argument('--coverage', action='store_true', help='Run tests with coverage')
    parser.add_argument('--health', action='store_true', help='Run health check tests')
    parser.add_argument('--test', type=str, help='Run specific test file or test')
    parser.add_argument('-v', '--verbose', action='store_true', help='Verbose output')
    
    args = parser.parse_args()
    
    # If no arguments, show help
    if len(sys.argv) == 1:
        parser.print_help()
        sys.exit(0)
    
    results = []
    
    print("\n" + "="*70)
    print("  Title Chain Automation System - Test Runner")
    print("="*70)
    
    # Run selected tests
    if args.all:
        results.append(("Unit Tests", run_unit_tests(args.verbose)))
        results.append(("Integration Tests", run_integration_tests(args.verbose)))
        results.append(("Performance Tests", run_performance_tests()))
    
    if args.unit:
        results.append(("Unit Tests", run_unit_tests(args.verbose)))
    
    if args.integration:
        results.append(("Integration Tests", run_integration_tests(args.verbose)))
    
    if args.performance:
        results.append(("Performance Tests", run_performance_tests()))
    
    if args.coverage:
        results.append(("Coverage Report", run_with_coverage()))
    
    if args.health:
        results.append(("Health Check", run_health_check()))
    
    if args.test:
        results.append((f"Test: {args.test}", run_specific_test(args.test, args.verbose)))
    
    # Print summary
    if results:
        print("\n" + "="*70)
        print("  TEST SUMMARY")
        print("="*70)
        
        for test_name, passed in results:
            status = "✅ PASSED" if passed else "❌ FAILED"
            print(f"{test_name}: {status}")
        
        all_passed = all(result[1] for result in results)
        
        print("\n" + "="*70)
        if all_passed:
            print("  ✅ ALL TESTS PASSED")
        else:
            print("  ❌ SOME TESTS FAILED")
        print("="*70 + "\n")
        
        sys.exit(0 if all_passed else 1)


if __name__ == "__main__":
    main()
