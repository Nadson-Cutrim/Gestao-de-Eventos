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



## Conectar no DBeaver


1. **Nova conexão → MySQL**. Host `127.0.0.1`, porta `3306` (ou a do `.env`), banco `desafio_db`, usuário e senha do `.env` (`DB_USER` / `DB_PASSWORD`).
2. Se aparecer *"Public Key Retrieval is not allowed"*: aba **Driver properties** → `allowPublicKeyRetrieval = true`.
3. Tabelas do projeto: `eventos_local`, `eventos_participante`, `eventos_evento`, `eventos_ingresso`.
4. Diagrama: clique com o direito em `desafio_db` → **View Diagram**.


### Tabelas no DBeaver
![Tabelas no DBeaver](docs/dbeaver-tabelas.png)
### Diagrama no DBeaver
![Diagrama no DBeaver](docs/dbeaver-diagrama.png)


## Diagrama ER
```mermaid
erDiagram
    LOCAL ||--o{ EVENTO : "recebe"
    EVENTO ||--o{ INGRESSO : "gera"
    PARTICIPANTE ||--o{ INGRESSO : "compra"


    LOCAL {
        bigint id PK
        varchar nome "120"
        varchar endereco "200"
        varchar cidade "80"
        int capacidade_maxima
    }
    PARTICIPANTE {
        bigint id PK
        varchar nome "120"
        varchar email UK
        varchar cpf UK "11, opcional"
        varchar telefone "15"
    }
    EVENTO {
        bigint id PK
        varchar nome "150"
        bigint local_id FK
        datetime data_evento
        int capacidade
        int ingressos_vendidos
        decimal preco_ingresso "8,2"
        varchar status "planejado, aberto, encerrado"
        datetime criado_em
    }
    INGRESSO {
        bigint id PK
        varchar codigo UK "20"
        varchar tipo "pista, vip, meia"
        decimal valor_pago "8,2"
        bool usado
        datetime data_compra
        bigint evento_id FK
        bigint participante_id FK
    }
```
Imagem do mesmo diagrama: `docs/diagrama-er.png`.

## Entidades
| Entidade (tabela) | Campos | Restrições de unicidade |
|---|---|---|
| **Local** (`eventos_local`) | `nome` Char(120) · `endereco` Char(200) · `cidade` Char(80) · `capacidade_maxima` PositiveInt | `UniqueConstraint(nome, cidade)`: o mesmo espaço não se repete na mesma cidade |
| **Participante** (`eventos_participante`) | `nome` Char(120) · `email` Email · `cpf` Char(11) opcional · `telefone` Char(15) | `email` único · `cpf` único (vários participantes podem ficar sem CPF: o vazio é gravado como `NULL`) |
| **Evento** (`eventos_evento`) | `nome` · `local` (FK) · `data_evento` · `capacidade` · `ingressos_vendidos` · `preco_ingresso` · `status` · `criado_em` | — |
| **Ingresso** (`eventos_ingresso`) | `codigo` Char(20) · `tipo` choices(pista, vip, meia) · `valor_pago` Decimal(8,2) · `usado` Bool · `data_compra` (auto) · `evento` (FK) · `participante` (FK) | `codigo` único (gerado pelo sistema, ex.: `ING-8A1B20B565FF`) |
Todos os models têm `__str__` e `Meta.ordering` (`Local` e `Participante` por nome, `Evento` por data, `Ingresso` do mais recente para o mais antigo).

## Relacionamentos e `on_delete`
| Relacionamento | Tipo | `on_delete` | `related_name` | Por que essa escolha |
|---|---|---|---|---|
| `Evento.local` → `Local` | N:1 | **PROTECT** | `eventos` | Apagar um local levaria junto (ou deixaria órfãos) os eventos que acontecem nele. Melhor obrigar a mover ou apagar os eventos antes. |
| `Ingresso.evento` → `Evento` | N:1 | **PROTECT** | `ingressos` | Ingresso vendido é histórico financeiro. Um evento com vendas não pode sumir e levar as vendas junto. |
| `Ingresso.participante` → `Participante` | N:1 | **PROTECT** | `ingressos` | Mesma razão: não perder quem comprou o quê. |


