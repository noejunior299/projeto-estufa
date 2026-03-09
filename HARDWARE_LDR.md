# HARDWARE_LDR.md - Documentação do Sensor de Luminosidade (LDR + Arduino)

## Visão Geral

O sensor de luminosidade utiliza um **LDR (Light Dependent Resistor)** ligado a um **Arduino** para converter sinais analógicos em digitais. Como o Raspberry Pi **não possui ADC** (conversor analógico-digital), o Arduino é utilizado como ponte entre o sensor analógico e o Raspberry Pi.

### Fluxo de Dados

```
LDR → Arduino (ADC pino A0) → Serial USB → Raspberry Pi → Flask → Dashboard
```

---

## Componentes Necessários

| Componente       | Quantidade | Descrição                                   |
|------------------|------------|---------------------------------------------|
| Arduino Uno/Nano | 1          | Conversor analógico-digital (ADC 10 bits)   |
| LDR              | 1          | Fotorresistor (Light Dependent Resistor)    |
| Resistor 10kΩ    | 1          | Resistor para divisor de tensão             |
| Cabo USB A-B     | 1          | Conexão Arduino → Raspberry Pi USB          |
| Jumpers          | 3          | Fios para ligação no breadboard             |
| Breadboard       | 1          | Placa de prototipagem (opcional)            |

---

## Sensor LDR

O **LDR (Light Dependent Resistor)** é um componente cuja resistência varia conforme a intensidade de luz:

- **Escuro:** Resistência alta (~1MΩ)
- **Luz intensa:** Resistência baixa (~1kΩ)
- **Faixa de tensão:** 3.3V a 5V
- **Tipo:** Analógico (necessita ADC para leitura digital)

---

## Circuito: Divisor de Tensão

O LDR é ligado em série com um resistor de 10kΩ formando um **divisor de tensão**. O ponto central (entre o LDR e o resistor) é conectado ao pino analógico A0 do Arduino.

### Esquema Elétrico

```
       5V (Arduino)
        │
        │
       ┌┴┐
       │ │ LDR (fotorresistor)
       │ │
       └┬┘
        │
        ├──────── A0 (pino analógico do Arduino)
        │
       ┌┴┐
       │ │ Resistor 10kΩ
       │ │
       └┬┘
        │
       GND (Arduino)
```

### Explicação do Funcionamento

1. **Mais luz** → Resistência do LDR **diminui** → Tensão em A0 **aumenta** → Valor ADC **maior** (próximo de 1023)
2. **Menos luz** → Resistência do LDR **aumenta** → Tensão em A0 **diminui** → Valor ADC **menor** (próximo de 0)

### Fórmula do Divisor de Tensão

```
V_A0 = V_in × R_fixo / (R_LDR + R_fixo)

Onde:
  V_in   = 5V (alimentação do Arduino)
  R_fixo = 10kΩ (resistor fixo)
  R_LDR  = Resistência variável do LDR
  V_A0   = Tensão lida no pino A0
```

### Conversão ADC

O Arduino Uno possui ADC de **10 bits**, o que resulta em valores de **0 a 1023**:

```
ADC_value = (V_A0 / V_ref) × 1023

Onde:
  V_ref = 5V (tensão de referência do Arduino)
  ADC_value = valor inteiro de 0 a 1023
```

---

## Diagrama de Ligação Completo

### Arduino

```
Arduino Uno
┌─────────────────────────┐
│                         │
│  5V  ──── LDR ────┐     │
│                   │     │
│  A0  ─────────────┤     │
│                   │     │
│  GND ──── 10kΩ ───┘     │
│                         │
│  USB ────────────────── │──── Cabo USB ──── Raspberry Pi USB
│                         │
└─────────────────────────┘
```

### Raspberry Pi

```
Raspberry Pi 4
┌─────────────────────────┐
│                         │
│  GPIO4 ←── DHT11        │  (Temperatura + Humidade)
│                         │
│  USB  ←── Arduino       │  (Luminosidade via Serial)
│         /dev/ttyUSB0    │
│         ou /dev/ttyACM0 │
│                         │
│  Ethernet/WiFi ──→ Rede │  (Dashboard Web)
│                         │
└─────────────────────────┘
```

---

## Comunicação Serial

### Protocolo

| Parâmetro    | Valor              |
|--------------|--------------------|
| Baudrate     | 9600 bps           |
| Data bits    | 8                  |
| Stop bits    | 1                  |
| Parity       | None               |
| Formato      | JSON               |
| Intervalo    | 2 segundos         |

### Formato dos Dados

