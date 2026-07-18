(() => {
  "use strict";

  const CONFIG_ENDPOINT = "/api/vortex/config";
  const observedEvents = new Set([
    "posio.answer.submitted",
    "posio.answer.resolved",
  ]);

  let client = null;
  let clientPromise = null;
  let vortexOrigin = null;
  let sessionExpired = false;
  let panel = null;
  let identityText = null;
  let statusText = null;
  let actionButton = null;

  function isLocalHostname(hostname) {
    return (
      hostname === "localhost" ||
      hostname === "127.0.0.1" ||
      hostname === "[::1]" ||
      hostname.endsWith(".localhost")
    );
  }

  function validateRuntimeConfig(config) {
    if (!config || typeof config !== "object" || typeof config.enabled !== "boolean") {
      throw new Error("Vortex runtime config is invalid");
    }
    if (!config.enabled) {
      return null;
    }
    if (
      typeof config.vortexOrigin !== "string" ||
      typeof config.sdkUrl !== "string"
    ) {
      throw new Error("Vortex runtime config is incomplete");
    }

    const origin = new URL(config.vortexOrigin);
    const sdkURL = new URL(config.sdkUrl);
    const secureOrigin =
      origin.protocol === "https:" ||
      (origin.protocol === "http:" && isLocalHostname(origin.hostname));
    const allowedSDKPath = /^\/sdk\/(?:v1\/)?vortex-game-sdk\.js$/;

    if (
      !secureOrigin ||
      origin.username ||
      origin.password ||
      origin.pathname !== "/" ||
      origin.search ||
      origin.hash ||
      origin.origin !== sdkURL.origin ||
      sdkURL.username ||
      sdkURL.password ||
      !allowedSDKPath.test(sdkURL.pathname) ||
      sdkURL.search ||
      sdkURL.hash
    ) {
      throw new Error("Vortex supplied an unsafe SDK URL");
    }

    return { origin, sdkURL };
  }

  function ensurePanel() {
    if (panel) {
      return;
    }

    panel = document.createElement("aside");
    panel.id = "vortex-panel";
    panel.setAttribute("aria-live", "polite");

    const copy = document.createElement("div");
    copy.className = "vortex-panel-copy";

    const brand = document.createElement("span");
    brand.className = "vortex-panel-brand";
    brand.textContent = "VORTEX";

    identityText = document.createElement("strong");
    identityText.textContent = "Connecting player";

    statusText = document.createElement("small");
    statusText.textContent = "Starting play session";

    actionButton = document.createElement("button");
    actionButton.type = "button";
    actionButton.className = "vortex-action-button";
    actionButton.textContent = "Return to Vortex";
    actionButton.addEventListener("click", () => {
      if (sessionExpired && vortexOrigin) {
        window.location.assign(`${vortexOrigin}/login`);
        return;
      }
      if (!client) {
        void retry();
        return;
      }
      void adapter.returnToVortex();
    });

    copy.append(brand, identityText, statusText);
    panel.append(copy, actionButton);
    document.body.append(panel);
  }

  function showReconnect(expired = false) {
    sessionExpired = expired;
    ensurePanel();
    identityText.textContent = expired ? "Session expired" : "Vortex unavailable";
    statusText.textContent = expired
      ? "Sign in again to reconnect"
      : "Check the connection and retry";
    actionButton.textContent = expired ? "Reconnect Vortex" : "Retry connection";
    actionButton.disabled = false;
  }

  function safePlayerName(context) {
    const candidate = String(
      context.user.displayName || context.user.handle || "Vortex player",
    ).trim();
    return Array.from(candidate).slice(0, 50).join("") || "Vortex player";
  }

  function applyVortexPlayer(context) {
    const form = document.querySelector(".create-player-form");
    const username = form?.querySelector('input[name="username"]');
    const playButton = form?.querySelector('button[name="game_slug"]');
    if (!form || !username || !playButton) {
      return false;
    }

    username.value = safePlayerName(context);
    statusText.textContent = "Joining with your Vortex identity";
    form.requestSubmit(playButton);
    return true;
  }

  async function loadRuntimeConfig() {
    const response = await fetch(CONFIG_ENDPOINT, {
      credentials: "same-origin",
      cache: "no-store",
      headers: { Accept: "application/json" },
    });
    if (!response.ok) {
      throw new Error("Vortex runtime config is unavailable");
    }
    return validateRuntimeConfig(await response.json());
  }

  function reportIntegrationError(error) {
    const code = error && typeof error.code === "string" ? error.code : "UNKNOWN";
    if (window.console && typeof window.console.warn === "function") {
      window.console.warn("Vortex integration error:", code);
    }
    if (code === "GAME_SESSION_REQUIRED" || code === "SESSION_REVOKED") {
      showReconnect(true);
    }
  }

  async function connect() {
    const runtime = await loadRuntimeConfig();
    if (!runtime) {
      return { enabled: false, identity: null };
    }

    vortexOrigin = runtime.origin.origin;
    ensurePanel();

    if (!client) {
      const sdk = await import(runtime.sdkURL.href);
      if (!sdk || typeof sdk.createVortexGameClient !== "function") {
        throw new Error("Vortex SDK module is invalid");
      }
      client = await sdk.createVortexGameClient({
        vortexOrigin,
        onSessionExpired: () => showReconnect(true),
        onError: reportIntegrationError,
      });
    }

    const context = await client.auth.context();
    sessionExpired = false;
    identityText.textContent =
      context.user.displayName || context.user.handle || "Vortex player";
    identityText.title = `Pairwise player ID: ${context.user.id}`;
    statusText.textContent = context.user.handle
      ? `@${context.user.handle}`
      : `Player ${context.user.id.slice(0, 8)}`;
    actionButton.textContent = "Return to Vortex";
    actionButton.disabled = false;

    applyVortexPlayer(context);
    return {
      enabled: true,
      identity: {
        id: context.user.id,
        handle: context.user.handle,
        displayName: context.user.displayName,
      },
    };
  }

  function initialize() {
    if (!clientPromise) {
      clientPromise = connect().catch((error) => {
        reportIntegrationError(error);
        showReconnect(sessionExpired);
        return { enabled: false, identity: null };
      });
    }
    return clientPromise;
  }

  async function retry() {
    if (actionButton) {
      actionButton.disabled = true;
      actionButton.textContent = "Connecting...";
    }
    clientPromise = null;
    adapter.ready = initialize();
    return adapter.ready;
  }

  const adapter = {
    ready: null,
    async trackObserved(key, attributes = {}, flush = false) {
      if (!observedEvents.has(key)) {
        throw new Error(`Undeclared Vortex event: ${key}`);
      }

      const state = await adapter.ready;
      if (!state.enabled || !client) {
        return null;
      }

      const eventID = client.events.track(key, attributes, {
        version: 1,
        value: 1,
      });
      if (flush) {
        await client.events.flush();
      }
      return eventID;
    },
    retry,
    async returnToVortex() {
      if (actionButton) {
        actionButton.disabled = true;
        actionButton.textContent = "Returning...";
      }

      await adapter.ready;
      if (client) {
        try {
          await client.events.flush();
        } catch {
          // Explicitly ending the session remains useful when event delivery fails.
        }
        try {
          await client.play.end("quit");
        } catch {
          // The validated platform route remains the safest recovery destination.
        }
        client.navigation.returnToVortex("/");
        return;
      }

      if (vortexOrigin) {
        window.location.assign(`${vortexOrigin}/`);
      }
    },
    _validateRuntimeConfig: validateRuntimeConfig,
  };

  window.posioVortex = adapter;
  adapter.ready = initialize();
})();