Como usamos `PROTECT` em todos, **tentar apagar um registro em uso devolve `409 Conflict` com mensagem clara** (e não um erro 500).
`CASCADE` não faria sentido aqui, porque apagaria vendas já registradas sem aviso.


`Evento.ingressos_vendidos` continua existindo como contador. Ele só muda dentro do serviço de venda/cancelamento
(`eventos/services.py`), na mesma transação que cria ou remove o `Ingresso`, com o evento travado
(`select_for_update`). Por isso duas compras simultâneas nunca passam da capacidade.


### Migração da Entrega 1 para a Entrega 2
Na Entrega 1, `Evento.local` era texto. As migrations `0002` a `0004` convertem **sem perder dados**: cada texto de local
vira um registro de `Local` (cidade `Não informada`, capacidade máxima igual à maior capacidade dos eventos daquele local)
e os eventos passam a apontar para ele. A migration é reversível. Funciona também em um MySQL vazio.

## Endpoints
| Verbo | Rota | Descrição | Sucesso | Erros |
|---|---|---|---|---|
| GET | `/api/locais/` | Lista locais (`?cidade=`, `?search=`) | 200 | — |
| POST | `/api/locais/` | Cria local | 201 | 400 |
| GET | `/api/locais/{id}/` | Detalha local | 200 | 404 |
| PUT / PATCH | `/api/locais/{id}/` | Substitui / altera local | 200 | 400, 404 |
| DELETE | `/api/locais/{id}/` | Remove local | 204 | 404, **409** (tem eventos) |
| GET | `/api/participantes/` | Lista participantes (`?search=` por nome, e-mail, CPF) | 200 | — |
| POST | `/api/participantes/` | Cria participante | 201 | 400 |
| GET | `/api/participantes/{id}/` | Detalha participante | 200 | 404 |
| PUT / PATCH | `/api/participantes/{id}/` | Substitui / altera | 200 | 400, 404 |
| DELETE | `/api/participantes/{id}/` | Remove participante | 204 | 404, **409** (tem ingressos) |
| GET | `/api/eventos/` | Lista eventos (filtros abaixo) | 200 | — |
| POST | `/api/eventos/` | Cria evento (`local` = id do Local) | 201 | 400 |
| GET | `/api/eventos/{id}/` | Detalha evento | 200 | 404 |
| PUT / PATCH | `/api/eventos/{id}/` | Substitui / altera evento | 200 | 400, 404 |
| DELETE | `/api/eventos/{id}/` | Remove evento | 204 | 404, **409** (tem ingressos) |
| POST | `/api/eventos/{id}/vender_ingresso/` | **Ação extra:** vende e registra ingresso(s) | 201 | 400, 404, **409** |
| GET | `/api/eventos/resumo/` | Resumo e agregações (APIView) | 200 | — |
| GET | `/api/ingressos/` | Lista ingressos (filtros abaixo) | 200 | — |
| POST | `/api/ingressos/` | Registra uma venda (mesma regra da ação) | 201 | 400, **409** |
| GET | `/api/ingressos/{id}/` | Detalha ingresso | 200 | 404 |
| PUT / PATCH | `/api/ingressos/{id}/` | Altera (ex.: `usado`). Evento e participante não mudam | 200 | 400, 404 |
| DELETE | `/api/ingressos/{id}/` | Cancela e devolve a vaga ao evento | 204 | 404, **409** (já usado) |

Verbo não permitido em qualquer rota: **405**. Sempre use a barra final nas URLs.

