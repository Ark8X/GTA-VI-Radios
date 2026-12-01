(function GTA6RadioBridge() {
    if (!window.Spicetify || !Spicetify.Player || !Spicetify.Player.playUri) {
        setTimeout(GTA6RadioBridge, 300);
        return;
    }

    const WS_URL = "ws://127.0.0.1:48765";
    let ws = null;

    function connect() {
        try {
            ws = new WebSocket(WS_URL);
            ws.onmessage = (event) => {
                try {
                    const data = JSON.parse(event.data);
                    if (data && data.uri) {
                        const options = data.trackUri ? { skipTo: { uri: data.trackUri } } : {};
                        Spicetify.Player.playUri(data.uri, {}, options);
                    }
                } catch (e) {
                    console.error("[GTA6RadioBridge] Parse error:", e);
                }
            };
            ws.onclose = () => {
                ws = null;
                setTimeout(connect, 2000);
            };
            ws.onerror = () => {
                if (ws) ws.close();
            };
        } catch (e) {
            setTimeout(connect, 2000);
        }
    }

    connect();
})();
