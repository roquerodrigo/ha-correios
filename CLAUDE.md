# CLAUDE.md

Orientações para agentes do Claude Code (claude.ai/code) que trabalham neste repositório.

## Sempre leia o `CODE_STYLE.md` primeiro

Antes de criar, renomear ou reestruturar qualquer arquivo/classe/função, **leia o [`CODE_STYLE.md`](./CODE_STYLE.md)**. Ele é a única fonte da verdade para as convenções: idioma, organização de arquivos, nomenclatura, tipagem, propriedades vs. `__init__`, imports, docstrings, comentários, padrão do coordinator, layout de repairs/diagnostics, traduções e fluxo de lint.

Para os assuntos voltados ao usuário (o que a integração faz, instalação, opções, entidades), consulte o [`README.md`](./README.md).

Este arquivo evita deliberadamente repetir essas regras — ele só acrescenta:

1. O fluxo de verificação que os agentes devem executar após cada alteração.
2. O raciocínio arquitetural que não é evidente apenas pelo `CODE_STYLE.md`.

## Idioma do repositório

O `hacs.json` declara `"country": ["BR"]`, então o idioma do repositório é o **português do Brasil**: documentação, docstrings, comentários, mensagens de commit, títulos e descrições de PR, changelog, templates de issue/PR e toda comunicação pública. O **código continua em inglês** (identificadores, nomes de arquivo e de branch, chaves, mensagens de log, tipo e escopo do Conventional Commit), e os termos nativos do domínio nunca são traduzidos. A regra completa está na seção "Idioma" do `CODE_STYLE.md`.

## Fluxo de verificação

**Após cada alteração de código, sempre execute o lint e depois os testes, nessa ordem, antes de declarar a tarefa concluída. Execute `scripts/lint` (um wrapper fino que apenas encadeia os comandos abaixo) ou execute-os diretamente:**

```bash
uv run ruff format --check .
uv run ruff check .
uv run mypy
uv run pytest
node --check custom_components/correios/www/correios-card.js
node --test tests/card/correios-card.test.mjs
```

- O lint executa `ruff format`, `ruff check` e `mypy` — todos configurados no `pyproject.toml`. Corrija qualquer falha e execute novamente antes de prosseguir.
- O `pytest` impõe um **gate de cobertura de 90 %** (`--cov-fail-under` no `pyproject.toml`).

Os dois gates espelham o CI (`.github/workflows/ci.yml`). Só os dispense quando a alteração literalmente não puder afetar lint nem testes (por exemplo, edições apenas no README).

## Versão do Home Assistant

O repositório usa sempre a versão **estável mais recente** do Home Assistant. Confira o PyPI e suba a versão antes de qualquer outra mudança. Ela aparece em três lugares que precisam ser iguais, e o `tests/test_versions.py` falha quando não são:

1. `homeassistant==<X.Y.Z>` no grupo `dev` do `pyproject.toml`.
2. `pytest-homeassistant[bluetooth]==<X.Y.Z>` no mesmo grupo. O Home Assistant publica o harness com o próprio número de versão. O extra `bluetooth` fixa o `habluetooth`, que o harness altera: sem ele, um lock novo resolve uma versão incompatível e todos os testes falham.
3. `"homeassistant": "<X.Y.Z>"` no `hacs.json`, o mínimo que o usuário precisa ter.

O `pytest` e o `pytest-asyncio` não são fixados diretamente, porque o harness já os fixa; o `pytest-cov` é, porque o harness não o traz. O Dependabot propõe o core e o harness num único PR, que fica vermelho até o `hacs.json` acompanhar.

## Contrato com as instalações existentes

O `tests/test_compatibility.py` fixa o que não pode mudar sem uma migração: os dados, as opções e o unique_id da entry, os unique ids e as translation keys das entidades, os identificadores dos dispositivos, os estados e atributos, e a URL e o tipo do card. Se um desses testes falhar, o errado é a mudança, não o teste. Um subdispositivo não pode trocar de pai nem ser convertido em dispositivo, então o identificador `(DOMAIN, código de rastreamento)` é definitivo.

## Convenções que não são evidentes pelo código

A integração segue o padrão `DataUpdateCoordinator` do HA. Algumas escolhas não ficam evidentes pela leitura de um único arquivo:

### Site dos Correios

- **Não existe API oficial.** O `api/client.py` opera o site público de rastreamento: o formulário de login único em `cas.correios.com.br` (um token `execution` oculto mais usuário/senha) e, em seguida, os endpoints JSON que o próprio JavaScript do site chama (`app/controle.php` para o status da sessão, `app/rastrocpfcnpj.php` para os pacotes). A autenticação é baseada em cookies, então o cliente **precisa** receber uma sessão criada com `async_create_clientsession` — a sessão compartilhada do Home Assistant misturaria os cookie jars. A sessão que o config flow cria para testar as credenciais usa `auto_cleanup=False` e é liberada com `detach()`.
- A listagem de pacotes responde a uma requisição anônima com um erro (`{"erro": true}`) ou com uma lista vazia (`[]`). Por isso o `async_get_packages` confere o status da sessão antes de confiar em uma resposta de erro ou vazia e faz login novamente quando a sessão expirou; apenas um login rejeitado (HTTP 401 do formulário de login) vira `CorreiosApiClientAuthenticationError` → `ConfigEntryAuthFailed` → reauth.
- A listagem é paginada por direção (25 objetos por página). A primeira requisição (`?cpfcnpj=`) monta a listagem no servidor e devolve a primeira página das duas direções junto com a `paginacao`; as demais páginas vêm de `?tipo=D|R&pagina=N`. Se o site descartar a listagem no meio da leitura (`codigo: SNAPSHOT_EXPIRADO`), o cliente a lê do zero uma única vez. A lista `semRastro` (objetos sem rastro nos últimos 180 dias) é ignorada.
- Os parsers em `api/parsers/` são o único lugar que conhece os nomes de campo do site (em português, com caixa inconsistente). Tudo acima deles trabalha com `CorreiosPackage` e `CorreiosPackageEvent`.
- As mensagens de erro do cliente citam só o caminho da requisição: a URL do login leva o ticket da sessão na query string e o id da sessão depois de um `;`.