**Filtros (query string):**
- Eventos: `?status=aberto` · `?local=1` (**filtra pelo relacionamento**, id do Local) · `?local=castelao` (por nome, como na Entrega 1) · `?cidade=fortaleza` · `?search=` · `?ordering=data_evento` ou `-preco_ingresso`
- Ingressos: `?evento=1` · `?participante=2` · `?tipo=vip` · `?usado=true|false` · `?search=` (código, participante, evento)
- Todas as listagens são paginadas (`?page=2`).


## Regras de negócio
**Validações (serializers, mensagens em português):**
- Evento: capacidade maior que 0 · data no futuro **só ao criar** · preço não negativo · capacidade não pode ficar menor que os ingressos já vendidos · **a capacidade do evento não pode passar da capacidade máxima do local**.
- Evento: `local` inexistente devolve **400** com `"O local informado não existe."`.
- Local: capacidade máxima maior que 0 · nome+cidade únicos · não dá para reduzir a capacidade abaixo da de um evento já cadastrado.
- Participante: e-mail e CPF únicos · CPF com exatamente 11 dígitos numéricos (opcional).
- Ingresso: `codigo`, `valor_pago` e `data_compra` são gerados pelo sistema (somente leitura) · evento e participante de um ingresso não podem ser trocados.

**Ação `vender_ingresso`** — corpo: `{"participante": 1, "tipo": "vip", "quantidade": 2}` (`tipo` padrão `pista`, `quantidade` padrão 1):
- Cria os registros de `Ingresso`, soma em `ingressos_vendidos` e devolve `201` com o evento e os ingressos criados.
- Evento não `aberto` → **409** · evento lotado ou quantidade maior que as vagas → **409** (nada é vendido).
- Participante ausente/inexistente, tipo inválido ou quantidade inválida → **400**.
- Valor pago: `pista` e `vip` pagam o preço do evento; `meia` paga **50%**.

## Exemplos (requisição → resposta)


**POST `/api/locais/`** → `201`
```json
{ "nome": "Estádio Castelão", "endereco": "Av. Alberto Craveiro, 2901", "cidade": "Fortaleza", "capacidade_maxima": 60000 }
```
```json
{ "id": 1, "nome": "Estádio Castelão", "endereco": "Av. Alberto Craveiro, 2901", "cidade": "Fortaleza", "capacidade_maxima": 60000 }
```


**POST `/api/participantes/`** → `201`
```json
{ "nome": "Maria Silva", "email": "maria@exemplo.com", "cpf": "12345678901", "telefone": "85999990000" }
```
```json
{ "id": 1, "nome": "Maria Silva", "email": "maria@exemplo.com", "cpf": "12345678901", "telefone": "85999990000" }
```


**POST `/api/eventos/`** (recurso principal enviando a chave estrangeira) → `201`
```json
{
  "nome": "Festival de Jazz",
  "local": 1,
  "data_evento": "2027-03-20T20:00:00-03:00",
  "capacidade": 5,
  "preco_ingresso": "120.00",
  "status": "aberto"
}
```
```json
{
  "id": 1, "nome": "Festival de Jazz", "local": 1, "local_nome": "Estádio Castelão",
  "data_evento": "2027-03-20T20:00:00-03:00", "capacidade": 5,
  "ingressos_vendidos": 0, "ingressos_disponiveis": 5,
  "preco_ingresso": "120.00", "status": "aberto", "criado_em": "2026-12-08T20:10:21.136373-03:00"
}
```


**POST `/api/eventos/1/vender_ingresso/`** → `201`
```json
{ "participante": 1, "tipo": "meia" }
```
```json
{
  "evento": { "id": 1, "nome": "Festival de Jazz", "local": 1, "ingressos_vendidos": 1, "ingressos_disponiveis": 4, "...": "..." },
  "ingressos": [
    {
      "id": 1, "codigo": "ING-8A1B20B565FF", "tipo": "meia", "valor_pago": "60.00", "usado": false,
      "data_compra": "2026-12-08T20:10:21.170870-03:00",
      "evento": 1, "evento_nome": "Festival de Jazz", "participante": 1, "participante_nome": "Maria Silva"
    }
  ]
}
```
**GET `/api/eventos/?local=1`** → `200` (eventos do local 1) · **GET `/api/ingressos/?evento=1&tipo=meia`** → `200`


