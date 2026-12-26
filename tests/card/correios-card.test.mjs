import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { test } from "node:test";
import vm from "node:vm";

const SOURCE = readFileSync(
  new URL("../../custom_components/correios/www/correios-card.js", import.meta.url),
  "utf-8",
);

class HTMLElement {
  attachShadow() {
    this.shadowRoot = { innerHTML: "", querySelectorAll: () => [] };
  }
}

const loadCard = () => {
  const elements = new Map();
  vm.runInNewContext(SOURCE, {
    HTMLElement,
    console: { info() {} },
    customElements: {
      define: (name, element) => elements.set(name, element),
      get: (name) => elements.get(name),
    },
    window: {},
  });
  return elements.get("correios-card");
};

const entity = (translation_key, state, attributes = {}) => ({
  translation_key,
  state,
  attributes,
});

const PACKAGE = entity("package", "Objeto em transferência", {
  tracking_code: "AA111111111BR",
});

const hassWith = (language, entities) => {
  const ids = Object.fromEntries(
    entities.map((item, index) => [`sensor.entity_${index}`, item]),
  );
  return {
    locale: { language },
    states: ids,
    entities: Object.fromEntries(
      Object.entries(ids).map(([entity_id, { translation_key }]) => [
        entity_id,
        { entity_id, translation_key, platform: "correios" },
      ]),
    ),
  };
};

const createCard = () => {
  const card = new (loadCard())();
  card.setConfig({});
  return card;
};

const render = (language, entities) => {
  const card = createCard();
  card.hass = hassWith(language, entities);
  return card.shadowRoot.innerHTML;
};

for (const [language, waiting] of [
  ["pt-BR", "Aguardando a lista do site dos Correios"],
  ["en", "Waiting for the list from the Correios website"],
]) {
  test(`unconfirmed packages show neither a count nor an empty list (${language})`, () => {
    const html = render(language, [
      entity("packages_in_transit", "unknown"),
      entity("sent_packages_in_transit", "unknown"),
      entity("package", "unavailable"),
    ]);
    assert.match(html, new RegExp(`secondary="${waiting}"`));
    assert.doesNotMatch(html, /class="empty"/);
  });
}

test("counts that are unavailable show neither a count nor an empty list", () => {
  const html = render("pt-BR", [entity("packages_in_transit", "unavailable")]);
  assert.match(html, /Aguardando a lista do site dos Correios/);
  assert.doesNotMatch(html, /em trânsito|Nenhum pacote/);
});

test("a partial list shows the known packages without a count", () => {
  const html = render("pt-BR", [entity("packages_in_transit", "unknown"), PACKAGE]);
  assert.match(html, /AA111111111BR/);
  assert.doesNotMatch(html, /\d em trânsito/);
});

test("confirmed packages are counted", () => {
  const html = render("pt-BR", [
    entity("packages_in_transit", "1"),
    entity("next_delivery", "unknown"),
    PACKAGE,
  ]);
  assert.match(html, /secondary="1 em trânsito"/);
});

test("no package and a count of 0 is an empty list", () => {
  const html = render("pt-BR", [entity("packages_in_transit", "0")]);
  assert.match(html, /secondary="0 em trânsito"/);
  assert.match(html, /Nenhum pacote sendo acompanhado\./);
});

test("the card updates when the packages are confirmed", () => {
  const card = createCard();
  card.hass = hassWith("pt-BR", [entity("packages_in_transit", "unknown")]);
  card.hass = hassWith("pt-BR", [entity("packages_in_transit", "0")]);
  assert.match(card.shadowRoot.innerHTML, /secondary="0 em trânsito"/);
});
