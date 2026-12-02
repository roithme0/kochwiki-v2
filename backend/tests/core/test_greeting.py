from app.core.greeting import hello_world


def test_hello_world_returns_greeting() -> None:
    assert hello_world() == {"message": "Hello World"}
