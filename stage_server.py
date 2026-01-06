#!/usr/bin/env python3
"""
Web-based Thorlabs Stage Controller
Provides a localhost interface to control stage height with Up/Down buttons.
"""

from flask import Flask, jsonify, render_template_string
from flask_cors import CORS
from pylablib.devices import Thorlabs
import time
import threading

app = Flask(__name__)
CORS(app)

# === Stage Configuration ===
SERIAL_PORT = "/dev/ttyUSB0"
STEPS_PER_MM = 34304
STEP_SIZE_MM = 0.5  # Movement per button press
STEP_SIZE_STEPS = int(STEP_SIZE_MM * STEPS_PER_MM)  # ~17152 steps

# Safe operating limits
SAFE_MIN_POSITION = 0        # Home position (steps)
SAFE_MAX_POSITION = 615000   # Safe max (~17.9mm)

# Global stage state
stage = None
stage_lock = threading.Lock()
current_position_mm = 0.0
is_connected = False
is_homed = False

# HTML Template for the controller UI
HTML_TEMPLATE = '''
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Thorlabs Stage Controller</title>
    <link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap" rel="stylesheet">
    <style>
        * {
            margin: 0;
            padding: 0;
            box-sizing: border-box;
        }

        body {
            font-family: 'Inter', sans-serif;
            background: linear-gradient(135deg, #1a1a2e 0%, #16213e 50%, #0f3460 100%);
            min-height: 100vh;
            display: flex;
            justify-content: center;
            align-items: center;
            padding: 20px;
        }

        .controller-card {
            background: rgba(255, 255, 255, 0.05);
            backdrop-filter: blur(20px);
            border-radius: 24px;
            border: 1px solid rgba(255, 255, 255, 0.1);
            padding: 40px;
            max-width: 420px;
            width: 100%;
            box-shadow: 0 25px 50px rgba(0, 0, 0, 0.4);
        }

        .header {
            text-align: center;
            margin-bottom: 30px;
        }

        .header h1 {
            color: #fff;
            font-size: 1.5rem;
            font-weight: 600;
            margin-bottom: 8px;
        }

        .header .subtitle {
            color: rgba(255, 255, 255, 0.5);
            font-size: 0.9rem;
        }

        .status-badge {
            display: inline-flex;
            align-items: center;
            gap: 8px;
            padding: 8px 16px;
            border-radius: 50px;
            font-size: 0.85rem;
            font-weight: 500;
            margin-top: 12px;
        }

        .status-badge.connected {
            background: rgba(34, 197, 94, 0.15);
            color: #4ade80;
            border: 1px solid rgba(34, 197, 94, 0.3);
        }

        .status-badge.disconnected {
            background: rgba(239, 68, 68, 0.15);
            color: #f87171;
            border: 1px solid rgba(239, 68, 68, 0.3);
        }

        .status-dot {
            width: 8px;
            height: 8px;
            border-radius: 50%;
            animation: pulse 2s infinite;
        }

        .connected .status-dot {
            background: #4ade80;
        }

        .disconnected .status-dot {
            background: #f87171;
        }

        @keyframes pulse {
            0%, 100% { opacity: 1; }
            50% { opacity: 0.5; }
        }

        .height-display {
            background: linear-gradient(135deg, #0ea5e9 0%, #6366f1 100%);
            border-radius: 16px;
            padding: 30px;
            text-align: center;
            margin-bottom: 30px;
            position: relative;
            overflow: hidden;
        }

        .height-display::before {
            content: '';
            position: absolute;
            top: 0;
            left: 0;
            right: 0;
            bottom: 0;
            background: linear-gradient(135deg, rgba(255,255,255,0.1) 0%, transparent 100%);
            pointer-events: none;
        }

        .height-label {
            color: rgba(255, 255, 255, 0.8);
            font-size: 0.9rem;
            text-transform: uppercase;
            letter-spacing: 1px;
            margin-bottom: 8px;
        }

        .height-value {
            font-size: 3.5rem;
            font-weight: 700;
            color: #fff;
            line-height: 1;
        }

        .height-unit {
            font-size: 1.5rem;
            font-weight: 400;
            color: rgba(255, 255, 255, 0.7);
            margin-left: 4px;
        }

        .from-home {
            color: rgba(255, 255, 255, 0.6);
            font-size: 0.85rem;
            margin-top: 10px;
        }

        .controls {
            display: flex;
            flex-direction: column;
            gap: 12px;
        }

        .btn {
            display: flex;
            align-items: center;
            justify-content: center;
            gap: 10px;
            padding: 18px 24px;
            border: none;
            border-radius: 14px;
            font-size: 1.1rem;
            font-weight: 600;
            cursor: pointer;
            transition: all 0.2s ease;
            position: relative;
            overflow: hidden;
        }

        .btn::before {
            content: '';
            position: absolute;
            top: 0;
            left: 0;
            right: 0;
            bottom: 0;
            background: linear-gradient(135deg, rgba(255,255,255,0.15) 0%, transparent 100%);
            pointer-events: none;
        }

        .btn-up {
            background: linear-gradient(135deg, #10b981 0%, #059669 100%);
            color: #fff;
        }

        .btn-up:hover:not(:disabled) {
            transform: translateY(-2px);
            box-shadow: 0 10px 30px rgba(16, 185, 129, 0.4);
        }

        .btn-up:active:not(:disabled) {
            transform: translateY(0);
        }

        .btn-down {
            background: linear-gradient(135deg, #f59e0b 0%, #d97706 100%);
            color: #fff;
        }

        .btn-down:hover:not(:disabled) {
            transform: translateY(-2px);
            box-shadow: 0 10px 30px rgba(245, 158, 11, 0.4);
        }

        .btn-down:active:not(:disabled) {
            transform: translateY(0);
        }

        .btn-home {
            background: linear-gradient(135deg, #6366f1 0%, #4f46e5 100%);
            color: #fff;
            margin-top: 10px;
        }

        .btn-home:hover:not(:disabled) {
            transform: translateY(-2px);
            box-shadow: 0 10px 30px rgba(99, 102, 241, 0.4);
        }

        .btn:disabled {
            opacity: 0.5;
            cursor: not-allowed;
            transform: none !important;
        }

        .btn-icon {
            font-size: 1.3rem;
        }

        .step-info {
            text-align: center;
            color: rgba(255, 255, 255, 0.4);
            font-size: 0.8rem;
            margin-top: 20px;
        }

        .limits-info {
            display: flex;
            justify-content: space-between;
            margin-top: 20px;
            padding: 15px;
            background: rgba(255, 255, 255, 0.03);
            border-radius: 12px;
            border: 1px solid rgba(255, 255, 255, 0.05);
        }

        .limit-item {
            text-align: center;
        }

        .limit-label {
            color: rgba(255, 255, 255, 0.4);
            font-size: 0.75rem;
            text-transform: uppercase;
            letter-spacing: 0.5px;
        }

        .limit-value {
            color: rgba(255, 255, 255, 0.7);
            font-size: 0.9rem;
            font-weight: 500;
            margin-top: 4px;
        }

        .loading {
            display: inline-block;
            width: 16px;
            height: 16px;
            border: 2px solid rgba(255,255,255,0.3);
            border-top-color: #fff;
            border-radius: 50%;
            animation: spin 0.8s linear infinite;
        }

        @keyframes spin {
            to { transform: rotate(360deg); }
        }

        .message {
            text-align: center;
            padding: 12px;
            border-radius: 10px;
            margin-bottom: 20px;
            font-size: 0.9rem;
            display: none;
        }

        .message.error {
            background: rgba(239, 68, 68, 0.15);
            color: #f87171;
            border: 1px solid rgba(239, 68, 68, 0.3);
            display: block;
        }

        .message.success {
            background: rgba(34, 197, 94, 0.15);
            color: #4ade80;
            border: 1px solid rgba(34, 197, 94, 0.3);
            display: block;
        }
    </style>
</head>
<body>
    <div class="controller-card">
        <div class="header">
            <h1>🔬 Thorlabs Stage Controller</h1>
            <p class="subtitle">KVS30/M Vertical Stage</p>
            <div id="statusBadge" class="status-badge disconnected">
                <span class="status-dot"></span>
                <span id="statusText">Connecting...</span>
            </div>
        </div>

        <div id="messageBox" class="message"></div>

        <div class="height-display">
            <div class="height-label">Current Height</div>
            <div>
                <span id="heightValue" class="height-value">0.00</span>
                <span class="height-unit">mm</span>
            </div>
            <div class="from-home">from home position</div>
        </div>

        <div class="controls">
            <button id="btnUp" class="btn btn-up" onclick="moveUp()">
                <span class="btn-icon">▲</span>
                <span>Move Up (+0.5 mm)</span>
            </button>
            <button id="btnDown" class="btn btn-down" onclick="moveDown()">
                <span class="btn-icon">▼</span>
                <span>Move Down (-0.5 mm)</span>
            </button>
            <button id="btnHome" class="btn btn-home" onclick="goHome()">
                <span class="btn-icon">🏠</span>
                <span>Go to Home</span>
            </button>
        </div>

        <div class="step-info">Step size: 0.5 mm per click</div>

        <div class="limits-info">
            <div class="limit-item">
                <div class="limit-label">Min</div>
                <div class="limit-value">0.00 mm</div>
            </div>
            <div class="limit-item">
                <div class="limit-label">Max</div>
                <div class="limit-value">17.92 mm</div>
            </div>
        </div>
    </div>

    <script>
        let isMoving = false;
        let updateInterval;

        // Update position display
        async function updatePosition() {
            try {
                const response = await fetch('/api/status');
                const data = await response.json();
                
                document.getElementById('heightValue').textContent = data.position_mm.toFixed(2);
                
                const badge = document.getElementById('statusBadge');
                const statusText = document.getElementById('statusText');
                
                if (data.connected && data.homed) {
                    badge.className = 'status-badge connected';
                    statusText.textContent = 'Connected & Homed';
                } else if (data.connected) {
                    badge.className = 'status-badge connected';
                    statusText.textContent = 'Connected (Not Homed)';
                } else {
                    badge.className = 'status-badge disconnected';
                    statusText.textContent = 'Disconnected';
                }
                
                setButtonsEnabled(!isMoving && data.connected && data.homed);
            } catch (error) {
                console.error('Status update failed:', error);
            }
        }

        function setButtonsEnabled(enabled) {
            document.getElementById('btnUp').disabled = !enabled;
            document.getElementById('btnDown').disabled = !enabled;
            document.getElementById('btnHome').disabled = !enabled;
        }

        function showMessage(text, type) {
            const box = document.getElementById('messageBox');
            box.textContent = text;
            box.className = 'message ' + type;
            setTimeout(() => { box.className = 'message'; }, 3000);
        }

        async function moveUp() {
            if (isMoving) return;
            isMoving = true;
            setButtonsEnabled(false);
            
            try {
                const response = await fetch('/api/move/up', { method: 'POST' });
                const data = await response.json();
                
                if (data.success) {
                    document.getElementById('heightValue').textContent = data.position_mm.toFixed(2);
                } else {
                    showMessage(data.error || 'Move failed', 'error');
                }
            } catch (error) {
                showMessage('Connection error', 'error');
            } finally {
                isMoving = false;
                updatePosition();
            }
        }

        async function moveDown() {
            if (isMoving) return;
            isMoving = true;
            setButtonsEnabled(false);
            
            try {
                const response = await fetch('/api/move/down', { method: 'POST' });
                const data = await response.json();
                
                if (data.success) {
                    document.getElementById('heightValue').textContent = data.position_mm.toFixed(2);
                } else {
                    showMessage(data.error || 'Move failed', 'error');
                }
            } catch (error) {
                showMessage('Connection error', 'error');
            } finally {
                isMoving = false;
                updatePosition();
            }
        }

        async function goHome() {
            if (isMoving) return;
            isMoving = true;
            setButtonsEnabled(false);
            showMessage('Moving to home position...', 'success');
            
            try {
                const response = await fetch('/api/move/home', { method: 'POST' });
                const data = await response.json();
                
                if (data.success) {
                    document.getElementById('heightValue').textContent = data.position_mm.toFixed(2);
                    showMessage('At home position!', 'success');
                } else {
                    showMessage(data.error || 'Home failed', 'error');
                }
            } catch (error) {
                showMessage('Connection error', 'error');
            } finally {
                isMoving = false;
                updatePosition();
            }
        }

        // Initialize when page loads
        async function initialize() {
            showMessage('Initializing stage...', 'success');
            try {
                const response = await fetch('/api/initialize', { method: 'POST' });
                const data = await response.json();
                
                if (data.success) {
                    showMessage('Stage ready!', 'success');
                } else {
                    showMessage(data.error || 'Initialization failed', 'error');
                }
            } catch (error) {
                showMessage('Connection error', 'error');
            }
            updatePosition();
        }

        // Start position updates
        updateInterval = setInterval(updatePosition, 500);
        
        // Initialize on load
        window.onload = initialize;
    </script>
</body>
</html>
'''

