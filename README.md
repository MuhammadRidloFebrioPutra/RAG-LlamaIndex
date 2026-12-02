# Backend AI Agent

Backend FastAPI modular untuk Text-to-SQL PostgreSQL, pencarian dokumen pgvector,
dan aggregator yang menyusun jawaban dari kedua sumber. Logika tools dan agent
dapat dipanggil dari adapter web, bot, atau MCP tanpa bergantung pada endpoint HTTP.

## Menjalankan

Gunakan Python 3.11 atau lebih baru. Di PowerShell:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
Copy-Item .env.example .env
# Edit .env sesuai kredensial dan nama tabel sebenarnya.
.\.venv\Scripts\python.exe -m uvicorn main:app --reload
```

Dokumentasi API: http://127.0.0.1:8000/docs.
`GET /health` memeriksa proses aplikasi, bukan kesiapan database atau model.

## Konfigurasi database dan model

Buat database PostgreSQL terlebih dahulu dan aktifkan pgvector menggunakan akun
administrator database:

```sql
CREATE EXTENSION IF NOT EXISTS vector;
```

`DATABASE_URL` digunakan oleh vector store untuk membuat tabel `data_documents`
dan menyimpan embedding. `SQL_DATABASE_URL` wajib menggunakan role tersendiri
dengan hak SELECT hanya pada tabel bisnis yang dibutuhkan. Isi `SQL_TABLES` dengan
nama tabel yang sudah ada, dipisahkan koma. Daftar tersebut membatasi skema yang
diberikan ke LLM; pembatasan akses sebenarnya ditentukan oleh hak role PostgreSQL.
SQL hasil model dijalankan dalam transaksi read-only dengan timeout dan batas
jumlah baris respons. Jangan memakai role superuser untuk endpoint SQL.

Untuk OpenAI, isi `OPENAI_API_KEY` dan `LLM_MODEL`. Untuk Gemini, ubah
`LLM_PROVIDER=gemini`, isi `GOOGLE_API_KEY`, dan pilih `LLM_MODEL` Gemini yang tersedia
di akun Anda. Embedding RAG tetap menggunakan OpenAI dan memerlukan
`OPENAI_API_KEY`, termasuk saat model jawaban memakai Gemini. Mode SQL dengan
Gemini tidak memerlukan key OpenAI. Ukuran `EMBEDDING_DIM` harus cocok dengan model
embedding dan tabel vector yang digunakan; perubahan model/dimensi memerlukan
tabel baru serta pengindeksan ulang.

## Memasukkan dokumen

Simpan dokumen UTF-8 `.txt` atau `.md` dalam folder `data`, lalu jalankan:

```powershell
.\.venv\Scripts\python.exe -m app.ingest ./data
```

Ingest menambahkan dokumen; mengulang perintah akan menambahkan duplikat.
Mode RAG mencari dokumen yang sudah diindeks, bukan membaca folder secara langsung.

## Mengirim pertanyaan

```powershell
$body = @{ question = 'Apa produk terlaris dan bagaimana ketentuan garansinya?'; mode = 'hybrid' } | ConvertTo-Json
Invoke-RestMethod -Uri http://127.0.0.1:8000/api/v1/query -Method Post -ContentType application/json -Body $body
```

Pilihan mode: `sql`, `rag`, atau `hybrid` (default). Respons berisi `answer` dan
`results` yang memuat baris SQL atau sumber dokumen. Hybrid memerlukan kedua tools
berhasil; kegagalan dependensi menghasilkan HTTP 502, konfigurasi yang belum diisi
menghasilkan 503, dan input tidak valid menghasilkan 422. Endpoint belum memiliki
autentikasi; tambahkan autentikasi sebelum membukanya ke jaringan publik.

## Struktur

- `main.py`: transport HTTP dan validasi request/response.
- `app/config.py`: environment settings dan factory model.
- `app/database.py`: koneksi SQLAlchemy PostgreSQL.
- `app/tools/`: Text-to-SQL dan retrieval pgvector.
- `app/agents/aggregator.py`: koordinasi tools dan sintesis jawaban.
- `app/ingest.py`: pengindeksan dokumen melalui CLI.

Uji konfigurasi tanpa database atau API model:

```powershell
python -m unittest discover -s tests -v
```

Tes ini memeriksa validasi konfigurasi dan URL database. Pengujian endpoint serta
integrasi SQL/RAG memerlukan dependensi terpasang dan layanan yang dikonfigurasi.

Integrasi mengikuti [Text-to-SQL LlamaIndex](https://developers.llamaindex.ai/python/framework/integrations/query_engines/NL_SQL_table_query_engine/)
dan [Postgres Vector Store](https://developers.llamaindex.ai/python/framework/integrations/vector_stores/postgres/).
