# Cliente HTTP publicado na raiz: requisitos do flext-api

- **Status:** Draft
- **Owner:** operador FLEXT
- **Decision date:** pendente
- **Target phase:** 0.12.x (integração `0.12.0-dev`)
- **PRD pai:** [publicação na raiz e rotas de import](https://github.com/flext-sh/flext/blob/0.12.0-dev/docs/plans/2026-12-24-root-publication/plan.md),
  dono das formas de publicação (P-02) e dos consumidores; a troca da base `flext-web`
  pela `flext-cli` é uma linha de "rebuilds today" do
  [PRD de reuso hierárquico](https://github.com/flext-sh/flext/blob/0.12.0-dev/docs/plans/2026-12-24-hierarchical-reuse/plan.md)
- **Requisitos de HTTP de saída:** [PRD de HTTP de saída](https://github.com/flext-sh/flext/blob/0.12.0-dev/docs/plans/2026-12-24-outbound-http/plan.md)
  (R-01 a R-12) e [ADR-040](https://github.com/flext-sh/flext/blob/0.12.0-dev/docs/architecture/adr/040-outbound-http-capability-ownership.md),
  aceita em 24/12 pela [flext #1000](https://github.com/flext-sh/flext/pull/1000). Este
  documento não os repete.
- **ADRs donas:** [ADR-019 Decisão 2](https://github.com/flext-sh/flext/blob/0.12.0-dev/docs/architecture/adr/019-service-contract-ports-operations.md#decision),
  [ADR-028 Decisão 10](https://github.com/flext-sh/flext/blob/0.12.0-dev/docs/architecture/adr/028-facade-boundary-orchestrators-declarative-enforcement.md#decision-10)

<!-- TOC START -->

- [Problema](#problema)
- [Objetivos](#objetivos)
- [Não objetivos](#nao-objetivos)
- [Usuários](#usuarios)
- [Requisitos](#requisitos)
- [Arquitetura](#arquitetura)
- [Migração e rollout](#migracao-e-rollout)
- [Critérios de aceite](#criterios-de-aceite)
- [Riscos](#riscos)
- [Questões em aberto para o operador](#questoes-em-aberto-para-o-operador)
- [Referências](#referencias)

<!-- TOC END -->

## Problema

A raiz de `flext_api` publica a fachada síncrona `FlextApi`, as letras, settings e config
([`__init__.py`](../../src/flext_api/__init__.py)), mas não publica nenhum dos dois
clientes. `FlextApiClient` e `FlextApiAsyncClient` só existem no subpacote
[`services`](../../src/flext_api/services/__init__.py). Quem precisa de HTTP assíncrono,
ou quer o cliente síncrono sem a fachada, importa o subpacote; quando a regra de import
recusa esse caminho, o consumidor fica sem rota.

A fachada também não oferece o assíncrono por MRO: as partes síncrona e assíncrona
definem o mesmo método `request`
([`request.py:27`](../../src/flext_api/services/_services/request.py),
[`async_request.py:28`](../../src/flext_api/services/_services/async_request.py)),
uma com `def` e a outra com `async def`, e não podem estar na mesma MRO.

Dois pontos de estrutura somam ao problema:

- `FlextApi` constrói o próprio cliente numa propriedade
  ([`api.py:37-55`](../../src/flext_api/api.py)); a ADR-019, Decisão 2, diz que `api.py`
  é só a fachada MRO e não constrói implementação. A porta síncrona `p.Api.Requester` e
  a porta de credencial `p.Api.CallCredentials` já existem desde a
  [flext-api #265](https://github.com/flext-sh/flext-api/pull/265)
  ([`_protocols/ports.py`](../../src/flext_api/_protocols/ports.py)); não há porta
  assíncrona.
- As letras `d`, `e`, `h`, `r` e `x` vêm do `flext_web`
  ([`__init__.py:15`](../../src/flext_api/__init__.py)), e `u` e `m` herdam de
  `FlextWebUtilities` e `FlextWebModels`
  ([`utilities.py:19`](../../src/flext_api/utilities.py),
  [`models.py:20`](../../src/flext_api/models.py)), e `flext-web` continua nas
  dependências ([`pyproject.toml:25`](../../pyproject.toml)). O cliente instala o
  servidor web.

## Objetivos

- Todo uso de HTTP de saída entra por `from flext_api import …`.
- O assíncrono tem uma rota na raiz com o mesmo contrato de resultado do síncrono.
- O cliente herda só do `flext-cli`.

## Não objetivos

- Os requisitos de comportamento do cliente (credencial, prazo, TLS, conexões): são do
  PRD de HTTP de saída.
- Retry, circuit breaker, cache, HTTP/3, GraphQL, WebSocket, descoberta OpenAPI.
- Um segundo cliente para o mesmo modo (síncrono ou assíncrono).

## Usuários

| Usuário                                  | Necessidade                                                         |
| ---------------------------------------- | ------------------------------------------------------------------- |
| Pacotes acima (`flext-auth`, Oracle OIC e WMS) | Requisitar pela porta, sem conhecer a classe do cliente       |
| Serviço de consumidor síncrono           | `FlextApi` na raiz                                                  |
| Serviço de consumidor assíncrono         | Uma classe ou porta assíncrona na raiz                              |

## Requisitos

### Funcionais

| ID    | Prioridade | Requisito                                                                                                                         | Origem                       |
| ----- | ---------- | --------------------------------------------------------------------------------------------------------------------------------- | ---------------------------- |
| A-01  | Must       | `FlextApi` é a entrada síncrona na raiz; nenhum consumidor precisa de `FlextApiClient` para requisitar                             | PRD pai P-01, P-05           |
| A-02  | Must       | O cliente assíncrono é publicado na raiz por uma classe declarada num módulo raiz, que compõe por MRO a parte assíncrona e a base comum | PRD pai P-02 (b)          |
| A-03  | Should     | `p.Api` declara a porta assíncrona ao lado de `p.Api.Requester`, para o serviço do consumidor declarar `t.Port[...]` sem nomear a classe | PRD pai P-02 (c), ADR-019 D2 |
| A-04  | Must       | Depois de A-01 a A-03, o subpacote `services` não tem rota de consumidor: o codemod reescreve todo import dele para a raiz          | PRD pai P-03                 |
| A-05  | Must       | As letras e a base de serviço herdam do `flext-cli`; nenhum módulo lê um nome `Web`                                               | ADR-040 item 11 (aceito); PRD de reuso hierárquico |
| A-06  | Should     | A fachada recebe o requisitante como porta, com a implementação síncrona como factory, em vez de construí-lo numa propriedade       | ADR-019 D2                   |

### Não funcionais

| ID    | Prioridade | Requisito                                                                                                    |
| ----- | ---------- | ------------------------------------------------------------------------------------------------------------ |
| AN-01 | Must       | `from flext_api import FlextApi` carrega menos de 100 módulos em processo novo                               |
| AN-02 | Must       | Importar a raiz não carrega a biblioteca HTTP; ela carrega na primeira chamada                               |
| AN-03 | Must       | A instalação do `flext-api` não traz servidor web                                                             |

## Arquitetura

```mermaid
flowchart BT
    cli[flext-cli: letras e base] --> letters[flext_api c, t, p, m, u, s]
    letters --> base[parte comum: codec, URL, resposta]
    base --> sync[parte síncrona]
    base --> async[parte assíncrona]
    sync --> facade[FlextApi na raiz]
    async --> asyncroot[classe assíncrona na raiz]
    ports[p.Api.Requester e porta assíncrona] -.-> facade
    ports -.-> asyncroot
```

- As partes ficam onde estão (`services/_services`); o que muda é a rota pública.
- A classe assíncrona da raiz é a forma (b) do PRD pai: a mesma MRO de
  `FlextApiAsyncClient` hoje, declarada num módulo que a raiz publica.
- A porta (A-03) é a forma (c): o pacote de cima declara `t.Port[p.Api...]` e o serviço
  dono escolhe a implementação; o nome da classe não aparece numa letra.
- O síncrono não ganha classe nova: `FlextApi` já cobre os verbos HTTP.

Medidas da ADR-040 em 24/12 (módulos carregados): `from flext_api import FlextApi`,
738 com `flext-web` e 696 sem ele. Os dois números estão acima do orçamento AN-01; o
orçamento depende da forma de carregamento e das fatias 2 e 3 do PRD de reuso
hierárquico, que mediu 668 módulos para `m` e 1.076 para `u` do `flext-api` na mesma data.

## Migração e rollout

1. Feito: a [flext-api #265](https://github.com/flext-sh/flext-api/pull/265) entrou em
   `0.12.0-dev` no commit `3db9c909` (portas de credencial e requisitante, settings
   efetivos, conexões reutilizadas, `httpx2`).
2. A-02 e A-03 na mesma PR, com testes pelo contrato público (servidor loopback).
3. A-05: trocar a base `flext-web` pela `flext-cli`, com `make upg` e o consumidor que lê
   uma constante herdada do servidor corrigido na mesma entrega (ADR-040, consequências).
4. A-04: `make upg` nos consumidores; o codemod reescreve os imports; o protocolo HTTP
   local de cada consumidor sai no mesmo PR.

## Critérios de aceite

| ID    | Requisito   | Condição observável                                                                                           |
| ----- | ----------- | ------------------------------------------------------------------------------------------------------------- |
| AC-01 | A-01, A-02  | Os testes do `flext-api` fazem chamadas síncronas e assíncronas a um servidor loopback importando só a raiz    |
| AC-02 | A-04        | Depois do `make mod`, nenhum consumidor conhecido importa `flext_api.services`, e o `make gen` dele passa      |
| AC-03 | A-05, AN-03 | A instalação travada do `flext-api` não contém `flext-web`, FastAPI nem Uvicorn                                |
| AC-04 | AN-01       | O portão de import em processo novo passa para `FlextApi`                                                      |
| AC-05 | todos       | `make check` e `make tests` passam no `flext-api` e nos membros acima dele                                     |

## Riscos

| Risco                                                                                   | Resposta                                                                        |
| --------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------- |
| Outra frente tinha patches não publicados nos mesmos arquivos da #265                    | Refazê-los sobre `3db9c909`                                                     |
| `verify_ssl=False` passa a valer com a #265                                             | Procurar a opção em cada consumidor antes do `make upg`                         |
| A porta assíncrona sem consumidor seria código sem uso                                  | A-03 entra só com o primeiro serviço que a declara                              |

## Questões em aberto para o operador

1. Forma do assíncrono na raiz: só a classe (A-02), ou classe e porta (A-02 e A-03)?
   Recomendação: as duas, porque a porta permite apagar o protocolo HTTP local do
   consumidor e a classe é a factory da porta.
2. Nome público da classe assíncrona: manter `FlextApiAsyncClient` ou nomear pela
   capacidade, ao lado de `FlextApi`?
3. A-06 muda como a fachada recebe o cliente: aceitar agora, sobre a #265 já integrada,
   ou junto com A-05?

## Referências

- Código na revisão `3db9c909`: [`api.py`](../../src/flext_api/api.py),
  [`__init__.py`](../../src/flext_api/__init__.py),
  [`services/`](../../src/flext_api/services/), [`pyproject.toml`](../../pyproject.toml).
- [flext-api #265](https://github.com/flext-sh/flext-api/pull/265), integrada em `3db9c909`.
- [flext #1000](https://github.com/flext-sh/flext/pull/1000): ADR-040 e PRD de HTTP de saída, integrados.
- PRD pai: requisitos P-01, P-02, P-03 e P-05.
