# Developer Guide

- Domain code lives in `its/domain` and owns entities plus ports.
- Application code lives in `its/application` and owns business workflows.
- Infrastructure code lives in `its/infrastructure` and adapts CCXT, Telegram, and SQLAlchemy.
- Presentation code lives in `its/presentation` and must not contain business logic.

Run quality checks:

```bash
ruff check its tests
black --check its tests
mypy its
pytest
```
