# Guia de estilo de código

Convenções de estilo do projeto `ha-correios`. Antes de commitar,
execute `uv run ruff format --check .`, `uv run ruff check .` e
`uv run mypy` — todos precisam terminar sem erros.
Em seguida vem o `uv run pytest` (com o gate de cobertura de 90 %).

**Sempre leia este arquivo antes de adicionar ou reestruturar código.**

## Idioma

O `hacs.json` declara `"country": ["BR"]`: a integração só faz sentido no
Brasil, e por isso o idioma do repositório é o **português do Brasil**.

- **Tudo que é prosa lida por pessoas fica em pt-BR:**
  - Documentação: `README.md`, `CONTRIBUTING.md`, este arquivo, `CLAUDE.md`,
    qualquer outro Markdown, docstrings e comentários de código.
  - Histórico do Git: assunto e corpo dos commits, títulos e descrições de PR.
  - Releases: notas de release e `CHANGELOG.md`, inclusive os títulos de seção.
  - Comunicação pública: issues, comentários em issues e PRs, reviews,
    discussions, os templates de issue e o template de PR em `.github/`.
  - Metadados do repositório: a descrição no GitHub e o `description` do
    `pyproject.toml`.
- **O código continua em inglês**: nomes de arquivo, de classe, de função e de
  variável, nomes de branch, chaves de dicionário, strings identificadoras e
  mensagens de log. Tudo que uma ferramenta interpreta também é código: o tipo e
  o escopo do Conventional Commit (`feat(sensor): adiciona o prazo de entrega`),
  o rodapé `BREAKING CHANGE:`, ids de workflow e de job, labels.
- **Termos nativos do domínio mantêm o idioma original, no código e na prosa.**
  Eles são a linguagem ubíqua compartilhada com os usuários e com o site dos
  Correios; traduzi-los só obriga todo mundo a fazer o caminho de volta:
  `cpf`, `cnpj`, `cep`, `idCorreios`, nunca uma versão em inglês. O que envolve
  o termo segue em inglês. Identificadores perdem os acentos (`previsao`); a
  prosa e as strings traduzidas os mantêm (`previsão`).
- O idioma da conversa com o usuário nunca decide o que é gravado em disco.
- As strings voltadas ao usuário ficam apenas em
  `custom_components/correios/translations/{en,pt-BR}.json` — nunca fixas no
  Python. O `en.json` continua obrigatório ao lado do `pt-BR.json`.

## Organização de arquivos

- **A raiz da integração só tem os módulos que o Home Assistant procura pelo
  nome** (`__init__.py`, `config_flow.py`, `diagnostics.py`), além do `const.py`.
  Todo o resto fica em um pacote com o nome do seu conceito:

  | Pacote | Contém |
  |---|---|
  | `api/` | `client.py`, `http_response.py`, `parsers/` (resposta para modelo) e `exceptions/` |
  | `card/` | o registro do card do Lovelace nos dashboards |
  | `coordinators/` | um coordinator por arquivo |
  | `devices/` | os dispositivos da conta e de cada pacote |
  | `entities/` | as entidades base |
  | `event/`, `sensor/` | uma entidade por arquivo, e o `__init__.py` com `PARALLEL_UPDATES` e `async_setup_entry` |
  | `flows/` | o options flow e o formulário das credenciais |
  | `models/` | os tipos de dados, agrupados por assunto (`package/`, `config/`, `diagnostics/`) |
  | `registry/` | os pacotes que o Home Assistant já tem registrados |
  | `tracking/` | o que muda e o que falta de uma consulta para a outra |
  | `www/` | o card, servido em `/correios` |

- **Uma classe de nível superior por arquivo, sem exceções**: entidades, modelos,
  TypedDicts, enums e exceções. Uma plataforma é um pacote mesmo com uma única
  entidade.
- Agrupe por conceito e depois por tipo. Divida um pacote que comece a misturar
  dois assuntos, e não repita o nome dele nos arquivos de dentro
  (`models/package/event.py`, não `package_event.py`).
