/* eslint-disable react-refresh/only-export-components */
import React, { createContext, useContext, useEffect, useState, useRef, useCallback } from 'react';

const SocketContext = createContext();

export const useSocket = () => {
  const context = useContext(SocketContext);
  if (!context) throw new Error('useSocket debe usarse dentro de SocketProvider');
  return context;
};

export const SocketProvider = ({ children }) => {
  // Estados
  const [isConnected, setIsConnected] = useState(false);
  const [systemStatus, setSystemStatus] = useState({});
  const [currentSession, setCurrentSession] = useState(null);
  const [notifications, setNotifications] = useState([]);
  const [videoSocket, setVideoSocket] = useState(null);
  const [controlSocket, setControlSocket] = useState(null);
  const [recognitionMode, setRecognitionModeState] = useState(() => {
    try {
      const saved = window.localStorage.getItem('lsc_recognition_mode');
      return saved === 'letters' ? 'letters' : 'words';
    } catch {
      return 'words';
    }
  });
  const preferredModeRef = useRef(recognitionMode);

  // Referencias
  const videoSocketRef = useRef(null);
  const controlSocketRef = useRef(null);
  const reconnectTimeoutRef = useRef(null);
  const reconnectAttemptsRef = useRef(0);
  const isDisposedRef = useRef(false);

  const BACKEND_HOST =
    typeof window !== "undefined" ? window.location.hostname : "localhost";
  const BACKEND_URL =
    import.meta.env.VITE_BACKEND_WS || `ws://${BACKEND_HOST}:8000`;
  const MAX_RECONNECT_ATTEMPTS = 5;
  const RECONNECT_DELAY = 3000;

  // Agregar notificación
  const addNotification = useCallback((type, message) => {
    const notification = {
      id: Date.now() + Math.random(),
      type, // 'success', 'error', 'info', 'warning'
      message,
      timestamp: new Date().toLocaleTimeString()
    };

    setNotifications(prev => [notification, ...prev.slice(0, 4)]);

    setTimeout(() => {
      setNotifications(prev => prev.filter(n => n.id !== notification.id));
    }, 5000);
  }, []);

  const closeSocketSafely = useCallback((ws) => {
    if (!ws) return;
    ws.onopen = null;
    ws.onmessage = null;
    ws.onerror = null;
    ws.onclose = null;
    if (ws.readyState === WebSocket.OPEN || ws.readyState === WebSocket.CONNECTING) {
      ws.close();
    }
  }, []);

  // Conectar WebSockets
  const connectWebSockets = useCallback(() => {
    if (isDisposedRef.current) return;

    if (reconnectTimeoutRef.current) {
      clearTimeout(reconnectTimeoutRef.current);
      reconnectTimeoutRef.current = null;
    }

    if (reconnectAttemptsRef.current >= MAX_RECONNECT_ATTEMPTS) {
      console.error("Máximo de intentos de reconexión alcanzado");
      addNotification('error', 'No se pudo conectar al servidor. Recarga la página.');
      return;
    }

    console.log(`Conectando a backend: ${BACKEND_URL} (intento ${reconnectAttemptsRef.current + 1})`);

    // Cerrar conexiones previas sin disparar reconexiones en bucle
    closeSocketSafely(videoSocketRef.current);
    closeSocketSafely(controlSocketRef.current);

    // VIDEO SOCKET
    try {
      const vSocket = new WebSocket(`${BACKEND_URL}/ws/video`);
      videoSocketRef.current = vSocket;
      setVideoSocket(vSocket);

      vSocket.onopen = () => {
        if (isDisposedRef.current || videoSocketRef.current !== vSocket) return;
        console.log("Conectado al WebSocket de video");
        setIsConnected(true);
        reconnectAttemptsRef.current = 0;
        addNotification('success', 'Conectado al servidor de video');
      };

      vSocket.onmessage = (event) => {
        if (isDisposedRef.current || videoSocketRef.current !== vSocket) return;
        try {
          const data = JSON.parse(event.data);

          switch (data.type) {
            case 'init':
              setSystemStatus(prev => ({
                ...prev,
                camera_status: data.camera_status,
                model_info: data.model_info
              }));
              if (data.recognition_mode && preferredModeRef.current === data.recognition_mode) {
                setRecognitionModeState(data.recognition_mode);
              }
              break;

            case 'camera_status':
              setSystemStatus(prev => ({
                ...prev,
                camera_status: data.camera_status
              }));
              break;

            default:
              break;
          }
        } catch (error) {
          console.error("Error parseando mensaje de video:", error);
        }
      };

      vSocket.onerror = (error) => {
        if (isDisposedRef.current || videoSocketRef.current !== vSocket) return;
        console.error("Error en WebSocket de video:", error);
      };

      vSocket.onclose = (event) => {
        if (isDisposedRef.current || videoSocketRef.current !== vSocket) return;
        console.warn(`WS de video cerrado (código: ${event.code})`);
        setIsConnected(false);

        if (reconnectAttemptsRef.current < MAX_RECONNECT_ATTEMPTS) {
          reconnectAttemptsRef.current += 1;
          addNotification('warning', `Reconectando... (${reconnectAttemptsRef.current}/${MAX_RECONNECT_ATTEMPTS})`);
          reconnectTimeoutRef.current = setTimeout(connectWebSockets, RECONNECT_DELAY);
        }
      };
    } catch (error) {
      console.error("Error creando WebSocket de video:", error);
      addNotification('error', 'Error al crear conexión de video');
    }

    // CONTROL SOCKET
    try {
      const cSocket = new WebSocket(`${BACKEND_URL}/ws/control`);
      controlSocketRef.current = cSocket;
      setControlSocket(cSocket);

      cSocket.onopen = () => {
        if (isDisposedRef.current || controlSocketRef.current !== cSocket) return;
        console.log("Conectado al WebSocket de control");
        addNotification('success', 'Conectado al servidor de control');
        // Sincronizar el modo preferido del usuario al reconectar (evita volver a 'words' tras reinicios)
        if (preferredModeRef.current && preferredModeRef.current !== 'words') {
          cSocket.send(JSON.stringify({ command: 'set_mode', mode: preferredModeRef.current }));
        }
      };

      cSocket.onmessage = (event) => {
        if (isDisposedRef.current || controlSocketRef.current !== cSocket) return;
        try {
          const data = JSON.parse(event.data);

          switch (data.type) {
            case 'system_status':
              setSystemStatus(data);
              if (data.recognition_mode && preferredModeRef.current === data.recognition_mode) {
                setRecognitionModeState(data.recognition_mode);
              }
              break;

            case 'recognition_mode':
              if (data.mode) {
                setRecognitionModeState(data.mode);
              }
              if (data.message) {
                addNotification('info', data.message);
              }
              break;

            case 'camera_status':
              setSystemStatus(prev => ({
                ...prev,
                camera_status: data.camera_status
              }));
              if (data.success !== undefined) {
                addNotification(
                  data.success ? 'success' : 'error',
                  data.success ? 'Cámara cambiada correctamente' : 'Error cambiando cámara'
                );
              }
              break;

            case 'session_started':
              setCurrentSession(data.session_id);
              addNotification('success', `Sesión iniciada: ${data.session_id}`);
              break;

            case 'session_ended':
              setCurrentSession(null);
              addNotification('info', 'Sesión finalizada');
              break;

            case 'info':
              addNotification('info', data.message);
              break;

            case 'error':
              console.error("Error del backend:", data.message);
              addNotification('error', data.message);
              break;

            default:
              break;
          }
        } catch (error) {
          console.error("Error parseando mensaje de control:", error);
        }
      };

      cSocket.onerror = (error) => {
        if (isDisposedRef.current || controlSocketRef.current !== cSocket) return;
        console.error("Error en WebSocket de control:", error);
      };

      cSocket.onclose = () => {
        if (isDisposedRef.current || controlSocketRef.current !== cSocket) return;
        console.warn("WS de control cerrado");
      };
    } catch (error) {
      console.error("Error creando WebSocket de control:", error);
      addNotification('error', 'Error al crear conexión de control');
    }
  }, [BACKEND_URL, addNotification, closeSocketSafely]);

  useEffect(() => {
    isDisposedRef.current = false;
    reconnectAttemptsRef.current = 0;
    connectWebSockets();

    return () => {
      isDisposedRef.current = true;
      if (reconnectTimeoutRef.current) {
        clearTimeout(reconnectTimeoutRef.current);
        reconnectTimeoutRef.current = null;
      }
      closeSocketSafely(videoSocketRef.current);
      closeSocketSafely(controlSocketRef.current);
      videoSocketRef.current = null;
      controlSocketRef.current = null;
    };
  }, [connectWebSockets, closeSocketSafely]);

  const sendControlCommand = useCallback((command, data = {}) => {
    if (controlSocketRef.current?.readyState === WebSocket.OPEN) {
      const payload = { command, ...data };
      controlSocketRef.current.send(JSON.stringify(payload));
    } else {
      console.warn("WebSocket de control no está conectado");
      addNotification('warning', 'No hay conexión con el servidor de control');
    }
  }, [addNotification]);

  const getStatus = useCallback(() => {
    sendControlCommand('get_status');
  }, [sendControlCommand]);

  const resetClassifier = useCallback(() => {
    sendControlCommand('reset_classifier');
  }, [sendControlCommand]);

  const startSession = useCallback(() => {
    sendControlCommand('start_session');
  }, [sendControlCommand]);

  const stopSession = useCallback(() => {
    if (currentSession) {
      sendControlCommand('stop_session', { session_id: currentSession });
    } else {
      sendControlCommand('stop_session');
    }
  }, [sendControlCommand, currentSession]);

  const changeCamera = useCallback((payload) => {
    sendControlCommand('change_camera', payload);
  }, [sendControlCommand]);

  const setRecognitionMode = useCallback((mode) => {
    const normalized = mode === 'letters' ? 'letters' : 'words';
    preferredModeRef.current = normalized;
    setRecognitionModeState(normalized);
    try {
      window.localStorage.setItem('lsc_recognition_mode', normalized);
    } catch {
      // Ignorar si localStorage no está disponible
    }
    sendControlCommand('set_mode', { mode: normalized });
  }, [sendControlCommand]);

  const removeNotification = useCallback((id) => {
    setNotifications(prev => prev.filter(n => n.id !== id));
  }, []);

  const value = {
    isConnected,
    systemStatus,
    currentSession,
    notifications,
    videoSocket,
    controlSocket,
    recognitionMode,
    sendControlCommand,
    getStatus,
    resetClassifier,
    startSession,
    stopSession,
    changeCamera,
    setRecognitionMode,
    removeNotification,
    addNotification
  };

  return (
    <SocketContext.Provider value={value}>
      {children}
    </SocketContext.Provider>
  );
};