O Arduino envia uma linha JSON a cada 2 segundos:

```json
{"ldr": 523}
```

Mensagem de inicialização (uma vez ao conectar):

```json
{"status": "ready", "sensor": "LDR", "pin": "A0"}
```

Mensagem de erro (se leitura inválida):

```json
{"error": "invalid_reading"}
```

### Portas Serial no Raspberry Pi

| Porta           | Chip do Arduino              |
|-----------------|------------------------------|
| `/dev/ttyUSB0`  | FTDI / CH340 (Arduino Nano)  |
| `/dev/ttyACM0`  | ATmega16U2 (Arduino Uno)     |

> O sistema detecta automaticamente a porta correta.

---

## Código Arduino

O código está em `arduino/ldr_reader.ino`.

### Características:
- Leitura no pino **A0**
- **Média de 5 amostras** para redução de ruído
- Envio a cada **2 segundos**
- Formato **JSON** via Serial
- Baudrate **9600 bps**

### Upload do Código

```bash
# Usando Arduino IDE
1. Abrir arduino/ldr_reader.ino no Arduino IDE
2. Selecionar placa: Arduino Uno (ou Nano)
3. Selecionar porta: /dev/ttyUSB0 ou /dev/ttyACM0
4. Clicar em "Upload" (→)

# Usando arduino-cli (linha de comando)
arduino-cli compile --fqbn arduino:avr:uno arduino/ldr_reader.ino
arduino-cli upload -p /dev/ttyUSB0 --fqbn arduino:avr:uno arduino/ldr_reader.ino
```

---

## Integração com o Sistema

### Serviço Python

O ficheiro `services/arduino_serial_service.py` gerencia a comunicação:

1. **Detecção automática** da porta serial (`/dev/ttyUSB*`, `/dev/ttyACM*`)
2. **Conexão** com o Arduino via pyserial
3. **Leitura** e validação dos dados JSON
4. **Reconexão automática** em caso de desconexão
5. **Status** em tempo real (ONLINE / OFFLINE / ERRO SERIAL)

### Fluxo no Sistema

```
┌────────────┐     Serial USB      ┌─────────────────┐
│  Arduino   │ ──────────────────→ │  arduino_serial  │
│  (LDR A0)  │   {"ldr": 523}     │  _service.py     │
└────────────┘                     └────────┬────────┘
                                            │
                                   get_latest_ldr_value()
                                            │
                                   ┌────────▼────────┐
                                   │  sensor_service  │
                                   │  .py             │
                                   │  (DHT11 + LDR)   │
                                   └────────┬────────┘
                                            │
                                   save_reading(T, H, L)
                                            │
                                   ┌────────▼────────┐
                                   │  SQLite DB       │
                                   │  sensor_data     │
                                   └─────────────────┘
```

---

## Resolução de Problemas

### Arduino não detectado

```bash
# Verificar se o Arduino está ligado
ls /dev/ttyUSB* /dev/ttyACM* 2>/dev/null

# Verificar permissões (adicionar utilizador ao grupo dialout)
sudo usermod -a -G dialout $USER
# Reiniciar sessão após este comando

# Testar comunicação manual
screen /dev/ttyUSB0 9600
# ou
minicom -D /dev/ttyUSB0 -b 9600
```

### Valores estranhos / ruído

- Verificar ligações do divisor de tensão
- Confirmar que o resistor é de 10kΩ
- Adicionar capacitor de 100nF entre A0 e GND (filtro de ruído)
- O código Arduino já faz média de 5 amostras

### Erro "Permission denied" na porta serial

```bash
sudo chmod 666 /dev/ttyUSB0
# Ou permanentemente:
sudo usermod -a -G dialout $USER
```

---

## Tabela de Valores Típicos do LDR

| Condição Luminosa     | Valor ADC (0-1023) | Descrição                |
|-----------------------|--------------------|--------------------------|
| Escuridão total       | 0 - 50             | Sem luz                  |
| Ambiente escuro       | 50 - 200           | Noite / sala escura      |
| Luz ambiente interna  | 200 - 500          | Iluminação artificial    |
| Luz natural (sombra)  | 500 - 700          | Dia nublado / sombra     |
| Luz solar direta      | 700 - 900          | Sol direto               |
| Luz muito intensa     | 900 - 1023         | Luz artificial forte     |

### Limites Configurados (config.py)

```python
LUMINOSITY_MIN = 200   # Abaixo disto → Alerta "Luminosidade baixa"
LUMINOSITY_MAX = 800   # Acima disto  → Alerta "Luminosidade alta"
```
