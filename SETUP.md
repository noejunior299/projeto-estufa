# SETUP.md - Guia de Instalação

## Pré-requisitos

- **Raspberry Pi 4** (ou computador para testes)
- **Python 3.9 ou superior**
- **pip** (gestor de pacotes Python)
- Acesso à internet (para instalar dependências)

---

## Passo 1: Instalar Python 3

### No Raspberry Pi (Raspberry Pi OS)

O Python 3 já vem instalado por defeito. Verifique:

```bash
python3 --version
```

Se não estiver instalado:

```bash
sudo apt update
sudo apt install python3 python3-pip python3-venv
```

### No Ubuntu/Debian

```bash
sudo apt update
sudo apt install python3 python3-pip python3-venv
```

---

## Passo 2: Clonar/Copiar o Projeto

Copie os ficheiros do projeto para o Raspberry Pi:

```bash
cd ~
# Se usar git:
# git clone <url-do-repositorio> projetoEstufa
# Ou simplesmente copie a pasta do projeto
cd projetoEstufa
```

---

## Passo 3: Criar Ambiente Virtual (Recomendado)

```bash
python3 -m venv venv
source venv/bin/activate
```

> Sempre que trabalhar no projeto, ative o ambiente virtual com `source venv/bin/activate`.

---

## Passo 4: Instalar Dependências

```bash
pip install -r requirements.txt
```

### No Raspberry Pi (com sensor real)

As bibliotecas do sensor DHT11 (`adafruit-circuitpython-dht` e `adafruit-blinka`) já estão incluídas no `requirements.txt` e serão instaladas automaticamente.

> **Nota:** Se estiver a testar num computador sem Raspberry Pi, o sistema funciona em **modo de simulação** automaticamente (as bibliotecas falharão ao importar e o sistema detecta isso).

---

## Passo 5: Configuração

### Modo de Simulação (sem hardware)

Por defeito, o sistema inicia em modo de simulação. Não é necessário configurar nada.

### Modo Real (com sensor DHT11)

Edite o ficheiro `config.py`:

```python
SIMULATION_MODE = False  # Alterar para False
DHT_GPIO_PIN = 4         # Confirmar o pino GPIO usado
```

Ou configure via variáveis de ambiente:

```bash
export SIMULATION_MODE=False
export FLASK_DEBUG=False  # Recomendado em produção
```

---

## Passo 6: Criar/Inicializar o Banco de Dados

O banco de dados é criado automaticamente ao executar o sistema pela primeira vez. O ficheiro SQLite será criado em `database/estufa.db`.

Se desejar criar manualmente:

```bash
python3 -c "from database import init_db; init_db()"
```

---

## Passo 7: Executar o Sistema

```bash
python3 app.py
```

Saída esperada:

```
============================================================
  ZALATA - SISTEMA DE MONITORAMENTO
============================================================
Inicializando banco de dados...
Banco de dados inicializado com sucesso.
Iniciando serviço do sensor...
*** MODO DE SIMULAÇÃO ATIVO ***
Thread do sensor iniciada.
Servidor Flask iniciando em http://0.0.0.0:5000
```

---

## Passo 8: Acessar o Sistema

Abra o navegador e aceda:

- **No próprio Raspberry Pi:** `http://localhost:5000`
- **De outro dispositivo na rede:** `http://<IP-DO-RASPBERRY>:5000`

Para descobrir o IP do Raspberry Pi:

```bash
hostname -I
```

---

## Passo 9: Criar Conta e Usar

1. Aceda à landing page
2. Clique em **"Criar Conta"**
3. Preencha nome, e-mail e senha
4. Faça login
5. Aceda ao dashboard

---

## Solução de Problemas

### Erro: "ModuleNotFoundError"

Certifique-se de que instalou as dependências:

```bash
pip install -r requirements.txt
```

### Erro: "Permission denied" no GPIO

No Raspberry Pi, pode ser necessário executar com `sudo`:

```bash
sudo python3 app.py
```

Ou adicione o utilizador ao grupo `gpio`:

```bash
sudo usermod -aG gpio $USER
```

### Porta 5000 já em uso

Altere a porta em `config.py`:

```python
PORT = 8080  # Outra porta
```

### Banco de dados corrompido

Apague e recrie:

```bash
rm database/estufa.db
python3 app.py  # Será recriado automaticamente
```