- Um pacote reexporta no `__init__.py` o que é usado fora dele, e quem está fora
  importa do pacote, não do arquivo.
- Uma função auxiliar fica no arquivo da classe que a utiliza, ou em um arquivo
  com o nome do que ela faz. Aliases `type` ficam junto do modelo que descrevem;
  os de JSON, em `models/json_types.py`.
- **O `__init__.py` do pacote da integração** conecta `async_setup_entry`,
  `async_unload_entry`, `async_remove_entry` e
  `async_remove_config_entry_device`, e nada mais.

## Modelos

- Um modelo é um **valor limpo**: `@dataclass(frozen=True, slots=True)` com
  campos e, no máximo, properties que só os leem.
- Nenhuma conversão dentro dele (`from_api`, `to_dict`), nenhum I/O e nada do Home
  Assistant. Um parser em `api/parsers/` transforma a resposta no modelo e
  confere os tipos. Um valor que o site não informa é `None`. O status do pacote
  e a descrição de um evento são a exceção: o site sempre os traz, e na falta
  deles o texto fica vazio.
- `TypedDict` só para o que é JSON de verdade: os dados e as opções da entry, os
  diagnósticos e os recursos de dashboard.

## Entidades: uma classe por entidade

- **Uma classe por entidade.** Toda entidade tem a sua própria classe dedicada —
  nunca compartilhe uma classe genérica parametrizada por uma subclasse de
  `EntityDescription` com campos chamáveis como `value_fn` ou `action_fn`.
  Codifique o comportamento da entidade diretamente na classe, via `@property` e
  constantes `_attr_*` de nível de classe.
- O motivo: cada entidade é um contrato distinto; misturá-las em uma classe
  genérica esconde o contrato atrás de indireção e desestimula o refinamento por
  entidade (ícones, atributos de estado, lógica própria).
- **Tudo o que descreve a entidade fica na classe dela**, inclusive o ícone
  (`_attr_icon`, ou uma propriedade `icon` quando ele acompanha o estado). Só o
  nome e os textos de estado ficam em `translations/`, um por idioma.

## Nomenclatura

- Classes públicas têm o prefixo `Correios`.
- Entidades concretas de plataforma terminam com o tipo da entidade:
  `CorreiosNextDeliverySensor`, `CorreiosPackageUpdateEvent`.
- Classes de exceção terminam com `Error`: `CorreiosApiClientError`,
  `…CommunicationError`, `…AuthenticationError`.
- Atributos / funções privados têm o prefixo `_`.

## Tipagem

**Tipagem estrita. Sem genéricos, sem `Any`.** O mypy (`uv run mypy`) impõe isso.

Proibidos: `typing.Any`, `object` como tipo de valor, `dict` / `list` / `tuple` /
`set` sem parâmetros, `dict[str, Any]`, `Mapping[str, Any]`.

Obrigatórios:

- Dataclasses imutáveis para os modelos e `TypedDict` para o que é JSON de
  verdade (veja "Modelos").
- Aliases `type` nomeados para estruturas recursivas / compartilhadas —
  `JsonPrimitive`, `JsonValue`, `JsonObject` em `models/json_types.py`.
- `frozenset[str]` / `tuple[str, ...]` para coleções fixas de strings.
- `cast("TypedDictName", value)` nas fronteiras com o framework do HA que nos
  entregam um tipo permissivo (por exemplo, `entry.data` é
  `MappingProxyType[str, Any]`).

Ao estreitar a assinatura de um callback fornecido pelo HA (por exemplo,
`async_step_user`), o mypy reporta `[override]` (violação de Liskov). Adicione
`# type: ignore[override]` com um comentário de uma linha explicando o
estreitamento deliberado — veja o `config_flow.py` para o exemplo canônico.

## Propriedades e `__init__`

- **Um valor fixo é uma constante `_attr_*` da classe; um valor que pode mudar é
  uma `@property`.** `translation_key`, `icon`, `device_class`, `state_class` e
  `entity_category` são constantes; `unique_id`, `device_info`, `available`, o
  estado e os atributos são properties.
