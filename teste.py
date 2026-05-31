import serial
import time

class LoRaDevice:
    def __init__(self, port="/dev/ttyUSB0", baudrate=9600, timeout=1):
        self.ser = serial.Serial(
            port=port,
            baudrate=baudrate,
            timeout=timeout
        )
        time.sleep(2)  # estabilizar conexão

    def send_command(self, command):
        cmd = (command + "\r\n").encode()
        self.ser.write(cmd)
        time.sleep(0.5)

        response = self.ser.read_all().decode(errors="ignore")
        return response.strip()

    def read_loop(self):
        print("Listening...")
        while True:
            if self.ser.in_waiting:
                data = self.ser.readline().decode(errors="ignore").strip()
                print(f"[RX] {data}")

    def close(self):
        self.ser.close()


if __name__ == "__main__":
    lora = LoRaDevice(port="/dev/ttyUSB0", baudrate=9600)

    try:
        # Teste básico
        print("Ping módulo...")
        resp = lora.send_command("AT")
        print("Resposta:", resp)

        # Exemplo: obter info
        print("Versão:")
        print(lora.send_command("AT+VER"))

        # Exemplo: configurar endereço
        print("Setando endereço...")
        print(lora.send_command("AT+ADDRESS=5"))

        # Exemplo: configurar canal
        print("Setando canal...")
        print(lora.send_command("AT+CHANNEL=12"))

        # Exemplo: enviar mensagem
        print("Enviando dados...")
        print(lora.send_command("AT+SEND=HELLO"))

        # Escutar mensagens
        lora.read_loop()

    except KeyboardInterrupt:
        print("Encerrando...")
    finally:
        lora.close()
