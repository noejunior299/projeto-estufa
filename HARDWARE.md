# HARDWARE.md - Documentação do Hardware

## Componentes Necessários

| Componente        | Quantidade | Descrição                              |
|-------------------|------------|----------------------------------------|
| Raspberry Pi 4    | 1          | Modelo B (2GB+ RAM recomendado)        |
| Sensor DHT11      | 1          | Sensor de temperatura e humidade       |
| Resistor 10kΩ     | 1          | Resistor pull-up para o DHT11          |
| Jumpers (fios)    | 3          | Macho-fêmea para ligação               |
| Breadboard        | 1          | Placa de prototipagem (opcional)       |
| Fonte 5V/3A       | 1          | Alimentação do Raspberry Pi            |
| Cartão microSD    | 1          | 16GB+ com Raspberry Pi OS              |

---

## Sensor DHT11

O **DHT11** é um sensor digital de temperatura e humidade de baixo custo:

- **Faixa de temperatura:** 0°C a 50°C (±2°C)
- **Faixa de humidade:** 20% a 90% (±5%)
- **Tensão de operação:** 3.3V a 5V
- **Protocolo:** Single-wire digital

### Pinagem do DHT11

```
  ┌─────────────┐
  │   DHT11     │
  │             │
  │  1  2  3  4 │
  └──┬──┬──┬──┬─┘
     │  │  │  │
    VCC DATA NC GND
```

| Pino | Nome | Descrição                    |
|------|------|------------------------------|
| 1    | VCC  | Alimentação (3.3V ou 5V)     |
| 2    | DATA | Dados (saída digital)        |
| 3    | NC   | Não conectado                |
| 4    | GND  | Terra (ground)               |

> **Nota:** Alguns módulos DHT11 têm apenas 3 pinos (VCC, DATA, GND), já com resistor integrado.

---

## Diagrama de Ligação

### Pinagem do Raspberry Pi 4 (GPIO)

```
                    Raspberry Pi 4 GPIO
         ┌──────────────────────────────────┐
         │  3.3V (1)   ●  ●  5V (2)         │
         │  GPIO2 (3)  ●  ●  5V (4)         │
         │  GPIO3 (5)  ●  ●  GND (6)        │
  DATA──▶│  GPIO4 (7)  ●  ●  GPIO14 (8)     │
   GND──▶│  GND (9)    ●  ●  GPIO15 (10)    │
         │  GPIO17(11) ●  ●  GPIO18 (12)    │
         │  GPIO27(13) ●  ●  GND (14)       │
         │  GPIO22(15) ●  ●  GPIO23 (16)    │
  VCC──▶ │  3.3V (17)  ●  ●  GPIO24 (18)    │
         │  ...                             │
         └──────────────────────────────────┘
```

### Ligações

```
  DHT11                Raspberry Pi 4
  ─────                ───────────────
  VCC (pino 1)  ────▶  3.3V (pino 17)
  DATA (pino 2) ────▶  GPIO4 (pino 7)
  GND (pino 4)  ────▶  GND (pino 9)

  Resistor 10kΩ: Entre VCC e DATA (pull-up)
```

### Esquema Visual

```
       3.3V (pino 17)
         │
         ├─────────────────┐
         │                 │
         │              ┌──┴──┐
         │              │10kΩ │  ← Resistor pull-up
         │              └──┬──┘
         │                 │
  ┌──────┴──┐              │
  │  DHT11  │              │
  │ ┌─┬─┬─┐ │              │
  │ │V│D│G│ │              │
  └─┴─┴─┴─┴─┘              │
       │ │ │               │
       │ │ └───────▶ GND (pino 9)
       │ │
       │ └─────────┬───▶ GPIO4 (pino 7)
       │           │
       └───▶ 3.3V  │
                    │
              (Resistor liga aqui)
```

---

## Passo a passo da Montagem

### 1. Preparar os componentes

- Desligue o Raspberry Pi antes de fazer ligações
- Tenha em mãos: DHT11, resistor 10kΩ, 3 jumpers

### 2. Ligar o VCC

- Conecte o **pino 1 (VCC)** do DHT11 ao **pino 17 (3.3V)** do Raspberry Pi
- Use um jumper macho-fêmea

### 3. Ligar o DATA

- Conecte o **pino 2 (DATA)** do DHT11 ao **pino 7 (GPIO4)** do Raspberry Pi
- Use um jumper macho-fêmea

### 4. Ligar o GND

- Conecte o **pino 4 (GND)** do DHT11 ao **pino 9 (GND)** do Raspberry Pi
- Use um jumper macho-fêmea

### 5. Colocar o Resistor Pull-up

- Conecte o resistor de **10kΩ** entre o **pino VCC** e o **pino DATA** do DHT11
- Isto garante uma leitura estável do sensor

> **Importante:** Se estiver a usar um módulo DHT11 com placa (3 pinos), o resistor pull-up já está integrado. Nesse caso, NÃO adicione outro resistor.

### 6. Verificar

- Confirme que todas as conexões estão firmes
- Verifique que não há curto-circuito
- Ligue o Raspberry Pi

---

## Configuração no Software

### Pino GPIO Utilizado

O sistema está configurado para usar o **GPIO4** (pino físico 7).

Para alterar, edite `config.py`:

```python
DHT_GPIO_PIN = 4  # Altere para o GPIO desejado
```

### Desativar Modo de Simulação

Para usar o sensor real, edite `config.py`:

```python
SIMULATION_MODE = False
```

Ou via variável de ambiente:

```bash
export SIMULATION_MODE=False
```

---

## Sobre a Luminosidade

O sensor DHT11 **não** mede luminosidade. Para um sistema completo, existem duas opções:

### Opção 1: Simulação (padrão)

O sistema gera valores simulados de luminosidade que variam com a hora do dia. Esta é a configuração padrão.

### Opção 2: Sensor LDR com ADC

Para leitura real de luminosidade, são necessários:

- **LDR** (Light Dependent Resistor)
- **MCP3008** (ADC - conversor analógico-digital)
- Resistor de referência (10kΩ)

> O Raspberry Pi não possui entradas analógicas nativas, por isso é necessário um ADC como o MCP3008.

---

## Solução de Problemas de Hardware

### Sensor não responde

1. Verifique todas as conexões
2. Confirme que o pino GPIO está correto
3. Teste com outro pino GPIO
4. Verifique se o resistor pull-up está presente

### Leituras inconsistentes

1. Certifique-se de usar 3.3V (não 5V)
2. Use fios curtos (< 20cm)
3. Afaste o sensor de fontes de calor
4. O DHT11 precisa de ~1s entre leituras

### Erro de permissão no GPIO

```bash
sudo usermod -aG gpio $USER
# Fazer logout e login novamente
```

Ou execute com `sudo`:

```bash
sudo python3 app.py
```
