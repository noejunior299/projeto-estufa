/*
 * ldr_reader.ino - Leitura de luminosidade com LDR via Arduino
 *
 * Este sketch lê o valor analógico de um sensor LDR (Light Dependent Resistor)
 * conectado ao pino A0 do Arduino e envia os dados via Serial USB
 * para o Raspberry Pi a cada 2 segundos.
 *
 * Circuito (Divisor de Tensão):
 *
 *   5V ──── LDR ──── A0 ──── Resistor 10kΩ ──── GND
 *
 * O valor lido varia de 0 (escuro) a 1023 (máxima luminosidade).
 *
 * Formato de envio via Serial: JSON
 *   {"ldr":523}
 *
 * Baudrate: 9600
 * Intervalo: 2000ms (2 segundos)
 *
 * Hardware:
 *   - Arduino Uno/Nano/Mega
 *   - LDR (fotorresistor)
 *   - Resistor 10kΩ
 *   - Fios jumper
 *
 * Autor: Zalata
 * Data: Março 2026
 */

// ──────────────────────────────────────────────
// CONFIGURAÇÃO DE PINOS E CONSTANTES
// ──────────────────────────────────────────────

const int LDR_PIN = A0;              // Pino analógico do LDR
const unsigned long INTERVAL = 2000; // Intervalo de leitura (ms)
const int NUM_SAMPLES = 5;           // Número de amostras para média
const int SAMPLE_DELAY = 10;         // Delay entre amostras (ms)
const long BAUD_RATE = 9600;         // Velocidade da comunicação serial

// ──────────────────────────────────────────────
// VARIÁVEIS GLOBAIS
// ──────────────────────────────────────────────

unsigned long lastReadTime = 0;      // Timestamp da última leitura

// ──────────────────────────────────────────────
// SETUP - Executa uma vez ao iniciar
// ──────────────────────────────────────────────

void setup() {
    // Iniciar comunicação serial com o Raspberry Pi
    Serial.begin(BAUD_RATE);

    // Configurar pino do LDR como entrada
    pinMode(LDR_PIN, INPUT);

    // Aguardar estabilização do serial
    delay(1000);

    // Enviar mensagem de inicialização
    Serial.println("{\"status\":\"ready\",\"sensor\":\"LDR\",\"pin\":\"A0\"}");
}

// ──────────────────────────────────────────────
// LOOP - Executa continuamente
// ──────────────────────────────────────────────

void loop() {
    unsigned long currentTime = millis();

    // Verificar se passou o intervalo definido
    if (currentTime - lastReadTime >= INTERVAL) {
        lastReadTime = currentTime;

        // Ler valor do LDR com média de múltiplas amostras
        int ldrValue = readLDR();

        // Validar leitura (0-1023 é o range válido do ADC 10 bits)
        if (ldrValue >= 0 && ldrValue <= 1023) {
            // Enviar dados em formato JSON via Serial
            Serial.print("{\"ldr\":");
            Serial.print(ldrValue);
            Serial.println("}");
        } else {
            // Enviar erro se leitura inválida
            Serial.println("{\"error\":\"invalid_reading\"}");
        }
    }
}

// ──────────────────────────────────────────────
// FUNÇÕES AUXILIARES
// ──────────────────────────────────────────────

/**
 * Lê o valor do LDR fazendo a média de múltiplas amostras
 * para reduzir ruído e obter uma leitura mais estável.
 *
 * @return Valor médio do ADC (0-1023)
 */
int readLDR() {
    long sum = 0;

    for (int i = 0; i < NUM_SAMPLES; i++) {
        sum += analogRead(LDR_PIN);
        delay(SAMPLE_DELAY);
    }

    return (int)(sum / NUM_SAMPLES);
}
