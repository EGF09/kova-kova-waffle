# Kova Kova Waffle

## Proje Özeti
Kova waffle siparişlerini yetiştirmeye çalıştığınız, tarayıcıda oynanan bir kafe oyunu. Waffle'ı doğru sürede pişirir, kovayı müşterinin istediği malzemelerle doldurur ve sabrı bitmeden servis edersiniz. Oyun geliştirme aşamasındadır.

## Canlı Erişim
- **Canlı Uygulama:** ilk yayından sonra eklenecek
- **Health Check:** ilk yayından sonra eklenecek

## Kurulum ve Çalıştırma
Docker kurulu olmalıdır.

```bash
docker compose up --build
```

- Uygulama: http://localhost:8000
- Sağlık kontrolü: http://localhost:8000/health

## Geliştirme
Python 3.13 veya üstü gerekir. Testler gerçek bir PostgreSQL kullanır.

```bash
python -m venv .venv
source .venv/bin/activate        # Windows PowerShell: .venv\Scripts\Activate.ps1
pip install -r requirements-dev.txt
cp .env.example .env
docker compose up -d --wait db
```

| İş | Komut |
| :--- | :--- |
| Uygulamayı çalıştırma | `uvicorn src.main:app --reload --env-file .env` |
| Lint | `ruff check .` ve `ruff format --check .` |
| Test (Bash) | `DATABASE_URL=postgresql://waffle:waffle@localhost:5433/waffle pytest` |
| Test (PowerShell) | `$env:DATABASE_URL="postgresql://waffle:waffle@localhost:5433/waffle"; pytest` |