**POST `/api/eventos/` com local inexistente** → `400`
```json
{ "local": ["O local informado não existe."] }
```

**DELETE `/api/locais/1/` com eventos cadastrados** → `409`
```json
{ "detail": "Não é possível apagar este local: existem eventos cadastrados nele. (1 registro(s) dependente(s))." }
```

**Venda com o evento lotado** → `409`
```json
{ "detail": "Evento lotado: não há ingressos disponíveis." }
```

**GET `/api/eventos/resumo/`** → `200` (inclui agregações por relacionamento com `annotate`, `Count` e `Sum`)
```json
{
  "total_eventos": 1, "por_status": { "planejado": 0, "aberto": 1, "encerrado": 0 },
  "ingressos_vendidos": 5, "capacidade_total": 5, "receita_estimada": "600.00",
  "total_locais": 1, "total_participantes": 1, "receita_registrada": "540.00",
  "eventos_por_local": [ { "id": 1, "nome": "Estádio Castelão", "total": 1 } ],
  "ingressos_por_tipo": [ { "tipo": "meia", "total": 1, "receita": "60.00" }, { "tipo": "pista", "total": 4, "receita": "480.00" } ]
}
```

## Admin
`Local`, `Participante`, `Evento` e `Ingresso` estão registrados com `list_display`, `list_filter` e `search_fields`.
Evento e Participante mostram os ingressos em um **inline** (somente leitura). Ingressos não são criados nem apagados
pelo admin, porque a venda e o cancelamento passam pela API, que mantém o contador do evento correto.
No admin só o campo `usado` (check-in) pode ser alterado.

## Testes e coleção de requisições
- `python manage.py test` roda **73 testes** (CRUD, validações, filtros, venda, relacionamentos, erros 400/404/405/409 e `PROTECT`).
- `python manage.py makemigrations --check` não acusa mudanças pendentes.
- Coleção do Postman: `docs/eventos.postman_collection.json` (**Import** no Postman). Rode a coleção inteira, em ordem: os ids são guardados em variáveis automaticamente e cada requisição confere o status esperado.


## Backup e restauração (mysqldump)
```bash
# backup (gera backup.sql na pasta atual)
docker exec mysql-desafio sh -c 'mysqldump -uroot -p"$MYSQL_ROOT_PASSWORD" --default-character-set=utf8mb4 --single-transaction desafio_db' > backup.sql

# restauração (em um banco desafio_db já criado)
docker exec -i mysql-desafio sh -c 'mysql -uroot -p"$MYSQL_ROOT_PASSWORD" --default-character-set=utf8mb4 desafio_db' < backup.sql
```


## Estrutura
```
docker-compose.yml     MySQL 8.0 (volume, healthcheck, utf8mb4)
.env.example           modelo das variáveis (copie para .env; o .env não vai para o Git)
docker/init/           script que dá ao usuário da aplicação acesso aos bancos de teste
config/                configurações (settings lê o .env)
eventos/
  models.py            Local, Participante, Evento, Ingresso
  migrations/          0001 (Entrega 1) · 0002–0004 (Entrega 2, com migração de dados)
  serializers.py       validações
  services.py          venda e cancelamento de ingressos (regra de negócio)
  views.py             ViewSets, ação vender_ingresso, ResumoEventosView (APIView)
  urls.py              DefaultRouter
  admin.py             admin com inlines
  fixtures/            dados_exemplo.json
  tests.py             73 testes
docs/                  coleção Postman, prints do DBeaver
```
