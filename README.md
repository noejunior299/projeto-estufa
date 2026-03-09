# Zalata - Sistema de Monitoramento Inteligente de Estufa

![Python](https://img.shields.io/badge/Python-3.9+-blue)
![Flask](https://img.shields.io/badge/Flask-3.0-green)
![Raspberry Pi](https://img.shields.io/badge/Raspberry%20Pi-4-red)
![License](https://img.shields.io/badge/License-MIT-yellow)

## Sobre o Projeto

O **Zalata** é um sistema completo de monitoramento ambiental para estufas inteligentes, desenvolvido para Raspberry Pi 4. O sistema coleta dados de temperatura, humidade e luminosidade em tempo real, apresentando-os em um dashboard web moderno com gráficos, alertas e previsões inteligentes.

### Arquitetura de Sensores

- **DHT11** → Raspberry Pi GPIO4 (temperatura + humidade)
- **LDR** → Arduino ADC (A0) → USB Serial → Raspberry Pi (luminosidade)

Como o Raspberry Pi não possui ADC (conversor analógico-digital), o Arduino é utilizado para ler o sensor LDR e enviar os dados via comunicação serial USB.

---

## Funcionalidades

### Monitoramento em Tempo Real
- Leitura contínua de **temperatura** e **humidade** via sensor DHT11 (GPIO4)
- Monitoramento de **luminosidade** via LDR + Arduino (Serial USB)
- Atualização automática do dashboard a cada 10 segundos
- Indicador de status do sensor DHT11 (ONLINE / OFFLINE / ERRO)
- Indicador de status do Arduino LDR (ONLINE / OFFLINE / ERRO SERIAL)
- Detecção automática da porta serial do Arduino

### Dashboard Profissional
- Gráficos interativos com **Chart.js**
- Cards de status com valores atuais
- Médias do dia
- Tabela de leituras recentes
- Seletor de intervalo de tempo (6h, 12h, 24h, 48h, 7 dias)

### Sistema de Autenticação
- Registo de utilizadores
- Login/Logout
- Hash de senhas com **bcrypt**
- Recuperação simples de senha
- Proteção de rotas (acesso ao dashboard requer login)

### Previsão Inteligente
- Algoritmo de **média móvel simples (SMA)**
- **Regressão linear** para tendências
- Previsão de temperatura, humidade e luminosidade futuros
- Indicadores de tendência (subindo, descendo, estável)

### Sistema de Alertas
- Monitoramento de limites (temperatura, humidade)
- Alertas automáticos quando valores ultrapassam limites
- Diferentes níveis: info, warning, error, critical
- Histórico de alertas no dashboard

### API REST Interna
- `GET /api/sensor/latest` — Última leitura
- `GET /api/sensor/history?hours=24` — Histórico
- `GET /api/sensor/status` — Estado do sensor
- `GET /api/sensor/daily` — Média do dia
- `GET /api/prediction` — Previsões
- `GET /api/alerts` — Alertas recentes

---

## Arquitetura

```
┌─────────────────────────────────────────────────────────┐
│                    Raspberry Pi 4                        │
│                                                          │
│  ┌──────────┐    ┌──────────────┐    ┌───────────────┐  │
│  │ DHT11    │───▶│ sensor_      │───▶│  SQLite DB    │  │
│  │ (GPIO4)  │    │ service.py   │    │  (estufa.db)  │  │
│  └──────────┘    └──────┬───────┘    └───────┬───────┘  │
│                         │                     │          │
│                  ┌──────▼──────────────────────▼───┐     │
│                  │        Flask (app.py)            │     │
│                  │   ┌─────────┐ ┌──────────────┐  │     │
│                  │   │ Routes  │ │ Prediction   │  │     │
│                  │   │ (API)   │ │ Service      │  │     │
│                  │   └─────────┘ └──────────────┘  │     │
│                  └──────────────┬───────────────────┘     │
│                                 │                         │
└─────────────────────────────────┼─────────────────────────┘
                                  │
                    ┌─────────────▼─────────────┐
                    │   Browser (Dashboard)      │
                    │   HTML5 + CSS3 + JS         │
                    │   Chart.js + Bootstrap 5    │
                    └────────────────────────────┘
```

---

## Tecnologias

| Componente    | Tecnologia          |
|---------------|---------------------|
| Backend       | Python 3.9+ / Flask |
| Base de Dados | SQLite              |
| Frontend      | HTML5 / CSS3 / JS   |
| UI Framework  | Bootstrap 5         |
| Gráficos      | Chart.js            |
| Segurança     | bcrypt              |
| Hardware      | Raspberry Pi 4      |
| Sensor Temp.  | DHT11 (Adafruit)    |
| Sensor Luz    | LDR + Arduino (ADC) |
| Serial        | pyserial            |
| Logging       | Python logging      |

---

## Estrutura do Projeto

```
projetoEstufa/
├── app.py                  # Ponto de entrada principal
├── config.py               # Configurações centrais
├── requirements.txt        # Dependências Python
│
├── arduino/                # Código do Arduino (LDR)
│   └── ldr_reader.ino      # Leitura do LDR via A0
│
├── models/                 # Modelos de dados
│   ├── __init__.py
│   ├── user_model.py       # CRUD de utilizadores
│   └── sensor_model.py     # CRUD de dados do sensor
│
├── routes/                 # Rotas Flask (Blueprints)
│   ├── __init__.py
│   ├── auth_routes.py      # Autenticação
│   ├── sensor_routes.py    # API do sensor
│   └── dashboard_routes.py # Dashboard e landing page
│
├── services/               # Serviços de negócio
│   ├── __init__.py
│   ├── sensor_service.py   # Leitura do DHT11 + integração LDR
│   ├── arduino_serial_service.py  # Comunicação serial com Arduino (LDR)
│   └── prediction_service.py     # Algoritmos de previsão
│
├── templates/              # Templates HTML (Jinja2)
│   ├── index.html          # Landing page
│   ├── login.html          # Página de login
│   ├── register.html       # Página de registo
│   ├── recover.html        # Recuperação de senha
│   └── dashboard.html      # Dashboard principal
│
├── static/                 # Ficheiros estáticos
│   ├── css/
│   │   └── style.css       # Estilos personalizados
│   └── js/
│       └── dashboard.js    # JavaScript do dashboard
│
├── database/               # Banco de dados
│   ├── __init__.py         # Funções de conexão
│   └── schema.sql          # Esquema SQL
│
├── logs/                   # Ficheiros de log
│   └── system.log          # Log do sistema
│
├── README.md               # Este ficheiro
├── SETUP.md                # Guia de instalação
├── HARDWARE.md             # Documentação do hardware (DHT11)
├── HARDWARE_LDR.md         # Documentação do hardware (LDR + Arduino)
└── RUN.md                  # Como executar
```

---

## Início Rápido

```bash
# 1. Instalar dependências
pip install -r requirements.txt

# 2. Executar (modo simulação - sem hardware)
python app.py

# 3. Aceder ao sistema
# Abrir navegador em: http://localhost:5000
```

> O sistema inicia em **modo de simulação** por defeito, gerando dados fictícios. Consulte [HARDWARE.md](HARDWARE.md) para DHT11 e [HARDWARE_LDR.md](HARDWARE_LDR.md) para o sensor LDR + Arduino.

---

## Documentação

- **[SETUP.md](SETUP.md)** — Guia completo de instalação
- **[HARDWARE.md](HARDWARE.md)** — Montagem do hardware DHT11
- **[HARDWARE_LDR.md](HARDWARE_LDR.md)** — Montagem do LDR + Arduino
- **[RUN.md](RUN.md)** — Como executar o sistema

---

## Licenca

Este projeto e de uso educacional, desenvolvido para a cadeira de **Sistemas Digitais** no ITEL.

**Desenvolvido por:**
- Noe Junior
- Paulo Alberto
- Elton Cabula
- Luzia Chisingui

Licenciado sob a [Licenca MIT](LICENSE).
