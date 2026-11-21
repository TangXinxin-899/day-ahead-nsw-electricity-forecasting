# Verification and coverage

## Coverage

- Official specification, all 13 pages, including appendices, formulas, marking, rules and dates.
- The kit README, data README, solution README, report worksheet and every notebook explanation cell. The project and code guides include results and follow-up work from the delivery notes.
- All 16 Python sources, comprising two model package files, seven analysis scripts, three harness scripts, one checker, two example files and one template. The annotated notebook and a Python export are also included.
- JSON and pinned requirements are retained. The code walkthrough explains configuration and provenance.
- The numerical evidence appendix preserves table values. The walkthrough explains the main results, legends and nine figures. Large numerical CSVs and prediction tables, model binaries and iteration logs remain in their original data formats.

## Checks recorded in the Chinese learning package

1. All annotated Python files passed the compilation check.
2. Annotated Python syntax trees matched the original sources without location attributes. Notebook code cells also matched. Added comments preserved expressions, control flow, docstrings and parameters.
3. The Python files in `submission.zip` and `code.zip` were byte-compared with their source files and matched.
4. The original files were preserved. The annotated copies were kept out of the official submission archive.
5. That check covered annotation consistency. Recorded performance, pass status and environment details came from existing project records. Training, the official 14-day checker and the Linux sandbox were outside that check.
6. The original learning package records detailed checks in its source-extract folder, in the annotation consistency JSON and the extracted `project_spec.txt`.

## Running and submitting

The annotated code is a reading copy. Use the corresponding paths in a complete project copy with the released CSV, `models.pkl` and results when running it. Use the pinned Python 3.11 dependencies and run the official checker against the upload ZIP. Reading the annotations requires no retraining. The team writes the report under the course AI rules.
