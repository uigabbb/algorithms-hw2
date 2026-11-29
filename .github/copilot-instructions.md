# 이 저장소에서 일하는 에이전트에게

- 코드를 쓰기 전에 SPEC.md를 읽는다.
- src/ 안에서 dict, set, 내장 hash()를 쓰지 않는다. 해시 테이블은 직접 만든 것을 쓴다.
- 코드를 고친 뒤에는 make test를 돌리고 결과를 보여 준다.
- 테스트가 실패하면 테스트가 아니라 코드를 고친다.
- 이슈마다 develop에서 feature/<이슈번호>-<이름> 브랜치를 따서 작업하고, 진행은 이슈 댓글로 남긴다.
- 끝나면 커밋하고 develop에 머지한 뒤 push하고, 이슈를 닫는다.
- 나는 1학년이다. 무엇을 바꿨는지 세 줄 이내로 요약한다.

# Repository instructions

## Language and scope

- Use Korean for explanations and comments unless the student or an existing file explicitly asks for another language.
- This repository is an educational Python assignment. Complete the work described in `SPEC.md`; do not copy solutions from external repositories or sample repositories.
- Read `README.md`, `Makefile`, and `SPEC.md` before making changes. Treat `SPEC.md` as the source of truth for APIs and behavior after the student fills in its template.
- Do not erase or rewrite the student's completed specification without being asked. If `SPEC.md` still contains `<!-- TEMPLATE:` markers or placeholders, stop and ask the student to complete it before implementing code.

## Project conventions

- Use only the Python standard library. Do not add third-party dependencies or dependency files.
- Keep implementation code in `src/`. Keep unit tests in `tests/test_*.py`. Put collision/load-factor experiments in `experiments/`.
- Add or update tests with every behavioral change. Tests must use `python3 -m unittest` conventions and must be discoverable by `python3 -m unittest discover -s tests -v`.
- Run the repository commands through the Makefile; do not bypass them with different test or run commands.
- Use `make test` for the test suite, `make serve` for the web server, and `make experiment` for the load-factor experiment.
- The server listens on port 8000 by default. Keep this behavior aligned with `PORT` in the Makefile.
- Never commit caches, compiled files, secrets, or generated server state. The existing `.gitignore` conventions apply.

## Implementation guidance

- Prefer small, explicit Python modules and clear public function names that match `SPEC.md`.
- Add input validation and deterministic behavior for cases specified by `SPEC.md`, especially invalid URLs, unknown codes, duplicate URLs, negative values, encoding boundaries, and hash-table edge cases.
- Do not replace a required custom hash-table implementation with Python's `dict` or `set` unless `SPEC.md` explicitly allows it.
- Keep data structures and algorithms observable and testable. Include simple invariants or diagnostics when useful, but do not require third-party packages.
- Keep HTTP behavior and CLI behavior consistent with `SPEC.md`. If an endpoint or response format is unclear, ask rather than inventing a contract.

## Validation

- Before considering work complete, run `make test`.
- If changes affect server behavior, also start `make serve` or verify the relevant HTTP endpoints locally.
- If changes affect the collision experiment, run `make experiment` and verify that its output and experiment parameters match `SPEC.md`.
- Report test and command results briefly and call out any validation that could not be performed.