- **Nunca atribua `_attr_*` no `__init__` nem em um método.** O estado que a
  própria entidade guarda é um campo privado lido por uma property.
- Quando o corpo do `__init__` só chamaria `super().__init__(...)`, omita o
  `__init__` por completo e deixe o Python herdar o da classe pai.

## Imports

- Sem `from __future__ import annotations`. O Python 3.14 só avalia as anotações
  quando elas são lidas, então um nome importado sob `TYPE_CHECKING` dispensa
  aspas. As aspas permanecem em `cast("Name", value)` e nos colchetes de uma
  classe base.
- Imports relativos (`from .module import …`, `from ..models import …`) são o
  padrão, e o `TID252` é ignorado no projeto inteiro.
- Mova os imports usados apenas para tipagem para um bloco `TYPE_CHECKING`
  (Ruff `TC001`/`TC003`).
- Comentários `noqa` são reservados a restrições inevitáveis do framework (por
  exemplo, `# noqa: ARG001` para parâmetros de callback do HA que precisam
  existir mas ficam sem uso). Documente o motivo na própria linha quando não for
  óbvio. Nunca silencie uma regra para "agradar o ruff" — corrija o código.

## Docstrings

- Toda classe, função e método públicos (inclusive `@property`) e todo
  `__init__` têm docstring. O Ruff impõe isso via `D102`/`D107`.
- As docstrings são escritas em **português do Brasil**, no modo descritivo
  ("Retorna o …", "Representa um …").
- Uma única frase costuma bastar. Descreva o *contrato* ou o *porquê*, não a
  implementação óbvia.
- Docstring de módulo no topo de todo arquivo `.py`.
- Evite repetir o tipo — a assinatura já faz isso.

## Comentários

- O padrão é **não comentar**. Adicione um comentário apenas quando o *porquê*
  não for óbvio pelo código: uma restrição oculta, um contorno, uma invariante
  sutil ou uma sobreposição deliberada do sistema de tipos.
- Nunca descreva *o que* o código faz — identificadores bem nomeados cuidam
  disso.
- **Sem divisores de seção** como `# --- API payloads ---` para agrupar
  declarações relacionadas. Se um arquivo tem tantas seções que você sente falta
  de separadores visuais, divida-o em vários arquivos.

## Logging

- Cada módulo usa o `LOGGER` de nível de pacote definido em `const.py`
  (`LOGGER: Logger = getLogger(__package__)`); nunca chame
  `logging.getLogger(...)` de forma avulsa.
- As mensagens de log são código: ficam em **inglês**.
- Use **formatação `%` tardia**, nunca f-strings — elas forçam a interpolação da
  string mesmo quando o nível está filtrado:

  ```python
  LOGGER.warning("Refresh failed: %s", exception)   # ✓
  LOGGER.warning(f"Refresh failed: {exception}")    # ✗
  ```

- Níveis:
  - `debug` — o que se repete a cada consulta: resumos, itens ignorados e falhas
    dentro do período de tolerância. Depois dele, o próprio coordinator registra
    a falha uma vez, e a volta também.
  - `info` — eventos únicos do ciclo de vida.
  - `warning` — uma condição recuperável que o usuário precisa conhecer e que não
    se repete a cada consulta.
  - `error` / `exception` — falhas irrecuperáveis no ciclo atual; use
    `exception` com exceções capturadas dentro de blocos `except` para obter o
    traceback completo.
- Nunca registre segredos em log, nem URLs, formulários ou respostas inteiras.
  Quando a exceção original pode citá-los, levante a nossa com `from None`: com
  `from exception` o traceback ainda os imprime.

## Mensagens de erro

- Formato: `"Failed to <verb> <object>: <cause>"`, em que `<cause>` é a exceção
  ou um motivo curto. Mantenha-as curtas e fáceis de localizar com grep.
- Normalize as entradas antes da chamada de rede, para que os erros voltados
  ao usuário apontem para a entrada, e não para um traceback posterior (o
  `config_flow` remove os espaços do usuário antes de contatar a API).
