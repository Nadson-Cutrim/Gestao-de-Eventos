Gestão de Eventos — API REST (Django + DRF)

**Projeto Final BackEnd – Parte 1 · Tema 17: Gestão de Eventos**
**Grupo 17**

**Integrantes**
- JEAM NUNES MOREIRA
- NADSON RODRIGUES CUTRIM JUNIOR
- RODRIGO CARDOSO RIBEIRO 
- GABRIEL FERNANDO CARNEIRO 
- THAÍS DOS SANTOS FERNANDES 

## Problema

Uma produtora organiza eventos (shows, festivais, palestras) e controla a venda de ingressos.
A API permite cadastrar eventos com local, data, capacidade e preço, acompanhar o status
(`planejado`, `aberto`, `encerrado`) e vender ingressos, impedindo vendas quando o evento
está lotado ou não está aberto.

## Como instalar e rodar

```bash
git clone <URL_DO_REPOSITORIO>
cd <pasta_do_projeto>

python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate

pip install -r requirements.txt
python manage.py migrate
python manage.py createsuperuser   # para acessar /admin/
python manage.py runserver
```

- API: http://127.0.0.1:8000/api/eventos/
- Admin: http://127.0.0.1:8000/admin/
- Testes: `python manage.py test`

## Endpoints

| Verbo | Rota | Descrição | Sucesso | Erros |
|---|---|---|---|---|
| GET | `/api/eventos/` | Lista eventos (paginado) | 200 | — |
| POST | `/api/eventos/` | Cria evento | 201 | 400 |
| GET | `/api/eventos/{id}/` | Detalha evento | 200 | 404 |
| PUT | `/api/eventos/{id}/` | Substitui evento | 200 | 400, 404 |
| PATCH | `/api/eventos/{id}/` | Altera parcialmente | 200 | 400, 404 |
| DELETE | `/api/eventos/{id}/` | Remove evento | 204 | 404 |
| POST | `/api/eventos/{id}/vender_ingresso/` | Vende ingresso(s) | 200 | 400, 404, 409 |
| GET | `/api/eventos/resumo/` | Resumo geral (APIView) | 200 | — |

Qualquer verbo fora dos permitidos retorna **405**.

**Filtros e extras (query string):** `?status=aberto` · `?local=fortaleza` (contém, sem diferenciar maiúsculas)
· `?search=jazz` · `?ordering=data_evento` ou `?ordering=-preco_ingresso` · `?page=2`

## Regras de negócio

**Validações (serializer):**
- `capacidade` deve ser maior que 0.
- `data_evento` deve estar no futuro **ao criar** (editar evento antigo é permitido, p. ex. para encerrá-lo).
- Extras: preço não negativo; capacidade não pode ficar menor que `ingressos_vendidos`.
- `ingressos_vendidos` é somente leitura: só muda pela ação `vender_ingresso`.

**Ação extra `vender_ingresso`:** aumenta `ingressos_vendidos` em 1 (ou em `quantidade`, opcional no corpo).
- Evento não está `aberto` → **409**
- Evento lotado, ou `quantidade` maior que as vagas restantes → **409**
- `quantidade` inválida (não inteiro ou < 1) → **400**

## Exemplos (requisição → resposta)

**POST `/api/eventos/`**
```json
{
  "nome": "Festival de Jazz",
  "local": "Praia de Iracema",
  "data_evento": "2027-03-20T20:00:00-03:00",
  "capacidade": 2,
  "preco_ingresso": "120.00",
  "status": "aberto"
}
```
→ `201 Created`
```json
{
  "id": 1,
  "nome": "Festival de Jazz",
  "local": "Praia de Iracema",
  "data_evento": "2027-03-20T20:00:00-03:00",
  "capacidade": 2,
  "ingressos_vendidos": 0,
  "ingressos_disponiveis": 2,
  "preco_ingresso": "120.00",
  "status": "aberto",
  "criado_em": "2026-11-28T09:11:09.910426-03:00"
}
```

**GET `/api/eventos/`** → `200 OK`
```json
{ "count": 1, "next": null, "previous": null, "results": [ { "id": 1, "nome": "Festival de Jazz", "...": "..." } ] }
```

**GET `/api/eventos/1/`** → `200 OK` (mesmo corpo do POST)

**PUT `/api/eventos/1/`** (todos os campos obrigatórios) → `200 OK`
```json
{
  "nome": "Festival de Jazz 2027",
  "local": "Praia de Iracema",
  "data_evento": "2027-03-20T20:00:00-03:00",
  "capacidade": 500,
  "preco_ingresso": "130.00",
  "status": "aberto"
}
```

**PATCH `/api/eventos/1/`** → `200 OK`
```json
{ "preco_ingresso": "150.00" }
```

**DELETE `/api/eventos/1/`** → `204 No Content` (sem corpo)

**POST `/api/eventos/1/vender_ingresso/`** → `200 OK` (corpo opcional `{"quantidade": 2}`)
Evento lotado → `409 Conflict`:
```json
{ "detail": "Evento lotado: não há ingressos disponíveis." }
```

**POST `/api/eventos/` com dados inválidos** → `400 Bad Request`
```json
{
  "data_evento": ["A data do evento deve estar no futuro."],
  "capacidade": ["A capacidade deve ser maior que 0."]
}
```

**GET `/api/eventos/999/`** → `404 Not Found`
```json
{ "detail": "No Evento matches the given query." }
```

**GET `/api/eventos/resumo/`** → `200 OK`
```json
{
  "total_eventos": 1,
  "por_status": { "planejado": 0, "aberto": 1, "encerrado": 0 },
  "ingressos_vendidos": 2,
  "capacidade_total": 2,
  "receita_estimada": "300.00"
}
```

## Estrutura

```
config/            configurações do projeto (settings, urls)
eventos/
  models.py        model Evento
  serializers.py   EventoSerializer + validações
  views.py         EventoViewSet (ModelViewSet + @action) e ResumoEventosView (APIView)
  urls.py          DefaultRouter + rota /resumo/
  admin.py         list_display, list_filter, search_fields
  tests.py         26 testes automatizados
```

## Prints / coleção de testes

Coleção Postman/Insomnia em `docs/eventos.postman_collection.json` e prints em `docs/`.
