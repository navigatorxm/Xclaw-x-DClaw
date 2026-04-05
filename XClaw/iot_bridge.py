import paho.mqtt.client as mqtt
import paramiko
import json
from shared.utils import log_task, get_env

MQTT_BROKER = get_env('MQTT_BROKER', 'localhost')
SSH_HOST = get_env('PI_SSH_HOST', 'raspberrypi.local')
SSH_USER = get_env('PI_SSH_USER', 'pi')

class IoTBridge:
    def __init__(self):
        self.mqtt_client = mqtt.Client()
        self.mqtt_client.connect(MQTT_BROKER, 1883, 60)
        self.mqtt_client.loop_start()

    def send_to_pi(self, topic: str, payload: dict):
        """Send command to Pi/ESP32."""
        self.mqtt_client.publish(topic, json.dumps(payload))
        log_task(f'Sent to Pi: {payload}', 'XClaw')

    def ssh_execute_pi(self, command: str):
        """SSH to Pi."""
        ssh = paramiko.SSHClient()
        ssh.set_missing_host_key_policy(paramiko.AutoAddPolicy())
        ssh.connect(SSH_HOST, username=SSH_USER)
        stdin, stdout, stderr = ssh.exec_command(command)
        result = stdout.read().decode()
        ssh.close()
        log_task(f'Pi SSH: {command} -> {result}', 'XClaw')
        return result

    def kali_tool_remote(self, tool: str):
        """Proxy Kali tool to device."""
        return self.ssh_execute_pi(f'docker exec xclaw_kali {tool}')

bridge = IoTBridge()