- As exceções próprias seguem a mesma hierarquia:
  `CorreiosApiClientError` (base) → `…CommunicationError` (timeout, conexão,
  DNS, status HTTP de erro), `…AuthenticationError` (HTTP 401 do formulário de
  login) e `…ListingExpiredError`. Encapsule os erros crus do upstream na
  fronteira do cliente da API; tudo acima dele captura apenas a hierarquia
  própria.
- As mensagens citam o caminho da requisição, nunca a URL completa.

## Coordinator e dados de runtime

- Todo o estado da API passa por `entry.runtime_data: CorreiosData`
  (`models/runtime_data.py`). Nunca guarde estado da integração em `hass.data`
  (a única exceção é a sentinela `_STATIC_PATH_REGISTERED_KEY` de
  `card/registration.py`, que vale por `hass`, não por entry).
- O `CorreiosPackagesCoordinator` é tipado como
  `DataUpdateCoordinator["CorreiosTrackedPackages"]` e recebe a entry, o cliente e
  os pacotes já registrados no construtor. Usa `always_update=False`: os modelos
  se comparam por valor, e o HA não reescreve estados quando nada mudou.
- Use `await coordinator.async_config_entry_first_refresh()` durante o
  `async_setup_entry` (e não `async_refresh()`) — uma primeira atualização que
  falha lança `ConfigEntryNotReady`, e o HA tenta novamente com backoff de forma
  automática.
- Mapeamento de erros dentro do `_async_update_data`:
  - Erros do cliente devolvem os últimos dados conhecidos durante
    `FAILURE_GRACE_PERIOD` (1 h) e só viram `UpdateFailed` depois disso.
  - Erros de autenticação → `ConfigEntryAuthFailed` — o HA cancela as
    atualizações seguintes e inicia o fluxo `SOURCE_REAUTH`.
  - Os dois levam uma `translation_key`, porque aparecem na página da integração.
