CAPTURADOR WEBSOCKET - EURUSD-OTC v1
=====================================

1) Descomprime el ZIP en una carpeta nueva.
2) Ejecuta 1_ABRIR_CHROME.bat.
3) En el Chrome que se abre, inicia sesión normalmente.
4) Selecciona EURUSD-OTC y espera a que el gráfico cargue.
5) Sin cerrar Chrome, ejecuta 2_INICIAR_CAPTURA.bat.
6) Déjalo funcionar 5-10 minutos.
7) En el CMD del capturador pulsa Ctrl+C.
8) Comprime SOLO la carpeta capturas y envíame ese ZIP.

SEGURIDAD
- No envíes chrome_profile, cookies, session.json ni credenciales.
- Se redactan campos sensibles conocidos antes de guardar los frames.
- La captura es pasiva: no envía órdenes ni crea operaciones.
- ID 76 es la referencia conocida para EURUSD-OTC; también se busca el nombre.
- Capturar mensajes no demuestra que sean ticks individuales. Eso se
  determinará inspeccionando sus estructuras, marcas temporales y cadencia.

El programa registra mensajes de precio/tick/quote/vela/timeSync y frames
que identifican EURUSD-OTC o active_id=76. Otros mensajes WebSocket de IQ
Option quedan solo como resumen de nombre y tamaño.