def connect_stage():
    """Connect to the Thorlabs stage and home it."""
    global stage, is_connected, is_homed, current_position_mm
    
    try:
        stage = Thorlabs.KinesisMotor(SERIAL_PORT, is_rack_system=False)
        stage._enable_channel()
        time.sleep(0.3)
        is_connected = True
        
        # Check if homed
        if stage.is_homed():
            is_homed = True
            # Move to home position if not there
            pos = stage.get_position()
            if abs(pos) > 10:
                stage.move_to(0)
                stage.wait_move()
        else:
            # Perform homing
            print("Homing stage...")
            stage.home(sync=False)
            time.sleep(1)
            stage.wait_for_home(timeout=120)
            is_homed = True
            print("Homing complete!")
        
        current_position_mm = stage.get_position() / STEPS_PER_MM
        return True
        
    except Exception as e:
        print(f"Connection error: {e}")
        is_connected = False
        is_homed = False
        return False

def get_current_position():
    """Get current position in mm."""
    global current_position_mm
    if stage and is_connected:
        try:
            pos_steps = stage.get_position()
            current_position_mm = pos_steps / STEPS_PER_MM
        except:
            pass
    return current_position_mm

@app.route('/')
def index():
    return render_template_string(HTML_TEMPLATE)

@app.route('/api/status')
def status():
    pos = get_current_position()
    return jsonify({
        'connected': is_connected,
        'homed': is_homed,
        'position_mm': pos,
        'position_steps': int(pos * STEPS_PER_MM)
    })