- **A ausência de um pacote numa resposta não o remove.** Ele só sai depois de
  faltar durante todo o `MISSING_PACKAGE_GRACE_PERIOD` (veja "Pacotes que somem e
  voltam" no `CLAUDE.md`). Só o pacote entregue além da retenção, ou sem uma data
  legível, sai na hora.

## Config / options / repairs / diagnostics

- O `config_flow.py` contém os passos `user`, `reauth`, `reauth_confirm` e
  `reconfigure`, todos compartilhando um único `_async_validate` e o formulário de
  `flows/credentials_schema.py`.
- O `flows/options_flow.py` contém o `CorreiosOptionsFlow`, um
  `OptionsFlowWithReload`. Não registre um update listener: junto com o
  `async_update_reload_and_abort` ele recarrega a entry duas vezes. Novas chaves
  de opção entram no TypedDict `CorreiosOptionsData`, em
  `models/config/options_data.py`; o formulário grava números com casas decimais.
- Não existe `repairs.py`: a integração não registra issues. Adicione a
  plataforma junto com a primeira issue, com as strings em
  `issues.<issue_id>`.
- O `diagnostics.py` retorna `CorreiosDiagnosticsPayload`, sem o título da entry,
  e funciona também numa entry que falhou ao carregar. As chaves sensíveis
  entram na constante `TO_REDACT: frozenset[str]`.

## Traduções

- Dois locales: `en.json` e `pt-BR.json`. O `tests/test_translations.py`
  parametriza todos os locales e falha se os conjuntos de chaves aninhadas
  divergirem.
- As strings de opções ficam em `options.step.init`; as de fluxo, em
  `config.step.<step_id>`; os nomes de entidade, em
  `entity.<platform>.<key>.name`; os erros exibidos ao usuário, em
  `exceptions.<key>.message`. Todo campo de formulário tem uma `data_description`.

## Requisitos de publicação no HACS

O [Home Assistant Autopilot](https://github.com/marketplace/actions/home-assistant-autopilot) valida o
formato do repositório a cada push: o `hassfest`, as checagens de catálogo do
[Home Assistant Marketplace](https://contributors.home-assistant.io/marketplace/), o `hacs.json` e
as versões que ele declara. O [HACS action](https://hacs.xyz/docs/publish/action)
oficial e o [hassfest](https://developers.home-assistant.io/blog/2020/04/16/hassfest/)
também rodam como jobs próprios no `ci.yml`, sem chaves `ignore`, porque o
catálogo padrão do HACS pede os runs deles na submissão. Todas as checagens
precisam ficar verdes:

- **Uma integração por repositório**, localizada em
  `custom_components/<domain>/`.
- O `manifest.json` precisa declarar `domain`, `name`, `version`,
  `documentation`, `issue_tracker` e `codeowners`. A chave `version` é
  **obrigatória em integrações custom** (omita-a apenas em integrações do core)
  e precisa ser interpretável como `AwesomeVersion` — CalVer ou SemVer.
- O `manifest.json` também declara `integration_type`. JSON não aceita
  comentários, então a escolha fica registrada aqui: `service`, porque uma
  config entry representa uma conta em um serviço de nuvem.
- O `hacs.json`, na raiz do repositório, fixa a versão mínima do HA core pela
  chave `homeassistant`, igual à do `pyproject.toml` (veja o `CLAUDE.md`).
- O `hacs.json` declara `"country": ["BR"]` (ISO 3166-1 alpha-2): os Correios
  só existem no Brasil. Quem define outro país nas opções do HACS deixa de ver o
  repositório na loja; quem não define país, ou define o Brasil, continua vendo.
  É essa chave que torna o português do Brasil o idioma do repositório (veja
  "Idioma").
- Os assets de marca ficam em `custom_components/<domain>/brand/` — `icon.png`,
  `logo.png` (+ variantes `@2x`), com a marca dos Correios.
- Um `README.md` na raiz do repositório é obrigatório; o Marketplace e o HACS
  o exibem como a descrição da integração. O cabeçalho dele segue o layout
  abaixo.

O [release-autopilot](https://github.com/roquerodrigo/release-autopilot) cria a
tag dos releases a cada merge do pull request de release na `main`; o HACS exibe
aos usuários os cinco releases mais recentes do GitHub, então mantenha o
changelog fácil de localizar com grep.

## Cabeçalho do README

O `README.md` é lido no GitHub e na página do repositório no Marketplace do
Home Assistant. Ele abre com o título e, logo abaixo, os badges e o botão do
Marketplace, entre os marcadores que escondem o bloco no Marketplace:

```markdown
# <Título>

<!-- ha-marketplace:exclude-start -->
[![CI](https://github.com/roquerodrigo/<repo>/actions/workflows/ci.yml/badge.svg)](https://github.com/roquerodrigo/<repo>/actions/workflows/ci.yml)
[![GitHub release](https://img.shields.io/github/v/release/roquerodrigo/<repo>)](https://github.com/roquerodrigo/<repo>/releases/latest)
[![Sponsor](https://img.shields.io/badge/Sponsor-%E2%9D%A4-db61a2?logo=githubsponsors&logoColor=white)](https://github.com/sponsors/roquerodrigo)

[![Open your Home Assistant instance and open a repository in the Marketplace.](https://my.home-assistant.io/badges/marketplace_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=roquerodrigo&repository=<repo>&category=integration)
<!-- ha-marketplace:exclude-end -->
```

- `owner=` é sempre `roquerodrigo`; `repository=` é o nome do repositório.
- `category=integration` para uma integração; `category=plugin` para um
  repositório de card do Lovelace.
- O redirecionamento `hacs_repository` abre o Marketplace.
- Não há separador `---` depois do cabeçalho.
- As seções Instalação, Contribuindo e Licença também ficam entre os
  marcadores, porque só fazem sentido no GitHub. Como os títulos não ganham
  âncoras no Marketplace, o texto visível nunca depende de um link `#âncora`.

**Um repositório privado não recebe o botão do Marketplace.** O
`my.home-assistant.io` resolve o destino pela API pública do GitHub, então, em
um repositório privado, o botão cai em algo que não pode ser instalado. É o
mesmo motivo pelo qual as checagens de catálogo pulam esses repositórios.
Adicione o botão quando, e somente quando, o repositório se tornar público.

## Quality scale

- O `quality_scale.yaml` é **opcional** e este repositório não o inclui. Ele só
  é obrigatório quando o `manifest.json` declara um nível de `quality_scale` — e,
  nesse caso, toda afirmação nele precisa ser honesta (`done` apenas quando a
  regra está de fato implementada; caso contrário, use `todo`/`exempt`).
- O objetivo é aplicar as [regras Bronze/Silver/Gold](https://developers.home-assistant.io/docs/core/integration-quality-scale/)
  pertinentes à integração; Platinum é uma aspiração, não um gate de review.

## Hooks de pre-commit

O `pre-commit` é uma dependência de desenvolvimento (`pyproject.toml`), e o
`.pre-commit-config.yaml` executa ruff format, ruff check e mypy como **hooks
locais via `uv run`**, de modo que todo commit usa exatamente as versões de
ferramenta fixadas em `pyproject.toml`/`uv.lock` — as mesmas que o CI resolve.
Nunca troque esses hooks por hooks espelhados (`ruff-pre-commit`,
`mirrors-mypy`): um hook espelhado carrega o seu próprio pin de versão, que se
desalinha silenciosamente do pin do projeto. Instale uma vez por clone:

```bash
pre-commit install
```

O hook executa, a cada commit, os mesmos gates de lint do CI. Só o dispense em
um `git commit --no-verify` de emergência e, logo em seguida, execute novamente
`scripts/lint` (ou os comandos diretos equivalentes).

## Conventional commits

Todos os commits seguem o [Conventional Commits](https://www.conventionalcommits.org/),
que o `release-autopilot` interpreta para incrementar a versão e escrever as
notas da release e o `CHANGELOG.md`:

| Tipo | Significado | Incremento |
|---|---|---|
| `feat` | Nova funcionalidade | minor |
| `fix` | Correção de bug | patch |
| `perf` | Melhoria de desempenho | patch |
| `deps` | Atualização de dependência | patch |
| `docs` | Apenas documentação | nenhum |
| `refactor` | Refatoração sem mudança de comportamento | nenhum |
| `test` | Mudança apenas em testes | nenhum |
| `ci` | Mudança de CI / ferramentas | nenhum |
| `chore` | Qualquer outra coisa (raramente) | nenhum |

- Linha de assunto: modo imperativo, em minúsculas, sem ponto final, **em
  português do Brasil**. O tipo e o escopo ficam sempre em inglês.
- Use escopos quando for útil:
  `fix(sensor): mapeia valores de interface fora do enum para None`.
- Um rodapé `BREAKING CHANGE:` (ou `!` após o tipo) incrementa a versão major.

## Lint e verificação

- A configuração do Ruff fica no `pyproject.toml` (`[tool.ruff]`), com
  `select = ["ALL"]`.
- A configuração do mypy fica no `pyproject.toml` (`[tool.mypy]`). Execute os
  dois com `uv run ruff check .` e `uv run mypy`.
- Após cada alteração, execute `uv run ruff format --check .`,
  `uv run ruff check .`, `uv run mypy`,
  `uv run pytest`,
  `node --check custom_components/correios/www/correios-card.js` e
  `node --test tests/card/correios-card.test.mjs`. Os gates
  espelham o CI. O `scripts/lint` é um wrapper fino que apenas encadeia esses
  seis comandos — executá-lo ou executar os
  comandos diretamente dá no mesmo; o wrapper existe para que CI, documentação e
  hábitos locais compartilhem uma única fonte da verdade.
- Os testes ficam em `tests/`, espelhando o layout de produção, e o
  `tests/test_compatibility.py` fixa o contrato com as instalações existentes. O gate de
  cobertura de 90 % (`pyproject.toml`, `[tool.pytest.ini_options]`) impede que
  código sem teste entre despercebido. Quando um teste exercita um estado
  impossível sob os novos tipos, atualize-o ou remova-o — nunca enfraqueça o
  tipo para satisfazer o teste.
