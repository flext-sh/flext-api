# Test Suite

<!-- TOC START -->

- [Directory Structure](#directory-structure)
- [Test Categories](#test-categories)
  - [Unit Tests (unit/)](#unit-tests-unit)
  - [Integration Tests (integration/)](#integration-tests-integration)
  - [End-to-End Tests (e2e/)](#end-to-end-tests-e2e)
  - [Performance Tests (benchmarks/)](#performance-tests-benchmarks)
- [Running Tests](#running-tests)
- [Coverage](#coverage)
- [Development](#development)

<!-- TOC END -->

**Test organization for FLEXT API library**

## Directory Structure

```text
tests/
├── conftest.py                     # Shared test configuration
├── fixtures/                       # Test data and fixtures
├── test_helpers/                   # Test utilities
├── unit/                           # Unit tests with mocks
├── integration/                    # Integration tests with real services
├── e2e/                           # End-to-end workflow tests
└── benchmarks/                    # Performance benchmarks
```

## Test Categories

### Unit Tests (unit/)

Fast isolated tests with mocks for core functionality:

- API service classes
- HTTP client operations
- Query/response builders
- Configuration management
- Exception handling

### Integration Tests (integration/)

Tests with real external services:

- HTTP client with live endpoints
- Database connections
- Cache integration

### End-to-End Tests (e2e/)

Complete workflow validation:

- Full API request/response cycles
- Multi-component integration
- Real-world usage scenarios

### Performance Tests (benchmarks/)

Performance and scalability validation:

- Execution time benchmarks
- Memory usage profiling
- Load testing scenarios

## Running Tests

```bash
# All tests
make tests

# By category
make tests TESTS=tests/unit         # Unit tests only
make tests TESTS=tests/integration  # Integration tests
make tests TESTS=tests/e2e          # End-to-end tests

# With markers
pytest -m "not slow" # Exclude slow tests
pytest -m api        # API tests only
pytest -m client     # Client tests only
```

## Coverage

```bash
make coverage-html # HTML coverage report
make coverage-xml  # XML coverage for CI
```

## Development

See project documentation for testing patterns, fixture usage, and development
guidelines.