### Pacotes que somem e voltam

- **O site às vezes devolve a listagem vazia ou incompleta para uma sessão válida.** Por isso a ausência numa única resposta não remove nenhum pacote: `tracking/missing_packages.py` soma o tempo em que cada um falta, e só quem falta durante todo o `MISSING_PACKAGE_GRACE_PERIOD` sai. Entre duas respostas conta no máximo um intervalo de consulta, então uma queda do site não gasta a carência.
- O payload do coordinator é `CorreiosTrackedPackages`: `packages`, por código de rastreamento, com os pacotes em trânsito mais os entregues dentro da opção `delivered_retention_days`; e `unconfirmed_codes`, os pacotes que o Home Assistant já tinha registrados e que o site ainda não listou desde o início. Um setup não tem consulta anterior com que comparar, e sem os registrados (`registry/package_registry.py`) uma listagem vazia logo depois de reiniciar ou recarregar apagaria todos os dispositivos, com os nomes e as áreas do usuário.
- Os `unconfirmed_codes` precisam estar no payload: com `always_update=False` o coordinator só avisa os listeners quando o payload muda, e sem eles o fim da carência não removeria nada.
- As entidades de um pacote sem confirmação são criadas e ficam indisponíveis. As contagens e a próxima entrega da conta ficam desconhecidas, porque os pacotes já listados não bastam para respondê-las.
- O `coordinator.latest_changes` guarda o que `tracking/changes.py` detectou em relação ao payload anterior e é esvaziado no começo de cada consulta, para que uma falha não repita as mudanças da anterior. Nada é anunciado na primeira atualização, nem quando um pacote sem confirmação volta. A entidade de evento grava o estado atual antes de cada anúncio, para que depois de uma queda o evento não saia direto de `unavailable`, transição que as automações ignoram.

### Dispositivos e entidades

- Cada pacote é um subdispositivo (`ChildDeviceInfo`) do dispositivo da conta, identificado por `(DOMAIN, tracking_code)`. Um subdispositivo só é aceito depois do dispositivo pai, e as plataformas adicionam entidades em paralelo, por isso o `async_setup_entry` registra o dispositivo da conta antes de carregar as plataformas e guarda o id dele em `runtime_data.account_device_id`. Subdispositivos não aparecem em `async_get_device_by_identifier`: use `async_get_child_device_by_identifier`.
- As entidades de um pacote herdam de `CorreiosPackageEntity` (`entities/package_entity.py`), que fornece o subdispositivo, a disponibilidade e o unique id `<entry_id>_package_<código>[_<chave>]`. O sensor de status não tem nome próprio e leva o nome do subdispositivo, mas mantém a `translation_key` `package`, da qual o card depende.
- O `sensor/__init__.py` adiciona os sensores de `PACKAGE_SENSOR_CLASSES` (status, previsão de entrega e número de rastreio) para cada código novo e remove dos registros os pacotes que deixaram de ser acompanhados, no setup e a cada atualização. O código de um sensor sai do unique id, porque um código de rastreamento não tem `_`; isso cobre os sensores de versões que não criavam subdispositivos.
- `coordinators/` e `tracking/` não importam `entities/` nem `registry/`, que dependem deles; é o que mantém os pacotes sem ciclos de import.

### Card e diagnósticos

- O card complementar fica em `www/correios-card.js` (web component vanilla sem build, com as traduções embutidas) e é servido em `/correios`. O `card/registration.py` o registra como **recurso de dashboard do Lovelace** com `?v=<versão da integração>-<resumo do conteúdo do card>` como cache-buster, de modo que um card editado invalida os caches do navegador mesmo sem mudança de versão — e não por `add_extra_js_url`, que disputa corrida com o frontend na inicialização; essa rota permanece apenas como fallback para recursos em modo YAML. O registro vem antes da primeira consulta, para que um site fora do ar não deixe os dashboards sem o card.
- O card descobre os sensores de pacote por `hass.entities` (`platform == "correios"`, `translation_key == "package"`), portanto depende de esses dois valores permanecerem estáveis, e esconde os que estão indisponíveis ou desconhecidos. Um sensor de contagem desconhecido indica que ainda há pacotes sem confirmação: o card mostra então que espera a lista do site, em vez de uma quantidade ou de uma lista vazia.
- O diagnostics nunca inclui códigos de rastreamento, lugares nem detalhes em texto livre: eles identificam a encomenda de uma pessoa. O título da entry fica de fora porque é derivado do usuário.
