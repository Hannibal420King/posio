import assert from "node:assert/strict";
import { readFile } from "node:fs/promises";
import test from "node:test";
import vm from "node:vm";

const source = await readFile(
  new URL("../static/game/js/vortex.js", import.meta.url),
  "utf8",
);

async function loadStandaloneAdapter() {
  const window = {
    console: { warn() {} },
    location: { assign() {} },
  };
  const context = vm.createContext({
    URL,
    console,
    document: {},
    fetch: async () => ({
      ok: true,
      async json() {
        return { enabled: false };
      },
    }),
    Set,
    window,
  });
  vm.runInContext(source, context, { filename: "vortex.js" });
  await window.posioVortex.ready;
  return window.posioVortex;
}

test("accepts only a same-origin hosted Vortex SDK URL", async () => {
  const adapter = await loadStandaloneAdapter();
  const parsed = adapter._validateRuntimeConfig({
    enabled: true,
    vortexOrigin: "https://vortex.example",
    sdkUrl: "https://vortex.example/sdk/v1/vortex-game-sdk.js",
  });

  assert.equal(parsed.origin.origin, "https://vortex.example");
  assert.equal(
    parsed.sdkURL.href,
    "https://vortex.example/sdk/v1/vortex-game-sdk.js",
  );
});

test("allows local HTTP and standalone mode", async () => {
  const adapter = await loadStandaloneAdapter();

  assert.equal(adapter._validateRuntimeConfig({ enabled: false }), null);
  assert.equal(
    adapter._validateRuntimeConfig({
      enabled: true,
      vortexOrigin: "http://vortex.localhost:8180",
      sdkUrl: "http://vortex.localhost:8180/sdk/vortex-game-sdk.js",
    }).origin.origin,
    "http://vortex.localhost:8180",
  );
});

test("rejects foreign, credentialed, mutable, and insecure SDK locations", async () => {
  const adapter = await loadStandaloneAdapter();
  const invalidConfigs = [
    {
      enabled: true,
      vortexOrigin: "https://vortex.example",
      sdkUrl: "https://cdn.example/sdk/v1/vortex-game-sdk.js",
    },
    {
      enabled: true,
      vortexOrigin: "https://user:password@vortex.example",
      sdkUrl: "https://vortex.example/sdk/v1/vortex-game-sdk.js",
    },
    {
      enabled: true,
      vortexOrigin: "https://vortex.example",
      sdkUrl: "https://vortex.example/sdk/v1/vortex-game-sdk.js?version=next",
    },
    {
      enabled: true,
      vortexOrigin: "http://vortex.example",
      sdkUrl: "http://vortex.example/sdk/v1/vortex-game-sdk.js",
    },
  ];

  for (const config of invalidConfigs) {
    assert.throws(() => adapter._validateRuntimeConfig(config), /unsafe SDK URL/);
  }
});
