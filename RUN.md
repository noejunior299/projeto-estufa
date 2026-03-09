# RUN.md - Como Executar o Sistema

## Execução Rápida

### 1. Instalar dependências

```bash
pip install -r requirements.txt
```

### 2. Iniciar o sistema

```bash
python app.py
```

### 3. Aceder ao sistema

Abra o navegador em:

```
http://localhost:5000
```

Ou de outro dispositivo na rede local:

```
http://<IP-DO-RASPBERRY>:5000
```

---

## Modos de Execução

### Modo Simulação (padrão)

Sem hardware — o sistema gera dados fictícios automaticamente:

```bash
python app.py
```

Ou explicitamente:

```bash
SIMULATION_MODE=True python app.py
```

### Modo Real (com sensor DHT11)

Com o sensor conectado ao Raspberry Pi:

```bash
SIMULATION_MODE=False python app.py
```

Ou edite `config.py`:

```python
SIMULATION_MODE = False
```

---

## Variáveis de Ambiente

| Variável          | Padrão  | Descrição                         |
|-------------------|---------|-----------------------------------|
| `SIMULATION_MODE` | `True`  | Ativa modo simulação              |
| `FLASK_DEBUG`     | `True`  | Ativa modo debug do Flask         |
| `FLASK_HOST`      | `0.0.0.0` | Host do servidor               |
| `FLASK_PORT`      | `5000`  | Porta do servidor                 |
| `SECRET_KEY`      | (auto)  | Chave secreta para sessões Flask  |

Exemplo:

```bash
FLASK_PORT=8080 FLASK_DEBUG=False python app.py
```

---

## Após Iniciar

1. Aceda à **landing page** em `http://localhost:5000`
2. Clique em **"Criar Conta"** e registe-se
3. Faça **login** com as credenciais criadas
4. Aceda ao **dashboard** com dados em tempo real

---

## Encerrar

Pressione `Ctrl+C` no terminal para encerrar o sistema de forma segura.

---

## Logs

Os logs são salvos em `logs/system.log`. Para acompanhar em tempo real:

```bash
tail -f logs/system.log
```

---

## Executar em Background (produção)

Para manter o sistema rodando mesmo após fechar o terminal:

```bash
nohup python app.py > /dev/null 2>&1 &
```

Ou usando `screen`:

```bash
screen -S estufa
python app.py
# Pressione Ctrl+A, depois D para desanexar
# Para reconectar: screen -r estufa
```

---

## Executar como Serviço (systemd)

Para iniciar automaticamente com o Raspberry Pi, crie um serviço:

```bash
sudo nano /etc/systemd/system/estufa.service
```

Conteúdo:

```ini
[Unit]
Description=Zalata - Sistema de Monitoramento
After=network.target

[Service]
User=pi
WorkingDirectory=/home/pi/projetoEstufa
ExecStart=/usr/bin/python3 /home/pi/projetoEstufa/app.py
Restart=always
RestartSec=5
Environment=SIMULATION_MODE=False
Environment=FLASK_DEBUG=False

[Install]
WantedBy=multi-user.target
```

Ativar:

```bash
sudo systemctl enable estufa
sudo systemctl start estufa
sudo systemctl status estufa
```
