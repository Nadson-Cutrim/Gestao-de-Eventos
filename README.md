**Projeto Final BackEnd · Tema 17: Gestão de Eventos · Entrega 2 (banco de dados com MySQL e Docker)**
**Grupo 17**




- JEAM NUNES MOREIRA
- NADSON RODRIGUES CUTRIM JUNIOR
- RODRIGO CARDOSO RIBEIRO
- GABRIEL FERNANDO CARNEIRO
- THAÍS DOS SANTOS FERNANDES


## Problema


Uma produtora organiza eventos e controla a venda de ingressos. Na Entrega 1 havia só o cadastro de eventos
(com o local escrito como texto). Na Entrega 2 os **locais** e os **participantes** viram cadastros próprios e
**cada ingresso vendido fica registrado** (quem comprou, para qual evento, de que tipo, por quanto e se já foi usado).
O banco deixa de ser o SQLite e passa a ser **MySQL 8.0 rodando em Docker**.


## Como rodar do zero


**Pré-requisitos:** Git, Docker (com Docker Compose) e Python 3.12 ou mais novo.


```bash
# 1. Clonar o repositório
git clone <URL_DO_REPOSITORIO>
cd <pasta_do_projeto>


# 2. Criar o .env a partir do modelo e TROCAR as senhas
cp .env.example .env            # Windows (cmd): copy .env.example .env
#    Edite o .env: DB_USER/DB_PASSWORD devem ser iguais a MYSQL_USER/MYSQL_PASSWORD.


# 3. Subir o MySQL no Docker e esperar ficar "healthy"
docker compose up -d
docker compose ps               # a coluna STATUS deve mostrar "healthy" (leva ~30 s na 1ª vez)


# 4. Ambiente virtual e dependências
python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
pip install -r requirements.txt


# 5. Criar as tabelas, o superusuário e rodar
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver
```


- API: http://127.0.0.1:8000/api/eventos/
- Admin: http://127.0.0.1:8000/admin/
- Testes: `python manage.py test`
- Dados de exemplo (opcional): `python manage.py loaddata dados_exemplo`


### Se der erro


| Erro | Causa e solução |
|---|---|
| `pip install` falha ao compilar o **mysqlclient** | Faltam bibliotecas do sistema. Ubuntu/Debian: `sudo apt install pkg-config default-libmysqlclient-dev build-essential`. macOS: `brew install mysql pkg-config`. Windows: use Python 3.12/3.13 de 64 bits (o `pip` baixa um pacote pronto). |
| `Can't connect to MySQL server` / `Connection refused` | O container não está de pé (`docker compose ps`) ou a porta 3306 está ocupada por outro MySQL. Mude `MYSQL_PORT` e `DB_PORT` no `.env` e rode `docker compose up -d` de novo. |
| `Access denied for user` | `DB_USER`/`DB_PASSWORD` diferentes de `MYSQL_USER`/`MYSQL_PASSWORD`. As credenciais só são criadas na **1ª** subida do volume; se mudar o `.env` depois, apague o volume: `docker compose down -v` e suba de novo (**apaga os dados**). |
| `python manage.py test` diz `Access denied ... test_desafio_db` | O volume foi criado antes do script `docker/init/`. Rode `docker compose down -v && docker compose up -d`. |
| `RuntimeError ... doesn't end in a slash` | Faltou a barra final na URL. Use sempre `/api/eventos/`, nunca `/api/eventos`. |


A aplicação **não usa o usuário root** do MySQL: ela conecta com `MYSQL_USER` (permissões só no próprio banco).
O root existe apenas dentro do container (healthcheck e criação inicial).
