import cv2
import json
import math
import random
import serial
import threading
import time
from flask import Flask, Response, jsonify, render_template_string, request

import numpy as np

app = Flask(__name__)

# ==========================================
# 1. CONFIGURATION UART (RPi5 <-> STM32)
# ==========================================
UART_PORT = '/dev/serial0'  # Port UART GPIO sur RPi5 (ou /dev/ttyAMA0)
BAUD_RATE = 9600            # Identique à ton main.c (USART1_BRR = 417)

try:
    stm32 = serial.Serial(UART_PORT, BAUD_RATE, timeout=0.1)
    uart_connected = True
    print(f"[OK] UART ouvert sur {UART_PORT} à {BAUD_RATE} bauds")
except Exception as e:
    stm32 = None
    uart_connected = False
    print(f"[WARN] UART non disponible ({e}) - Mode simulation activé")

# ==========================================
# 2. ÉTAT GLOBAL DU ROBOT & WATCHDOG
# ==========================================
robot_state = {
    'cmd': 'S',
    'speed': 5,
    'last_heartbeat': time.time(),
    'connected': False,
    'x': 0.0,
    'y': 0.0,
    'z': 0.0,
    'target': None,
    'lidar_points': [],
}
state_lock = threading.Lock()
WATCHDOG_TIMEOUT = 0.4  # 400 ms sans signal -> Arrêt d'urgence


def send_uart(byte_char: str):
    """Envoie 1 caractère à la STM32 (F, B, L, R, S ou vitesse '0'-'9')."""
    if uart_connected and stm32 and stm32.is_open:
        try:
            stm32.write(byte_char.encode('ascii'))
        except Exception as e:
            print(f"[ERR UART] {e}")


def watchdog_and_lidar_loop():
    """Thread de sécurité + simulation LiDAR (remplaçable par le vrai LiDAR)."""
    angle_offset = 0.0
    while True:
        now = time.time()
        with state_lock:
            # Vérification perte de connexion téléphone
            if now - robot_state['last_heartbeat'] > WATCHDOG_TIMEOUT:
                if robot_state['cmd'] != 'S':
                    print("[URGENCE] Perte de connexion -> STOP moteurs !")
                    robot_state['cmd'] = 'S'
                    send_uart('S')
                robot_state['connected'] = False
            else:
                robot_state['connected'] = True

            # Simulation de 72 points LiDAR (360° tous les 5°)
            # TODO: Remplacer ce bloc par la lecture réelle de ton LiDAR
            points = []
            for deg in range(0, 360, 5):
                rad = math.radians(deg)
                dist = (
                    1.5
                    + 0.4 * math.sin(rad * 3 + angle_offset)
                    + random.uniform(-0.03, 0.03)
                )
                points.append((deg, round(dist, 2)))
            robot_state['lidar_points'] = points
            angle_offset += 0.1

        time.sleep(0.05)  # 20 Hz


threading.Thread(target=watchdog_and_lidar_loop, daemon=True).start()


# ==========================================
# 3. FLUX VIDÉO MJPEG (Caméra RPi5)
# ==========================================

def generate_frames():
    '''
    while True:
        # Image noire 640x360 avec texte "FLUX CAMERA SIMULE"
        frame = np.zeros((360, 640, 3), dtype=np.uint8)
        cv2.putText(
            frame,
            f"CAMERA ROBOT - CMD: {robot_state['cmd']}",
            (90, 180),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.9,
            (0, 255, 0),
            2,
        )
        ret, buffer = cv2.imencode('.jpg', frame)
        if ret:
            yield (
                b'--frame\r\n'
                b'Content-Type: image/jpeg\r\n\r\n'
                + buffer.tobytes()
                + b'\r\n'
            )
        time.sleep(0.1)
    '''
    #cap = cv2.VideoCapture(0)
    cap = cv2.VideoCapture("http://10.89.141.209:8080/video")
    cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 360)
    cap.set(cv2.CAP_PROP_FPS, 25)

    while True:
        success, frame = cap.read()
        if not success:
            time.sleep(0.1)
            continue
        # Compression JPEG à 65% pour zéro latence Wi-Fi
        ret, buffer = cv2.imencode(
            '.jpg', frame, [int(cv2.IMWRITE_JPEG_QUALITY), 65]
        )
        if ret:
            yield (
                b'--frame\r\n'
                b'Content-Type: image/jpeg\r\n\r\n'
                + buffer.tobytes()
                + b'\r\n'
            )


