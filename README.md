# Server Log File Analyzer

A small, dependency-free command-line tool that reads a simplified server log and summarizes HTTP traffic: the most requested endpoints and the number of failed requests.

## Features
- Reads a log file given as a command-line argument.
- Validates each non-blank line as `METHOD PATH STATUS` (whitespace separated).
- Counts valid requests per path, ignoring query strings.
- Prints the top five paths (count descending, alphabetical tie-break).
- Reports total valid lines, 4xx count, 5xx count and malformed line count.
- Missing or unreadable files produce a clear error message, never a stack trace.

## Requirements
- Python 3.8 or newer (developed and tested on Python 3.12; also run on Windows with Python 3.13).
- No third-party packages. `requirements.txt` documents this and there is nothing to install.

## Setup
```bash
git clone https://github.com/YOUR-USERNAME/YOUR-REPO.git
cd YOUR-REPO
```

## Usage
```bash
python log_analyzer.py <logfile>
```
Example with the included sample (use `python3` on macOS/Linux):
```bash
python log_analyzer.py samples/sample.log
```

### Input format
One entry per line: `METHOD PATH STATUS`.

| Rule | Detail |
|------|--------|
| Fields | exactly three, separated by whitespace (spaces or tabs) |
| PATH | must start with `/`; anything after `?` is ignored |
| STATUS | integer from 100 to 599 (digits only) |
| Blank lines | ignored, not counted as malformed |
| Any other line | skipped and counted as malformed |

### Output
```
Total valid requests: <n>
Malformed lines: <n>
4xx responses: <n>
5xx responses: <n>
Top 5 paths:
  <path> <count>
```

### Exit codes
| Code | Meaning |
|------|---------|
| 0 | success |
| 2 | file could not be read (missing, is a directory, permission denied, I/O error) |

## Test data
`samples/sample.log` contains the seven required lines:
```
GET /home 200
GET /home?x=1 404
POST /login 500
GET /about 200
GET /login 403
GET /home 200
bad line
```

## Running the tests
```bash
python -m unittest discover -s tests -v
```
The suite has 14 tests covering: the sample file (counts, ranking and exact CLI output), an empty file, tied counts, the top-five limit, malformed-line variants, status boundaries (100 and 599), blank lines, query-string stripping, Windows line endings and BOM, invalid bytes, a missing file, a directory path, and end-to-end runs through a subprocess. A GitHub Actions workflow (`.github/workflows/tests.yml`) runs the sample and the tests on every push.

## Evidence of acceptance checks
Results below were captured by running the commands in this repository.

| Acceptance check | Expected | Actual |
|------------------|----------|--------|
| Valid lines | 6 | 6 |
| Malformed lines | 1 | 1 |
| 4xx count | 2 | 2 |
| 5xx count | 1 | 1 |
| Ranking | /home 3, /login 2, /about 1 | /home 3, /login 2, /about 1 |
| Tests: sample, empty file, tied counts | pass | pass (14/14 tests OK) |
| Missing file | helpful error, no stack trace | helpful error, exit code 2, no stack trace |

### Sample run
```
$ python log_analyzer.py samples/sample.log
Total valid requests: 6
Malformed lines: 1
4xx responses: 2
5xx responses: 1
Top 5 paths:
  /home 3
  /login 2
  /about 1
```

### Missing file
```
$ python log_analyzer.py nope.log
Error: file not found: nope.log
Check the path and try again.
exit code: 2
```

### Test run
```
$ python -m unittest discover -s tests -v
test_empty_file (test_log_analyzer.EmptyAndTieTests.test_empty_file) ... ok
test_tied_counts_sorted_alphabetically (test_log_analyzer.EmptyAndTieTests.test_tied_counts_sorted_alphabetically) ... ok
test_top_five_limit_with_ties (test_log_analyzer.EmptyAndTieTests.test_top_five_limit_with_ties) ... ok
test_directory_instead_of_file (test_log_analyzer.ErrorHandlingTests.test_directory_instead_of_file) ... ok
test_missing_file (test_log_analyzer.ErrorHandlingTests.test_missing_file) ... ok
test_missing_file_subprocess_has_no_traceback (test_log_analyzer.ErrorHandlingTests.test_missing_file_subprocess_has_no_traceback) ... ok
test_invalid_bytes_do_not_crash (test_log_analyzer.ParsingTests.test_invalid_bytes_do_not_crash) ... ok
test_malformed_variants (test_log_analyzer.ParsingTests.test_malformed_variants) ... ok
test_query_string_ignored (test_log_analyzer.ParsingTests.test_query_string_ignored) ... ok
test_status_boundaries_and_blank_lines (test_log_analyzer.ParsingTests.test_status_boundaries_and_blank_lines) ... ok
test_windows_line_endings_and_bom (test_log_analyzer.ParsingTests.test_windows_line_endings_and_bom) ... ok
test_end_to_end_subprocess (test_log_analyzer.SampleTests.test_end_to_end_subprocess) ... ok
test_sample_cli_output (test_log_analyzer.SampleTests.test_sample_cli_output) ... ok
test_sample_counts_and_ranking (test_log_analyzer.SampleTests.test_sample_counts_and_ranking) ... ok

----------------------------------------------------------------------
Ran 14 tests in 0.063s

OK
```

## Design
`log_analyzer.py` is split into small, separately testable functions:
- `parse_line()` validates one line and returns `(method, path, status)` or `None`.
- `analyze()` aggregates lines into a `Summary` dataclass (`collections.Counter` for paths).
- `Summary.top()` sorts by `(-count, path)`.
- `format_summary()` builds the report text; `main()` handles arguments, file errors and exit codes.

## Assumptions and known limitations
- METHOD is accepted as any non-empty word, since the task does not restrict it.
- Paths are case-sensitive and not normalized: `/home` and `/home/` are different paths. URL fragments (`#...`) are not stripped.
- Undecodable bytes are replaced rather than raising an error; a UTF-8 BOM is ignored.
- Out of scope per the task: real server logs, streaming, dashboards and complex log formats.
- Python 3.8 compatibility is by design (no newer syntax is used) but was not run on 3.8 locally; CI is configured to check it.
