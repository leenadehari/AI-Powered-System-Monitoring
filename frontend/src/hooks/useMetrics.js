import { useEffect, useRef, useState } from "react";

export default function useMetrics(initial = null) {
  const [metric, setMetric] = useState(initial);
  const [connected, setConnected] = useState(false);
  const socketRef = useRef(null);

  useEffect(() => {
    const protocol = location.protocol === "https:" ? "wss:" : "ws:";
    const socket = new WebSocket(`${protocol}//${location.host}/ws/metrics`);
    socketRef.current = socket;
    socket.onopen = () => setConnected(true);
    socket.onclose = () => setConnected(false);
    socket.onmessage = (event) => {
      const message = JSON.parse(event.data);
      if (message.type === "metrics") setMetric(message.data);
    };
    return () => socket.close();
  }, []);

  return { metric, connected };
}
