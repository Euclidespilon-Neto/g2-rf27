
Comando para iniciar 
gunicorn main:app --workers 4 --worker-class uvicorn.workers.UvicornWorker --bind 0.0.0.0:8000


Dar permisao para inicar os workers 
 Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope Process


 app/
├── core/                  <-- (A pasta que você manteve)
│   ├── config.py
│   └── security.py
│
├── modules/               <-- Crie esta pasta
│   ├── auth/              <-- Crie esta pasta
│   │   ├── router.py
│   │   └── schemas.py
│   │
│   └── people/            <-- Crie esta pasta (para os colaboradores)
│       ├── models.py
│       ├── repository.py
│       └── router.py
│
├── shared/                <-- Crie esta pasta
│   └── dependencies.py
│
└── main.py                <-- Crie o main.py aqui dentro de app/