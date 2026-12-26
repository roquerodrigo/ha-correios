# Changelog

## [2.0.0](https://github.com/roquerodrigo/ha-correios/compare/v1.3.2...v2.0.0) (2026-12-26)

Esta versão exige o Home Assistant 2026.12.3 e não remove mais pacotes quando a lista do site dos Correios vem incompleta após uma reinicialização.

### Mudanças incompatíveis

- A versão mínima do Home Assistant passa a ser a 2026.12.3; atualize o Home Assistant antes de instalar esta versão. ([#59](https://github.com/roquerodrigo/ha-correios/pull/59))

### Melhorias

- Sem a lista completa de pacotes, as contagens e a próxima entrega não mostram valores possivelmente falsos, e o card informa que está aguardando. ([#59](https://github.com/roquerodrigo/ha-correios/pull/59))
- Automações criadas a partir do exemplo do README devem incluir `not_to` com `unavailable` e `unknown`, evitando notificações vazias quando o site cai. ([#59](https://github.com/roquerodrigo/ha-correios/pull/59))
- Os erros exibidos na página da integração passam a ser traduzidos, e os campos dos formulários ganham descrições. ([#59](https://github.com/roquerodrigo/ha-correios/pull/59))
- As entidades passam a informar o ícone no atributo `icon`. ([#59](https://github.com/roquerodrigo/ha-correios/pull/59))
- Ao renomear a conta, o nome do dispositivo é atualizado na recarga seguinte. ([#59](https://github.com/roquerodrigo/ha-correios/pull/59))
- A integração passa a declarar sua categoria e sua conectividade com a nuvem. ([#59](https://github.com/roquerodrigo/ha-correios/pull/59))

### Correções

- Uma lista vazia ou incompleta do site após reiniciar ou recarregar não remove mais pacotes nem os anuncia depois como novos. ([#59](https://github.com/roquerodrigo/ha-correios/pull/59))
- Mudanças ocorridas durante uma queda longa do site, inclusive entregas, não são mais perdidas pelas automações. ([#59](https://github.com/roquerodrigo/ha-correios/pull/59))
- A entidade de evento não repete mais a última mudança quando a consulta seguinte falha. ([#59](https://github.com/roquerodrigo/ha-correios/pull/59))
- O card aparece no painel mesmo que o site dos Correios esteja fora do ar na inicialização. ([#59](https://github.com/roquerodrigo/ha-correios/pull/59))
- Trocar as credenciais recarrega a integração uma única vez, sem duplicar os logins e as consultas ao site. ([#59](https://github.com/roquerodrigo/ha-correios/pull/59))
- Testar as credenciais no formulário não deixa mais sessões HTTP abertas. ([#59](https://github.com/roquerodrigo/ha-correios/pull/59))
- Os erros de consulta informam o motivo da falha sem expor endereços que poderiam conter o identificador da sessão. ([#59](https://github.com/roquerodrigo/ha-correios/pull/59))
- Falhas temporárias de consulta dentro do período de tolerância não geram mais avisos repetidos no log. ([#59](https://github.com/roquerodrigo/ha-correios/pull/59))
- Os diagnósticos não incluem mais cidades nem o título da conta e podem ser baixados mesmo quando a integração não carrega. ([#59](https://github.com/roquerodrigo/ha-correios/pull/59))

## [1.3.2](https://github.com/roquerodrigo/ha-correios/compare/v1.3.1...v1.3.2) (2026-12-14)

A integração passa a exigir o Home Assistant 2026.12.2 e deixa de gerar o aviso de depreciação ao registrar o dispositivo da conta.

### Mudanças incompatíveis

- A versão mínima do Home Assistant sobe para 2026.12.2; atualize o Home Assistant antes de instalar esta versão da integração. ([#56](https://github.com/roquerodrigo/ha-correios/pull/56))

### Correções

- Corrige o aviso de depreciação do Home Assistant exibido a cada inicialização ao registrar o dispositivo da conta, uso que deixaria de funcionar no Home Assistant 2027.12. ([#56](https://github.com/roquerodrigo/ha-correios/pull/56))

## [1.3.1](https://github.com/roquerodrigo/ha-correios/compare/v1.3.0...v1.3.1) (2026-11-26)

### Correções

- O ícone e o logo da integração agora têm as resoluções exigidas pelo Home Assistant, o que evita que o HACS recuse a integração na validação. ([#51](https://github.com/roquerodrigo/ha-correios/pull/51))

## [1.3.0](https://github.com/roquerodrigo/ha-correios/compare/v1.2.1...v1.3.0) (2026-11-25)

O card de pacotes foi redesenhado com os componentes nativos do Home Assistant e a linha do tempo do histórico foi corrigida.

### Melhorias

- O card de pacotes passa a usar os componentes nativos do Home Assistant, acompanhando o visual e o tema ativo, com retorno ao toque e navegação pelo teclado em cada pacote. ([#48](https://github.com/roquerodrigo/ha-correios/pull/48))

### Correções

- Na linha do tempo do histórico do card, o traço que liga os eventos não aparece mais por dentro dos círculos em temas com divisória translúcida. ([#48](https://github.com/roquerodrigo/ha-correios/pull/48))

## [1.2.1](https://github.com/roquerodrigo/ha-correios/compare/v1.2.0...v1.2.1) (2026-11-24)

### Correções

- O diagnóstico baixado deixou de expor o título da entrada, derivado do login da conta (CPF parcial, CNPJ ou e-mail); agora ele aparece redigido. ([#41](https://github.com/roquerodrigo/ha-correios/pull/41))

## [1.2.0](https://github.com/roquerodrigo/ha-correios/compare/v1.1.0...v1.2.0) (2026-11-11)

Cada pacote rastreado passa a ser um subdispositivo da conta, com novos sensores de previsão de entrega e de número de rastreio, e a versão mínima do Home Assistant sobe para 2026.10.4.

### Mudanças incompatíveis

- A integração passa a exigir o Home Assistant 2026.10.4 ou mais recente; atualize o Home Assistant antes de atualizar a integração. ([#35](https://github.com/roquerodrigo/ha-correios/pull/35))

### Novidades

- Cada pacote rastreado ganha o sensor de previsão de entrega, desconhecido quando os Correios não informam a data, e o sensor de número de rastreio. ([#35](https://github.com/roquerodrigo/ha-correios/pull/35))

### Melhorias

- Cada pacote rastreado aparece como subdispositivo da conta, com o nome Pacote seguido do código; os sensores existentes mantêm o mesmo identificador. ([#35](https://github.com/roquerodrigo/ha-correios/pull/35))
- O subdispositivo de um pacote ainda rastreado não pode ser excluído manualmente; o de um pacote que saiu da listagem pode. ([#35](https://github.com/roquerodrigo/ha-correios/pull/35))

## [1.1.0](https://github.com/roquerodrigo/ha-correios/compare/v1.0.2...v1.1.0) (2026-10-02)


### Funcionalidades

* **sensor:** exibe a unidade atual e a de destino do pacote ([fcf20d8](https://github.com/roquerodrigo/ha-correios/commit/fcf20d862ef17f6e8f570efbf987cf9b2834bd70))

## [1.0.2](https://github.com/roquerodrigo/ha-correios/compare/v1.0.1...v1.0.2) (2026-09-30)


### Correções de bugs

* **api:** acompanha a listagem paginada do site de rastreamento ([951f7ff](https://github.com/roquerodrigo/ha-correios/commit/951f7ff9d209e1c6ae819111a97ca66677b72a7a))


### Dependências de desenvolvimento

* **deps-dev:** bump ruff in the python-deps group ([cdf56e4](https://github.com/roquerodrigo/ha-correios/commit/cdf56e41219664cdeaa96aebe513a4ad0f6a6e03))


### Sistema de build

* **release:** atualiza o uv.lock pelo release-please ([3e1addc](https://github.com/roquerodrigo/ha-correios/commit/3e1addca67eedbec07e7f0b2385a12bc5569e889))

## [1.0.1](https://github.com/roquerodrigo/ha-correios/compare/v1.0.0...v1.0.1) (2026-09-25)


### Correções de bugs

* **coordinator:** mantém por uma hora os pacotes que somem da listagem ([589a551](https://github.com/roquerodrigo/ha-correios/commit/589a551082cf2cfbb33798d9983ff7c75e49a421))

## 1.0.0 (2026-09-22)


### Funcionalidades

* track the Correios packages tied to an account ([5ffc03c](https://github.com/roquerodrigo/ha-correios/commit/5ffc03c8e6786f9c8dd1e10232c317c4ff844f9a))


### Correções de bugs

* **card:** formata datas conforme as preferências do Home Assistant ([f077bb1](https://github.com/roquerodrigo/ha-correios/commit/f077bb11f838ebd589c18042b4700a7d60c27c54))
* **sensor:** expõe a próxima entrega como timestamp ([04e6a16](https://github.com/roquerodrigo/ha-correios/commit/04e6a163e244e412d29f74893d9084ba92c43ae2))


### Dependências de desenvolvimento

* **deps-dev:** bump ruff in the python-deps group ([0694e28](https://github.com/roquerodrigo/ha-correios/commit/0694e284815e798e01a41bbfce1fa7a5ee20771d))


### Documentação

* adota o português do Brasil como idioma do repositório ([d61fcc9](https://github.com/roquerodrigo/ha-correios/commit/d61fcc965247b0efa1c3dcbbfdfb44ef7a6daab9))
* aponta o crédito do template para o ha-integration-blueprint ([73a14f6](https://github.com/roquerodrigo/ha-correios/commit/73a14f6d95e19b7c9d1a3690ef7adc65a3475200))
* refresh CLAUDE.md ([5ed7e2e](https://github.com/roquerodrigo/ha-correios/commit/5ed7e2e7af5f9c99ae180699f8814d4464d1c6a2))

## Changelog