@app.route('/api/initialize', methods=['POST'])
def initialize():
    with stage_lock:
        success = connect_stage()
    return jsonify({
        'success': success,
        'position_mm': current_position_mm if success else 0
    })

@app.route('/api/move/up', methods=['POST'])
def move_up():
    global current_position_mm
    
    if not is_connected or not is_homed:
        return jsonify({'success': False, 'error': 'Stage not ready'})
    
    with stage_lock:
        try:
            current_steps = stage.get_position()
            new_steps = current_steps + STEP_SIZE_STEPS
            
            # Check upper limit
            if new_steps > SAFE_MAX_POSITION:
                return jsonify({
                    'success': False, 
                    'error': 'At maximum position',
                    'position_mm': current_steps / STEPS_PER_MM
                })
            
            stage.move_to(new_steps)
            stage.wait_move()
            
            current_position_mm = stage.get_position() / STEPS_PER_MM
            return jsonify({
                'success': True,
                'position_mm': current_position_mm
            })
            
        except Exception as e:
            return jsonify({'success': False, 'error': str(e)})

@app.route('/api/move/down', methods=['POST'])
def move_down():
    global current_position_mm
    
    if not is_connected or not is_homed:
        return jsonify({'success': False, 'error': 'Stage not ready'})
    
    with stage_lock:
        try:
            current_steps = stage.get_position()
            new_steps = current_steps - STEP_SIZE_STEPS
            
            # Check lower limit
            if new_steps < SAFE_MIN_POSITION:
                return jsonify({
                    'success': False, 
                    'error': 'At minimum position (home)',
                    'position_mm': current_steps / STEPS_PER_MM
                })
            
            stage.move_to(new_steps)
            stage.wait_move()
            
            current_position_mm = stage.get_position() / STEPS_PER_MM
            return jsonify({
                'success': True,
                'position_mm': current_position_mm
            })
            
        except Exception as e:
            return jsonify({'success': False, 'error': str(e)})

@app.route('/api/move/home', methods=['POST'])
def move_home():
    global current_position_mm
    
    if not is_connected or not is_homed:
        return jsonify({'success': False, 'error': 'Stage not ready'})
    
    with stage_lock:
        try:
            stage.move_to(0)
            stage.wait_move()
            
            current_position_mm = stage.get_position() / STEPS_PER_MM
            return jsonify({
                'success': True,
                'position_mm': current_position_mm
            })
            
        except Exception as e:
            return jsonify({'success': False, 'error': str(e)})

if __name__ == '__main__':
    print("\n" + "="*50)
    print("  Thorlabs Stage Controller")
    print("  Open http://localhost:5000 in your browser")
    print("="*50 + "\n")
    
    app.run(host='0.0.0.0', port=5000, debug=False)
