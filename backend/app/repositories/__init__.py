"""Repository layer — the only place raw SQLAlchemy queries live.

Services depend on repository interfaces (constructor-injected with an
`AsyncSession`), never on the ORM directly. This keeps persistence concerns
isolated and makes services easy to unit test with fakes.
"""
