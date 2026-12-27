from pathlib import Path
from secrets import token_hex

path = Path(__file__).with_name(".env")
if path.exists():
    print("Файл .env уже существует. Пароль пользователя demo в API_PASSWORD.")
else:
    password = token_hex(10)
    with path.open("x", encoding="utf-8") as f:
        path.chmod(0o600)
        f.write(
            f"JWT_SECRET={token_hex(32)}\n API_PASSWORD={password}\n POSTGRES_PASSWORD={token_hex(24)}\n"
        )
    print(f"Создан .env. Логин: demo   Пароль: {password}")
