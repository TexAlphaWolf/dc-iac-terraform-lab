# Contributing

Thanks for your interest!

## Development

```
pip install -e ".[dev]"
ruff check .
ruff format --check .
mypy
pytest --cov
```

All of the above run in CI across Python 3.11-3.14 (Linux) and on Windows. The `measure` extra adds
matplotlib for the figure; the Docker and lab jobs build the images and run the end-to-end flows
(the lab builds a container with Terraform and the local provider).

## Guidelines

- Keep the core a pure function of the plan JSON: no Terraform process, no network. The real
  `terraform plan → show -json → audit` path is exercised by the lab, not the unit tests.
- Add or update a test for every behavioural change; coverage must stay at or above 90%.
- If you change what `measure` reports, regenerate `docs/results` (`tfaudit measure`) so the docs
  tests pass.
- Conventional, present-tense commit messages.
