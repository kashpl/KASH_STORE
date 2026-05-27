# KASH STORE

Aplicativo desktop em Python/Tkinter para consulta e administração do catálogo da KASH STORE, usando PostgreSQL hospedado na Aiven como banco obrigatório.

O sistema não usa banco local como fallback. Se o `.env` não existir ou a conexão com a Aiven falhar, o catálogo não é carregado.

## Funcionalidades

- Vitrine desktop para cliente.
- Tela administrativa separada para cadastrar, editar, inativar e excluir produtos.
- Catálogo com consoles, jogos, controles, peças de computador, notebooks e PCs montados.
- PostgreSQL na Aiven com conexão SSL.
- Credenciais protegidas por `.env`.
- Schema e seed SQL versionados.
- Build opcional para `.exe` com PyInstaller.

## Como Rodar

Instale as dependências:

```powershell
py -m pip install -r requirements.txt
```

Crie um arquivo `.env` na raiz do projeto:

```env
DB_HOST=SEU_HOST_AIVEN.aivencloud.com
DB_USER=avnadmin
DB_PASS=SUA_SENHA_AIVEN
DB_NAME=defaultdb
DB_PORT=12345
```

Abra a vitrine:

```powershell
.\ABRIR_KASH_STORE.bat
```

Ou rode diretamente:

```powershell
py .\src\main.py
```

Abra a administração:

```powershell
.\ABRIR_ADMIN_KASH_STORE.bat
```

## Banco de Dados

Principais objetos:

- `categories`
- `brands`
- `platforms`
- `products`
- `product_platforms`
- `product_specs`
- `v_catalogo_loja`

Para recriar as tabelas e aplicar o seed:

```powershell
py -c "import sys; sys.path.insert(0, 'src'); import db; db.init_database(); print('Banco atualizado')"
```

## pgAdmin

Registre o servidor com os dados da Aiven:

- Host: host da Aiven
- Port: porta da Aiven
- Maintenance database: `defaultdb`
- Username: `avnadmin`
- SSL mode: `require`

Depois acesse:

```text
Servers > KASH STORE Aiven > Databases > defaultdb > Schemas > public
```

## Gerar Executável

```powershell
py -m pip install -r requirements-build.txt
powershell -NoProfile -ExecutionPolicy Bypass -File .\scripts\build_exe.ps1
```

Os executáveis são gerados em `dist/`, pasta que não deve ir para o GitHub.

## Estrutura

```text
src/main.py                    Interface da vitrine
src/admin.py                   Tela administrativa
src/db.py                      Conexão e consultas PostgreSQL/Aiven
sql/schema.sql                 Tabelas, índices, trigger e view
sql/seed.sql                   Dados iniciais
scripts/catalog_seed_data.py   Fonte usada para regenerar o seed
scripts/export_seed_sql.py     Gera sql/seed.sql
scripts/build_exe.ps1          Gera executáveis com PyInstaller
scripts/launch_python_app.ps1  Inicializador usado pelos arquivos .bat
```

## Segurança

Nunca envie o arquivo `.env` para o GitHub. Ele contém a senha real do banco Aiven.

O `.env.example` pode ser enviado porque contém apenas placeholders.