# ==========================================
# 4. INTERFACE WEB MOBILE (Format Paysage)
# ==========================================
HTML_PAGE = """
<!DOCTYPE html>
<html lang="fr">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0, maximum-scale=1.0, user-scalable=no">
<title>Pilotage Robot RPi5</title>
<style>
  * { box-sizing: border-box; user-select: none; -webkit-user-select: none; margin: 0; padding: 0; }
  body { background: #111; color: #fff; font-family: sans-serif; overflow: hidden; width: 100vw; height: 100vh; }
  .screen { display: none; width: 100%; height: 100%; position: relative; flex-direction: column; align-items: center; justify-content: center; }
  .active { display: flex; }

  /* Boutons généraux */
  button { border: none; border-radius: 10px; font-size: 1.2rem; font-weight: bold; color: white; cursor: pointer; padding: 15px 30px; }
  .btn-green { background: #00b33c; }
  .btn-red { background: #cc0000; }
  .btn-blue { background: #0066cc; }

  /* Écran Caméra Live */
  #video-stream { position: absolute; top: 0; left: 0; width: 100%; height: 100%; object-fit: cover; z-index: 1; }
  .overlay { position: relative; z-index: 10; width: 100%; height: 100%; pointer-events: none; }
  .interactive { pointer-events: auto; }

  /* HUD & Statut */
  #hud { position: absolute; top: 10px; left: 15px; background: rgba(0,0,0,0.6); padding: 8px 12px; border-radius: 8px; font-size: 0.9rem; line-height: 1.4; }
  #conn-status { position: absolute; top: 10px; left: 50%; transform: translateX(-50%); background: rgba(0,0,0,0.7); padding: 6px 14px; border-radius: 20px; display: flex; align-items: center; gap: 8px; font-size: 0.9rem; }
  #dot { width: 12px; height: 12px; border-radius: 50%; background: red; }

  /* Mini-carte LiDAR */
  #lidar-mini { position: absolute; top: 10px; right: 15px; background: rgba(0,0,0,0.75); border: 2px solid #888; border-radius: 8px; }

  /* 4 Boutons de pilotage tactile (Avant/Arrière à gauche, Gauche/Droite à droite) */
  .pad-left { position: absolute; bottom: 20px; left: 25px; display: flex; flex-direction: column; gap: 15px; }
  .pad-right { position: absolute; bottom: 20px; right: 25px; display: flex; flex-direction: row; gap: 15px; }
  .ctrl-btn { width: 85px; height: 85px; font-size: 1.8rem; background: rgba(255,255,255,0.25); border: 2px solid rgba(255,255,255,0.6); border-radius: 50%; backdrop-filter: blur(4px); }
  .ctrl-btn:active { background: rgba(0, 200, 80, 0.7); transform: scale(0.95); }

  /* Modale Carte d'arrivée */
  #modal-map { display: none; position: fixed; inset: 0; background: rgba(0,0,0,0.85); z-index: 50; align-items: center; justify-content: center; gap: 20px; }
</style>
</head>
<body>

  <!-- ÉCRAN 1 : ACCUEIL -->
  <div id="screen-home" class="screen active">
    <h1 style="margin-bottom: 30px;">CONTRÔLE ROBOT RPi5</h1>
    <div style="display:flex; gap: 30px;">
      <button class="btn-green" onclick="showScreen('screen-speed')">START</button>
    </div>
  </div>

  <!-- ÉCRAN 2 : CHOIX DE LA VITESSE -->
  <div id="screen-speed" class="screen">
    <h2 style="margin-bottom: 20px;">Sélectionner la vitesse (km/h)</h2>
    <select id="speed-select" style="font-size: 1.3rem; padding: 10px 20px; border-radius: 8px; margin-bottom: 25px;">
      <option value="2">2 km/h (Lent)</option>
      <option value="5" selected>5 km/h (Normal)</option>
      <option value="10">10 km/h (Rapide)</option>
      <option value="15">15 km/h (Max)</option>
    </select>
    <button class="btn-green" onclick="startLive()">Valider et démarrer</button>
  </div>

  <!-- ÉCRAN 3 : CAMÉRA LIVE & PILOTAGE -->
  <div id="screen-camera" class="screen">
    <img id="video-stream" src="" alt="Flux Caméra RPi5">

    <div class="overlay">
      <!-- HUD -->
      <div id="hud">
        <b>X:</b> <span id="pos-x">0.00</span> | <b>Y:</b> <span id="pos-y">0.00</span><br>
        <b>Vitesse:</b> <span id="hud-speed">5</span> km/h<br>
        <b>Temps:</b> <span id="hud-time">00:00</span>
      </div>

      <!-- Indicateur de connexion + Bouton Carte -->
      <div id="conn-status" class="interactive">
        <div id="dot"></div>
        <span id="conn-text">Déconnecté</span>
        <button class="btn-blue" style="padding: 4px 10px; font-size: 0.8rem; margin-left: 8px;" onclick="openMapModal()">Point d'arrivée</button>
      </div>

      <!-- Mini-carte LiDAR -->
      <canvas id="lidar-mini" width="140" height="140"></canvas>

      <!-- Boutons Avant / Arrière (Gauche) -->
      <div class="pad-left interactive">
        <button class="ctrl-btn" onpointerdown="setCmd('F')" onpointerup="setCmd('S')" onpointerleave="setCmd('S')">▲</button>
        <button class="ctrl-btn" onpointerdown="setCmd('B')" onpointerup="setCmd('S')" onpointerleave="setCmd('S')">▼</button>
      </div>

      <!-- Boutons Gauche / Droite (Droite) -->
      <div class="pad-right interactive">
        <button class="ctrl-btn" onpointerdown="setCmd('L')" onpointerup="setCmd('S')" onpointerleave="setCmd('S')">◀</button>
        <button class="ctrl-btn" onpointerdown="setCmd('R')" onpointerup="setCmd('S')" onpointerleave="setCmd('S')">▶</button>
      </div>
    </div>
  </div>

  <!-- POPUP SÉLECTION POINT D'ARRIVÉE -->
  <div id="modal-map">
    <canvas id="lidar-full" width="320" height="320" style="background:#222; border:2px solid #fff; border-radius:8px;"></canvas>
    <div style="display:flex; flex-direction:column; gap:15px;">
      <p id="target-info">Touchez la carte LiDAR</p>
      <button id="btn-confirm-pos" class="btn-green" disabled onclick="confirmTarget()">Choisir cette position</button>
      <button class="btn-red" onclick="closeMapModal()">Retour</button>
    </div>
  </div>

<script>
  let currentCmd = 'S';
  let selectedSpeed = 5;
  let startTime = 0;
  let targetCoords = null;

  function showScreen(id) {
    document.querySelectorAll('.screen').forEach(s => s.classList.remove('active'));
    document.getElementById(id).classList.add('active');
  }

  function startLive() {
    selectedSpeed = document.getElementById('speed-select').value;
    document.getElementById('hud-speed').innerText = selectedSpeed;
    document.getElementById('video-stream').src = '/video_feed';
    startTime = Date.now();
    showScreen('screen-camera');
    setInterval(sendHeartbeatAndSync, 150); // Envoi toutes les 150 ms (Watchdog < 400 ms)
  }

  function setCmd(cmd) {
    currentCmd = cmd;
    sendHeartbeatAndSync();
  }

  async function sendHeartbeatAndSync() {
    try {
      const res = await fetch('/control', {
        method: 'POST',
        headers: {'Content-Type': 'application/json'},
        body: JSON.stringify({ cmd: currentCmd, speed: parseInt(selectedSpeed), target: targetCoords })
      });
      const data = await res.json();

      // Mise à jour voyant connexion
      document.getElementById('dot').style.background = '#00e600';
      document.getElementById('conn-text').innerText = 'Connecté';

      // Mise à jour timer & HUD
      const sec = Math.floor((Date.now() - startTime) / 1000);
      const m = String(Math.floor(sec / 60)).padStart(2, '0');
      const s = String(sec % 60).padStart(2, '0');
      document.getElementById('hud-time').innerText = `${m}:${s}`;

      // Dessin mini-carte LiDAR + grande carte si ouverte
      drawLidar('lidar-mini', data.lidar);
      if (document.getElementById('modal-map').style.display === 'flex') {
        drawLidar('lidar-full', data.lidar);
      }
    } catch (e) {
      document.getElementById('dot').style.background = 'red';
      document.getElementById('conn-text').innerText = 'Perte Wi-Fi !';
    }
  }

  function drawLidar(canvasId, points) {
    const canvas = document.getElementById(canvasId);
    const ctx = canvas.getContext('2d');
    const w = canvas.width, h = canvas.height;
    const cx = w / 2, cy = h / 2;
    const scale = (w / 2) / 3.0; // Rayon max = 3 mètres

    ctx.clearRect(0, 0, w, h);
    // Robot au centre
    ctx.fillStyle = '#00aaff';
    ctx.beginPath(); ctx.arc(cx, cy, 5, 0, Math.PI * 2); ctx.fill();

    // Points LiDAR
    ctx.fillStyle = '#00ff66';
    points.forEach(([deg, dist]) => {
      const rad = (deg - 90) * Math.PI / 180;
      const px = cx + Math.cos(rad) * dist * scale;
      const py = cy + Math.sin(rad) * dist * scale;
      ctx.fillRect(px - 2, py - 2, 4, 4);
    });

    // Croix rouge si destination choisie
    if (targetCoords) {
      ctx.fillStyle = 'red';
      ctx.font = 'bold 18px sans-serif';
      ctx.fillText('X', targetCoords.rx * w - 6, targetCoords.ry * h + 6);
    }
  }

  // Gestion clic sur la carte d'arrivée
  document.getElementById('lidar-full').addEventListener('pointerdown', (e) => {
    const rect = e.target.getBoundingClientRect();
    const rx = (e.clientX - rect.left) / rect.width;
    const ry = (e.clientY - rect.top) / rect.height;
    targetCoords = { rx: rx.toFixed(2), ry: ry.toFixed(2) };
    document.getElementById('target-info').innerText = `Cible: X=${targetCoords.rx}, Y=${targetCoords.ry}`;
    document.getElementById('btn-confirm-pos').disabled = false;
  });

  function openMapModal() { document.getElementById('modal-map').style.display = 'flex'; }
  function closeMapModal() { document.getElementById('modal-map').style.display = 'none'; }
  function confirmTarget() { closeMapModal(); sendHeartbeatAndSync(); }
</script>
</body>
</html>
"""


@app.route('/')
def index():
    return render_template_string(HTML_PAGE)


@app.route('/video_feed')
def video_feed():
    return Response(
        generate_frames(), mimetype='multipart/x-mixed-replace; boundary=frame'
    )


@app.route('/control', methods=['POST'])
def control():
    data = request.get_json(force=True)
    cmd = data.get('cmd', 'S')
    speed = int(data.get('speed', 5))

    with state_lock:
        robot_state['last_heartbeat'] = time.time()
        if cmd != robot_state['cmd']:
            robot_state['cmd'] = cmd
            send_uart(cmd)  # Envoi immédiat à la STM32 ('F', 'B', 'L', 'R', 'S')
        if speed != robot_state['speed']:
            robot_state['speed'] = speed
            # Envoie un chiffre '0'-'9' proportionnel à la vitesse
            speed_char = str(min(9, max(0, int(speed / 2))))
            send_uart(speed_char)

        lidar_snapshot = list(robot_state['lidar_points'])

    return jsonify({'status': 'ok', 'lidar': lidar_snapshot})


if __name__ == '__main__':
    # Accessible sur tout le réseau Wi-Fi via http://<IP_RPI5>:5000
    app.run(host='0.0.0.0', port=5000, threaded=True)