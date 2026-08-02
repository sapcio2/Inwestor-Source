const DEFAULT_RECONNECT_DELAY_MS = 1500;
const DEFAULT_HEARTBEAT_MS = 25000;

function websocketUrl(path = "/api/v1/ws") {
  const scheme = window.location.protocol === "https:" ? "wss:" : "ws:";
  return `${scheme}//${window.location.host}${path}`;
}

class RealtimeClient {
  constructor({
    path = "/api/v1/ws",
    reconnectDelayMs = DEFAULT_RECONNECT_DELAY_MS,
    heartbeatMs = DEFAULT_HEARTBEAT_MS,
    onOpen = () => {},
    onClose = () => {},
    onMessage = () => {},
    onError = () => {},
  } = {}) {
    this.path = path;
    this.reconnectDelayMs = reconnectDelayMs;
    this.heartbeatMs = heartbeatMs;
    this.onOpen = onOpen;
    this.onClose = onClose;
    this.onMessage = onMessage;
    this.onError = onError;

    this.socket = null;
    this.reconnectTimer = null;
    this.heartbeatTimer = null;
    this.closedByUser = false;
    this.requestCounter = 0;
  }

  connect() {
    this.closedByUser = false;
    this.#clearReconnect();

    if (
      this.socket &&
      (
        this.socket.readyState === WebSocket.OPEN ||
        this.socket.readyState === WebSocket.CONNECTING
      )
    ) {
      return;
    }

    this.socket = new WebSocket(websocketUrl(this.path));

    this.socket.addEventListener("open", () => {
      this.#startHeartbeat();
      this.onOpen();
    });

    this.socket.addEventListener("message", (event) => {
      try {
        this.onMessage(JSON.parse(event.data));
      } catch (error) {
        this.onError(error);
      }
    });

    this.socket.addEventListener("error", (event) => {
      this.onError(event);
    });

    this.socket.addEventListener("close", (event) => {
      this.#stopHeartbeat();
      this.onClose(event);

      if (!this.closedByUser) {
        this.reconnectTimer = window.setTimeout(
          () => this.connect(),
          this.reconnectDelayMs,
        );
      }
    });
  }

  disconnect() {
    this.closedByUser = true;
    this.#clearReconnect();
    this.#stopHeartbeat();

    if (this.socket) {
      this.socket.close(1000, "Dashboard closed");
      this.socket = null;
    }
  }

  send(message) {
    if (!this.socket || this.socket.readyState !== WebSocket.OPEN) {
      return false;
    }

    this.socket.send(JSON.stringify(message));
    return true;
  }

  ping() {
    this.requestCounter += 1;
    return this.send({
      type: "system.ping",
      id: `dashboard-${this.requestCounter}`,
    });
  }

  #startHeartbeat() {
    this.#stopHeartbeat();
    this.heartbeatTimer = window.setInterval(
      () => this.ping(),
      this.heartbeatMs,
    );
  }

  #stopHeartbeat() {
    if (this.heartbeatTimer !== null) {
      window.clearInterval(this.heartbeatTimer);
      this.heartbeatTimer = null;
    }
  }

  #clearReconnect() {
    if (this.reconnectTimer !== null) {
      window.clearTimeout(this.reconnectTimer);
      this.reconnectTimer = null;
    }
  }
}

export {
  DEFAULT_HEARTBEAT_MS,
  DEFAULT_RECONNECT_DELAY_MS,
  RealtimeClient,
  websocketUrl,
};
