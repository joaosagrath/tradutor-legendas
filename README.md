Tradutor de Legendas (PT-BR)

App de tradução de legendas .srt para PT-BR com Flask, tradução via Google (deep-translator) ou DeepL, progresso em tempo real, e painel de logs ao vivo (SSE). Pronto para empacotar em um único .exe (Windows) com os builds dev e prod.

✨ Funcionalidades

🎯 PT-BR sempre (DeepL com PT-BR explícito; Google com pt).

🔀 Seletor de motor (Google ↔ DeepL) na UI, com persistência em engine_config.json.

✅ Healthcheck do DeepL: só mostra “via DeepL” se a chave for realmente válida.

🚿 Streaming de tradução: mantém numeração, timestamps e linhas em branco.

📈 Progresso por diálogos: Traduzindo via {motor} 14/835 — 1.7%.

🔢 Contagem de caracteres (estimativa de cota) e total de diálogos no original.

🪵 Logs ao vivo (coloridos) na terceira coluna (erros/vermelho, avisos/amarelo, sucesso/verde).

🧲 Drag & drop do .srt ou botão de arquivo.

💾 Download como nome_original.pob.srt.

🧹 Cancelar, Limpar e Fechar app (sem console) direto pela UI.

📦 Build portátil: .env e engine_config.json ficam ao lado do .exe.

🗂️ Estrutura
.
├─ app.py
├─ templates/
│  └─ index.html
├─ build.bat
├─ .env                # ao lado do exe em produção (portátil)
├─ engine_config.json  # gerado/atualizado pela UI (portátil)
└─ requirements.txt    # opcional, se preferir instalar por arquivo

🧰 Requisitos

Python 3.9+ (recomendado 3.10/3.11)

Pip/venv

(Opcional) Chave DeepL válida (DEEPL_AUTH_KEY) se quiser usar DeepL.

Dependências Python
Flask
deep-translator
python-dotenv
deepl         # opcional: só se for usar DeepL


Se você não usar DeepL, pode remover deepl do requirements.txt.

🚀 Como rodar (dev)

Crie e ative um venv:

python -m venv .venv
.venv\Scripts\activate      # Windows
# source .venv/bin/activate # Linux/Mac


Instale as dependências:

pip install -r requirements.txt
# ou: pip install Flask deep-translator python-dotenv deepl


(Opcional) Crie um .env na raiz:

# DeepL (opcional)
DEEPL_AUTH_KEY=coloque_sua_chave_aqui
USE_DEEPL=0

# Port/host/auto-open
HOST=127.0.0.1
PORT=5000
AUTO_OPEN_BROWSER=1

# Persistência (portátil por padrão)
ENGINE_CONFIG_PATH=engine_config.json


Rode:

python app.py


O navegador abre em http://127.0.0.1:5000 (se AUTO_OPEN_BROWSER=1).

🧪 Uso

Clique Legenda ou arraste um .srt.

Confira “Original — X caracteres” e total de diálogos.

Escolha o motor (botões Google/DeepL).

Clique Traduzir (PT-BR).

Acompanhe:

Progresso: “Traduzindo via {motor} N/Total — %”

Logs coloridos: healthcheck, fallbacks, conclusão, etc.

Baixe o arquivo pronto: *.pob.srt.

Fechar encerra o app (útil no .exe sem console).

🧱 Build para Windows (.exe)

O repositório inclui um build.bat com dois alvos:

dev → com console (útil p/ desenvolvimento)

prod → sem console (ideal p/ distribuir)

Como usar
build.bat dev   # com console
build.bat prod  # sem console (--windowed)


O build.bat:

empacota templates/ (e static/ se existir);

gera dist\tradutor_dev.exe (dev) ou dist\tradutor.exe (prod);

copia .env e engine_config.json para dist\ (se existirem);

usa python -m PyInstaller (venv).

Dica: assine o .exe ou distribua em .zip com um README para evitar falsos positivos de antivírus.

⚙️ Configuração do DeepL

Selecione DeepL no switch somente com DEEPL_AUTH_KEY válida.

O backend faz healthcheck real (get_usage()); se falhar, o app cai para Google e a UI mostra “via Google”.

🔒 Segurança & Git

Não comitar segredos:

__pycache__/
*.py[cod]
*.egg-info/
.env
engine_config.json
.venv/
venv/
.DS_Store
Thumbs.db


O .env e o engine_config.json são portáteis (ficam ao lado do .exe).

🔌 Endpoints principais (para referência)

GET / — UI.

GET /engine — estado do motor (code, deepl_ready, deepl_ok, effective_engine).

POST /engine — troca motor (engine: "google"|"deepl"), com persistência.

POST /upload — recebe o .srt.

POST /traduzir — stream de texto traduzido.

GET /logs — SSE com logs ao vivo.

POST /shutdown — encerra o app (usado pelo botão Fechar).

🐞 Solução de problemas

“Traduzindo via DeepL”, mas não tenho chave
O app agora valida a chave; se DEEPL_AUTH_KEY estiver vazia/errada, o motor efetivo será Google e a UI mostrará via Google.

Porta em uso
Ajuste PORT no .env.

Template não encontrado no .exe
Confirme que o build incluiu --add-data "templates;templates" (Windows).

Antivírus/SmartScreen
Comum em binários PyInstaller; assine o .exe ou distribua em .zip.

🗺️ Roadmap (idéias)

Estimativa de custo/cota e teto de caracteres por lote.

Suporte a .vtt.

Glossário (DeepL) e memória de tradução.

Detecção offline para pular PT-BR (economia de cota).

📜 Licença
MIT